"""Rigid plunging airfoil — time-averaged thrust vs Heathcote-Gursul (2007).

A rigid NACA-0012 heaving sinusoidally (amplitude h0/c = 0.175) in a freestream produces net
thrust that grows steeply with the Strouhal number St = 2 f h0 / U. The reference is the 2-D
rigid NACA-0012 (end plates at both ends) at Re = 1e4 from Heathcote's PhD thesis, Fig 6.7: the
same airfoil, amplitude, Reynolds number and flow dimension as the solve (ADR-054; reference.md
holds the reading, its ``u95_input`` and the two superseded readings). This is the Stage-11
experiment-anchored ladder rung (VALIDATE-AGAINST-EXPERIMENT).

**Regime + tolerance (operator-approved).** 2-D, laminar or ``kOmegaSSTLM``. The 15 % tolerance is
a contract and is never relaxed; if a case misses it, the miss gets a diagnosis.

**No verdict from an average that is too short (ADR-054 D5).** The limit-cycle check in the loader
watches the lift. At St = 0.4 the lift settles but the thrust keeps changing from cycle to cycle,
so ``evaluate`` also requires the mean thrust to be known to 5 % (95 % confidence).
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from aero.adapters.openfoam.motion import MotionSpec
from aero.adapters.openfoam.plunging_airfoil import (
    PlungingAirfoilSpec,
    heave_frequency_for_strouhal,
)
from aero.postprocess._base import NotConvergedError
from aero.vv._base import (
    MetricSpec,
    ReferenceData,
    Series,
    SolverLike,
    load_scalar_csv,
    scaled_count,
)
from aero.vv.statistical_uncertainty import _student_t_975

_STROUHAL = 0.4  # anchor St = 2 f h0 / U (strong net thrust)
_AMP_RATIO = 0.175  # h0 / c (Heathcote-Gursul)
_U_INF = 1.0  # dimensionless freestream (Re fixes nu)
_MAX_MEAN_U95 = 0.05  # ADR-054 D5: 95 % half-width of the mean thrust, as a fraction of it


def _variant_name(strouhal: float, turbulence_model: str) -> str:
    """Registry key for a plunging variant. St=0.4 laminar keeps the historical base name."""
    if strouhal == _STROUHAL and turbulence_model == "laminar":
        return "plunging_airfoil_hg2007"
    suffix = f"_st{round(strouhal * 10):02d}"
    if turbulence_model == "kOmegaSSTLM":
        suffix += "_lm"
    return "plunging_airfoil_hg2007" + suffix


def _spec_strouhal(spec: PlungingAirfoilSpec) -> float:
    """Recover St = 2 f h0 / U from a spec's motion (h0 = amplitude, U = _U_INF)."""
    return 2.0 * spec.motion.frequency * spec.motion.amplitude / _U_INF


def _require_settled_mean(name: str, ct: float, scalars: dict[str, float]) -> None:
    """Raise unless the mean thrust is known to `_MAX_MEAN_U95` (ADR-054 D5).

    The cycles count as independent samples. Measured on the St = 0.4 run of 2026-12-26 their
    lag-1 correlation is -0.15, so the half-width is not understated.
    """
    n, std = int(scalars.get("thrust_cycles", 0)), scalars.get("thrust_cycle_std")
    if n < 2 or std is None:
        raise NotConvergedError(f"{name}: {n} whole thrust cycles, too few to judge the mean")
    half_width = _student_t_975(n - 1) * std / math.sqrt(n)
    if not half_width <= _MAX_MEAN_U95 * abs(ct):
        raise NotConvergedError(
            f"{name}: the mean thrust {ct:.4g} is known only to +/- {half_width:.2g} (95 %) from "
            f"{n} cycles; ADR-054 D5 requires {_MAX_MEAN_U95:.0%} of the mean. Run more cycles."
        )


def _period(strouhal: float) -> float:
    """One plunge cycle T = 2 h0 / St, in convective times."""
    return 2.0 * _AMP_RATIO / strouhal


def _end_time_for_strouhal(strouhal: float) -> float:
    """How long a registered case runs, in convective times.

    St 0.2 and 0.3 settle within 10 cycles: ~22 cycles leave a tail of at least 8. St 0.4 never
    repeats itself, so its mean needs 100 counted cycles to be known to 5 % (ADR-054 D5; the
    plunging-foil compute plan). 103 cycles leave room for the start-up.
    """
    return 103 * _period(strouhal) if strouhal == _STROUHAL else 8.0 / strouhal


class PlungingAirfoilHG2007:
    """Rigid plunging NACA-0012 (Re=1e4, h0/c=0.175, St=0.4) — thrust vs Heathcote-Gursul."""

    name = "plunging_airfoil_hg2007"
    description = (
        "Rigid plunging NACA-0012 (Re=1e4, h0/c=0.175, St=0.4) — time-averaged thrust "
        "coefficient vs Heathcote's 2-D rigid-foil experiment (laminar 2-D)."
    )
    sweep_metric = "thrust_coefficient"
    #: The `.dvc` pointers this case reads (ADR-052 D1): none.
    dvc_inputs: tuple[str, ...] = ()

    def __init__(
        self,
        spec: PlungingAirfoilSpec | None = None,
        *,
        strouhal: float = _STROUHAL,
        turbulence_model: str = "laminar",
    ) -> None:
        self._strouhal = strouhal if spec is None else _spec_strouhal(spec)
        tm = turbulence_model if spec is None else spec.turbulence_model
        # Base case (St=0.4, laminar) keeps the historical name; re-anchored / transition
        # variants get a distinct registry key so their run dirs + provenance don't collide.
        self.name = _variant_name(self._strouhal, tm)
        if spec is None:
            f = heave_frequency_for_strouhal(strouhal=strouhal, amplitude=_AMP_RATIO)
            transition = turbulence_model == "kOmegaSSTLM"
            spec = PlungingAirfoilSpec(
                name=self.name,
                reynolds=1.0e4,
                motion=MotionSpec(amplitude=_AMP_RATIO, frequency=f),
                turbulence_model=turbulence_model,  # type: ignore[arg-type]
                # Laminar AND kOmegaSSTLM share the Stage-11-proven moving-mesh resolution
                # (2e-3 first cell, n=90/70, maxCo=1.0) — a clean paired comparison where ONLY
                # the turbulence model differs. This costs the transition probe some wall
                # resolution (y+ ~ 1.4 vs the textbook y+<1), which the kOmegaSSTLM wall
                # functions (omegaWallFunction/nutkWallFunction) tolerate; documented as a
                # qualitative probe, not a wall-resolved transition study. (A finer 5e-4 mesh
                # both diverged the moving-mesh startup — SIGFPE — and drove dt ~ 1e-4, making
                # the run serially infeasible at ~60 h.)
                first_cell_height=2.0e-3,
                n_surface=90,
                n_normal=70,
                n_front=48,
                n_wake=72,
                end_time_convective=_end_time_for_strouhal(strouhal),
                write_interval_convective=0.02,
                max_courant=1.0,
                turbulence_intensity=0.01 if transition else 0.001,
            )
        self._spec = spec

    def case_spec(self) -> PlungingAirfoilSpec:
        return self._spec

    def reference(self, repo_root: Path) -> ReferenceData:
        ct = load_scalar_csv(
            repo_root
            / "data"
            / "references"
            / "unsteady"
            / "plunging_airfoil_hg2007"
            / "thrust.csv",
            key_col="strouhal",
            key=self._strouhal,
            value_col="thrust_coefficient",
        )
        return ReferenceData(
            case_name=self.name,
            source="Heathcote PhD thesis (Univ. of Bath), Fig 6.7: 2-D rigid NACA-0012, Re=1e4",
            scalars={"thrust_coefficient": ct},
        )

    def metrics(self) -> tuple[MetricSpec, ...]:
        return (
            MetricSpec(
                name="thrust_coefficient", kind="scalar", tolerance=0.15, comparison="relative"
            ),
        )

    def evaluate(self, solver: SolverLike, result: Any) -> dict[str, float | Series]:
        # solver.load() raises unless the limit cycle converged; C_T is the mean over the
        # converged cycles (aero.postprocess.efficiency.propulsive_metrics).
        solve = solver.load(result)
        ct = solve.scalars.get("thrust_coefficient")
        if ct is None:
            raise ValueError(
                f"{self.name}: SolveResult.scalars['thrust_coefficient'] missing — the moving "
                "loader did not compute propulsion (is this a plunging-airfoil spec?)."
            )
        _require_settled_mean(self.name, ct, solve.scalars)
        out: dict[str, float | Series] = {"thrust_coefficient": ct}
        # Also expose the cycle-mean Cd (a smooth Richardson target, C_T = -mean Cd) so the
        # space+time GCI (scripts/stage13_gci.py) can extrapolate it via measure_scalar. Not a
        # gated metric — metrics() only contracts thrust_coefficient.
        if solve.cd is not None:
            out["cd"] = solve.cd
        return out

    def refined(self, ratio: float) -> PlungingAirfoilHG2007:
        """A copy whose cells are all ``ratio`` times as large (``ratio < 1`` refines).

        The cell counts and the graded first cells (wall, leading edge, trailing edge) scale
        together. Until Stage 24 only the counts did, so a mesh study never touched the cells
        that carry the boundary layer. The Courant limit stays, so the time step follows.
        """
        if ratio <= 0.0:
            raise ValueError(f"refined ratio must be > 0, got {ratio}")
        s = self._spec
        return PlungingAirfoilHG2007(
            s.model_copy(
                update={
                    "n_surface": scaled_count(s.n_surface, ratio),
                    "n_normal": scaled_count(s.n_normal, ratio),
                    "n_front": scaled_count(s.n_front, ratio),
                    "n_wake": scaled_count(s.n_wake, ratio),
                    "first_cell_height": s.first_cell_height * ratio,
                    "first_cell_front": s.first_cell_front * ratio,
                    "first_cell_wake": s.first_cell_wake * ratio,
                }
            )
        )

    def with_cycles(self, cycles: float) -> PlungingAirfoilHG2007:
        """A copy that runs for ``cycles`` plunge cycles; mesh and time step stay."""
        if cycles <= 0.0:
            raise ValueError(f"cycles must be > 0, got {cycles}")
        end = cycles * _period(self._strouhal)
        return PlungingAirfoilHG2007(self._spec.model_copy(update={"end_time_convective": end}))

    def refined_dt(self, ratio: float) -> PlungingAirfoilHG2007:
        """A copy with a scaled timestep (``max_courant`` times ``ratio``), fixed mesh.

        The temporal analogue of :meth:`refined` for a combined space+time GCI (the Stage-12
        cylinder pattern): the moving-mesh timestep is Courant-driven (``max_courant``), which
        :meth:`refined` leaves alone. ``ratio > 1`` coarsens (a larger Courant cap -> larger dt),
        ``ratio < 1`` refines.
        """
        if ratio <= 0.0:
            raise ValueError(f"refined_dt ratio must be > 0, got {ratio}")
        s = self._spec
        return PlungingAirfoilHG2007(s.model_copy(update={"max_courant": s.max_courant * ratio}))
