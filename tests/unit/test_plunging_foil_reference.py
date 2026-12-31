"""ADR-054: the plunging-foil reference follows from thesis Fig 6.7, and a mean needs enough cycles.

The reference was read wrongly twice (Stages 11 and 12). Here `thrust.csv` is derived again from the
digitized markers, and the case's D5 check is held against the thrust cycles measured in wave 2.
"""

from __future__ import annotations

import csv
import importlib.util
import math
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest
from aero.adapters.openfoam.solver import OpenFOAMSolver
from aero.postprocess._base import NotConvergedError
from aero.vv.unsteady import UNSTEADY_CASES

pytestmark = [pytest.mark.stage_24]

REPO = Path(__file__).resolve().parents[2]
REF = REPO / "data" / "references" / "unsteady" / "plunging_airfoil_hg2007"
FOILS = sorted(n for n in UNSTEADY_CASES if n.startswith("plunging_airfoil_hg2007"))

#: Thrust per cycle of the St = 0.4 run of 2026-12-26 (MLflow 6e5dcc92), cycles 4 to 22.
WAVE2_ST04 = (
    0.956, 0.896, 0.771, 0.825, 0.783, 0.872, 0.828, 1.357, 0.945, 0.727,
    1.287, 0.999, 0.791, 1.027, 0.959, 1.097, 0.765, 0.933, 1.098,
)  # fmt: skip


def _script() -> Any:
    name = "stage24_digitize_hg_fig67"
    spec = importlib.util.spec_from_file_location(name, REPO / "scripts" / f"{name}.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def _markers() -> list[dict[str, str]]:
    text = (REF / "fig67_digitization.csv").read_text(encoding="utf-8").splitlines()
    return list(csv.DictReader(line for line in text if not line.startswith("#")))


# --- the values ---------------------------------------------------------------
def test_thrust_csv_is_derived_from_the_digitized_markers() -> None:
    script, markers = _script(), _markers()
    with (REF / "thrust.csv").open(encoding="utf-8") as fh:
        rows = {float(r["strouhal"]): float(r["thrust_coefficient"]) for r in csv.DictReader(fh)}
    assert tuple(rows) == script.GATE_ST
    for st, ct in rows.items():
        linear, _ = script.interpolate(markers, st)
        assert ct == pytest.approx(round(linear, 3), abs=1e-9), f"St {st}"


@pytest.mark.parametrize("name", FOILS)
def test_every_foil_reads_the_new_value_under_the_same_tolerance(name: str) -> None:
    case = UNSTEADY_CASES[name]
    st = 2.0 * case.case_spec().motion.frequency * case.case_spec().motion.amplitude
    reference = case.reference(REPO)
    want = {0.2: 0.168, 0.3: 0.424, 0.4: 0.856}[round(st, 6)]
    assert reference.scalars["thrust_coefficient"] == pytest.approx(want)
    assert "Fig 6.7" in reference.source
    (metric,) = case.metrics()
    assert metric.tolerance == 0.15 and metric.comparison == "relative"


# --- D5: no verdict from an average that is too short ---------------------------
def _evaluate(ct: float, **scalars: float) -> dict[str, Any]:
    solve = SimpleNamespace(scalars={"thrust_coefficient": ct, **scalars}, cd=-ct)
    solver = SimpleNamespace(load=lambda _result: solve)
    return UNSTEADY_CASES["plunging_airfoil_hg2007"].evaluate(solver, object())


def _stats(cycles: tuple[float, ...]) -> dict[str, float]:
    return {"thrust_cycles": float(len(cycles)), "thrust_cycle_std": float(np.std(cycles, ddof=1))}


def test_the_wave2_run_at_st04_gets_no_verdict() -> None:
    with pytest.raises(NotConvergedError, match="D5"):
        _evaluate(float(np.mean(WAVE2_ST04)), **_stats(WAVE2_ST04))


def test_the_same_scatter_over_enough_cycles_is_accepted() -> None:
    longer = WAVE2_ST04 * 4
    assert _evaluate(0.943, **_stats(longer))["thrust_coefficient"] == 0.943


def test_a_settled_run_is_accepted() -> None:
    assert _evaluate(0.348, thrust_cycles=16.0, thrust_cycle_std=1e-5)["cd"] == -0.348


@pytest.mark.parametrize(
    "scalars",
    [{}, {"thrust_cycles": 1.0}, {"thrust_cycles": 19.0, "thrust_cycle_std": math.nan}],
)
def test_missing_or_undefined_scatter_is_not_a_pass(scalars: dict[str, float]) -> None:
    with pytest.raises(NotConvergedError):
        _evaluate(0.856, **scalars)


# --- the loader reports the thrust of each cycle ----------------------------------
@pytest.mark.parametrize("swing", [0.0, 0.3])
def test_loader_reports_the_cycle_to_cycle_thrust(tmp_path: Path, swing: float) -> None:
    """The lift is perfectly periodic in both runs, so only the thrust scatter tells them apart."""
    spec = UNSTEADY_CASES["plunging_airfoil_hg2007"].case_spec()
    period = 1.0 / spec.motion.frequency
    t = np.arange(0.0, 24.0 * period, period / 40.0)
    fx = -0.4 * (1.0 + swing * np.where(np.floor(t / period + 1e-9) % 2 == 0, 1.0, -1.0))
    fy = -1.2 * np.cos(2.0 * math.pi * t / period)
    coeff = tmp_path / "forceCoeffs1" / "0"
    force = tmp_path / "forces1" / "0"
    coeff.mkdir(parents=True)
    force.mkdir(parents=True)
    trace = list(zip(t, fx, fy, strict=True))
    (coeff / "coefficient.dat").write_text(
        "# Time Cd Cl\n" + "\n".join(f"{a:.8g} {2 * x:.8g} {2 * y:.8g}" for a, x, y in trace) + "\n"
    )
    (force / "force.dat").write_text(
        "\n".join(f"{a:.8g} (({x:.8g} {y:.8g} 0) (0 0 0) (0 0 0))" for a, x, y in trace) + "\n"
    )
    result: Any = SimpleNamespace(
        case_dir=SimpleNamespace(spec=spec, run_id="foil"), output_host_path=tmp_path
    )
    scalars = OpenFOAMSolver()._load_moving(result).scalars
    assert scalars["cycle_converged"] == 1.0
    assert scalars["thrust_cycles"] >= 16
    if swing:
        assert scalars["thrust_cycle_std"] == pytest.approx(0.8 * swing, rel=0.1)
    else:
        assert scalars["thrust_cycle_std"] < 1e-6
