"""ADR-055: the flapping-wing reference is on the scale of the plotted curves, and D5's two fixes.

The averages printed by Wang, Birch and Dickinson (2004) are twice the means of their own plotted
curves. `mean_coefficients.csv` copies the plotted means, so it is compared with them here. The two
defects of D5 are held by a motion table past t = 100 and by a force history with an uneven time step.
"""

from __future__ import annotations

import csv
import math
import re
from pathlib import Path

import numpy as np
import pytest
from aero.adapters._base import CaseDir, ResultHandle
from aero.adapters.openfoam._foam_common import RHO_INF
from aero.adapters.openfoam.flapping_wing import FlappingWingSpec
from aero.adapters.openfoam.motion import FlappingMotionSpec, flapping_motion_table
from aero.adapters.openfoam.solver import OpenFOAMSolver
from aero.postprocess.flapping_forces import wbd_quasi_steady_normalisers
from aero.vv.flapping import FLAPPING_CASES

from tests.unit._launch_fixtures import run_tuple

pytestmark = [pytest.mark.stage_24]

REPO = Path(__file__).resolve().parents[2]
REF = REPO / "data" / "references" / "flapping" / "wbd2004_2d_ellipse"
FIGURE = {"advanced": "wang2004_fig2", "symmetrical": "wang2004_fig3", "delayed": "wang2004_fig4"}
CASE = {
    "symmetrical": "flapping_wing_wbd2004",
    "advanced": "flapping_wing_wbd2004_advanced",
    "delayed": "flapping_wing_wbd2004_delayed",
}
COLUMNS = {
    "mean_cl_experiment": ("cl", "experiment"),
    "mean_cl_computation_2d": ("cl", "computation"),
    "mean_cd_experiment": ("cd", "experiment"),
    "mean_cd_computation_2d": ("cd", "computation"),
}


def _rows(name: str) -> list[dict[str, str]]:
    text = (REF / name).read_text(encoding="utf-8").splitlines()
    return list(csv.DictReader(line for line in text if not line.startswith("#")))


# --- the values ---------------------------------------------------------------
def test_mean_coefficients_are_the_plotted_means() -> None:
    plotted = {
        (r["figure"], r["quantity"], r["series"]): r["plotted_mean"]
        for r in _rows("plotted_means.csv")
    }
    table = {r["rotation_timing"]: r for r in _rows("mean_coefficients.csv")}
    assert set(table) == set(FIGURE)
    for timing, row in table.items():
        for column, key in COLUMNS.items():
            assert row[column] == plotted[(FIGURE[timing], *key)], (timing, column)


def test_every_printed_experimental_average_is_twice_the_plotted_mean() -> None:
    rows = [r for r in _rows("plotted_means.csv") if r["series"] == "experiment"]
    assert len(rows) == 6
    for r in rows:
        assert float(r["printed_mean"]) / float(r["plotted_mean"]) == pytest.approx(2.0, rel=0.01)


def test_the_quasi_steady_mean_confirms_the_scale_without_a_figure() -> None:
    # WBD Eq 14 for the symmetrical timing, divided by its own peak. The paper prints 0.95.
    phase = np.linspace(0.0, 2.0 * math.pi, 20001)
    alpha = np.radians(90.0 + 45.0 * np.sin(phase))
    lift = np.sin(phase) ** 2 * np.abs(1.2 * np.sin(2.0 * alpha))
    mean = float(np.trapezoid(lift, phase) / (2.0 * math.pi) / lift.max())
    assert mean == pytest.approx(0.469, abs=1e-3)


@pytest.mark.parametrize("timing", sorted(CASE))
def test_the_cases_score_against_the_plotted_means_with_the_old_band(timing: str) -> None:
    case = FLAPPING_CASES[CASE[timing]]
    table = {r["rotation_timing"]: r for r in _rows("mean_coefficients.csv")}
    want = float(table[timing]["mean_cl_experiment"])
    assert case.reference(REPO).scalars == {"mean_lift_coefficient": want}
    (metric,) = case.metrics()
    assert (metric.tolerance, metric.comparison) == (0.25, "relative")  # pre-registered, D3


# --- D5.1: the motion table ---------------------------------------------------
def _acceleration(t: np.ndarray, y: np.ndarray) -> np.ndarray:
    dt = np.diff(t)
    return np.diff(np.diff(y) / dt) / dt[1:]


def test_the_motion_table_stays_smooth_after_t_100() -> None:
    m = FLAPPING_CASES["flapping_wing_wbd2004"].case_spec().motion
    end = 25.0 * m.period
    lines = [ln for ln in flapping_motion_table(m, end_time=end).splitlines() if "((" in ln]
    rows = np.array([[float(v) for v in re.findall(r"[-+0-9.eE]+", ln)] for ln in lines])
    t, x, pitch = rows[:, 0], rows[:, 1], rows[:, 6]
    exact = np.linspace(0.0, end, len(t))
    assert t[-1] > 200.0
    assert np.abs(t - exact).max() < 1e-8

    kin = m.kinematics.evaluate(exact)
    for name, y, amplitude in (
        ("x", x, m.stroke_amplitude),
        ("pitch_dev_deg", pitch, m.pitch_amplitude_deg),
    ):
        noise = _acceleration(t, y) - _acceleration(exact, np.asarray(kin[name]))
        # With 8 digits: 0.5 % of the peak acceleration before t = 100, 4.7 % after it.
        assert np.abs(noise).max() < 1e-3 * amplitude * m.omega**2, name


# --- D5.2: the mean over an uneven time step ----------------------------------
def test_the_loader_averages_over_time_not_over_samples(tmp_path: Path) -> None:
    motion = FlappingMotionSpec(
        stroke_amplitude=1.4,
        frequency=1.0 / (math.pi * 2.8),
        pitch_amplitude_deg=45.0,
        ramp_cycles=0.0,
    )
    spec = FlappingWingSpec(name="wbd_test", reynolds=75.0, motion=motion, end_time_cycles=16.0)
    n_l, n_d = wbd_quasi_steady_normalisers(
        motion.kinematics, rho=RHO_INF, chord=spec.chord, span=spec.span
    )
    # The time step is about four times shorter where the lift is high than where it is low.
    s = 2.0 * math.pi * np.arange(16 * 400 + 1) / 400.0
    phase = s + 0.6 * (np.cos(s) - 1.0)
    t = phase / motion.omega
    lift = 0.45 * n_l * (1.0 + 0.8 * np.sin(phase))
    speed = -np.sin(phase)
    fx = -0.7 * n_d * speed * np.abs(speed)  # opposes the motion; mean drag is half its peak
    post = tmp_path / "postProcessing"
    (post / "forces1" / "0").mkdir(parents=True)
    (post / "forces1" / "0" / "force.dat").write_text(
        "".join(
            f"{ti:.12g} (({a:.10g} {b:.10g} 0) (0 0 0) (0 0 0)) ((0 0 0)(0 0 0)(0 0 0))\n"
            for ti, a, b in zip(t, fx, lift, strict=True)
        )
    )
    case_dir = CaseDir(
        run_id="uneven",
        spec=spec,
        host_path=tmp_path,
        remote_path=Path("/case"),
        provenance=run_tuple(),
    )
    handle = ResultHandle(case_dir=case_dir, returncode=0, output_host_path=post)
    solve = OpenFOAMSolver().load(handle)
    assert abs(float(np.mean(lift / n_l)) - 0.45) > 0.05  # the plain mean of the samples is far off
    assert solve.scalars["mean_lift_coefficient"] == pytest.approx(0.45, rel=2e-3)
    assert solve.scalars["mean_drag_coefficient"] == pytest.approx(0.35, rel=2e-3)
    assert solve.cl == solve.scalars["mean_lift_coefficient"]
    assert solve.cd == solve.scalars["mean_drag_coefficient"]
