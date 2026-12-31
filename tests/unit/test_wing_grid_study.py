"""The flapping-wing grid study: a true mesh family, unchanged registered cases, and the approved rule.

The rule was approved before any run (docs/operator/flapping-wing-compute-plan.md) and is pinned here,
on made-up series only.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any

import numpy as np
import pytest
from aero.adapters.openfoam._foam_common import RHO_INF, cell_ratio
from aero.adapters.openfoam.flapping_wing import write_flapping_wing_case
from aero.postprocess.flapping_forces import wbd_quasi_steady_normalisers
from aero.vv import BenchmarkError
from aero.vv._base import SolveFailedError
from aero.vv.flapping import FLAPPING_CASES

pytestmark = [pytest.mark.stage_24]

REPO = Path(__file__).resolve().parents[2]


def _load() -> Any:
    name = "wing_grid_study"
    spec = importlib.util.spec_from_file_location(name, REPO / "scripts" / f"{name}.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


study = _load()
SYM, ADV = study.WINGS

#: (all generated files, config_hash) of the registered cases on commit 6fcc208, before the study.
REGISTERED = {
    "flapping_wing_wbd2004": (
        "cc574742b3725296cd9db8bc1f2de2c4b5fdab4e13622bb54fdc1e70675c6103",
        "d180f63ca206802aa64f8ab3588634aa9ff2cf4b1460db994a12be072117b332",
    ),
    "flapping_wing_wbd2004_advanced": (
        "056c2f41b43209fbe32a69492292de4ddd7b722ae09f0bee4d53ed2f2e104d1b",
        "e4c36beb3a6f205c43d84bed56b02ccad4a313befd9bfc406253f048c42e92c7",
    ),
    "flapping_wing_wbd2004_delayed": (
        "e2a2cdbf9e59ad38077fafb8aa606801cc1ec85459fce4263d015b87d3ff1ade",
        "1c9f2678d978440fa419ad7540ce71610118fbb3ed7b05898484b4a448a304e2",
    ),
}


# --- the registered cases are the ones the recorded runs solved ---------------------
@pytest.mark.parametrize("name", sorted(REGISTERED))
def test_the_registered_cases_are_unchanged(name: str, tmp_path: Path) -> None:
    write_flapping_wing_case(FLAPPING_CASES[name].case_spec(), tmp_path)
    total = hashlib.sha256()
    for path in sorted(p for p in tmp_path.rglob("*") if p.is_file()):
        total.update(f"{path.relative_to(tmp_path)}\n".encode() + path.read_bytes())
    assert (total.hexdigest(), study.case_hash(FLAPPING_CASES[name])) == REGISTERED[name]


# --- refinement ----------------------------------------------------------------------
@pytest.mark.parametrize("ratio", [4.0 / 3.0, 3.0 / 4.0])
def test_refined_scales_every_cell(ratio: float) -> None:
    case: Any = FLAPPING_CASES[ADV]
    base, new = case.case_spec(), case.refined(ratio).case_spec()
    assert case.refined(ratio).name == ADV
    assert (new.max_courant, new.motion) == (base.max_courant, base.motion)
    assert new.radial_first_cell == pytest.approx(ratio * base.radial_first_cell)
    assert new.background_cells == pytest.approx(base.background_cells / ratio)
    assert new.n_azimuthal == pytest.approx(base.n_azimuthal / ratio, abs=0.5)
    length = base.component_radius_chords - 0.5 * base.thickness_ratio
    growth = cell_ratio(length, base.n_radial, base.radial_first_cell)
    # A family: one new cell covers what `ratio` cells of the base mesh cover.
    assert cell_ratio(length, new.n_radial, new.radial_first_cell) == pytest.approx(
        growth**ratio, abs=0.001
    )


def test_scaling_by_nothing_is_refused() -> None:
    case: Any = FLAPPING_CASES[SYM]
    assert case.refined(1.0).case_spec() == case.case_spec()
    assert case.refined(1000.0).case_spec().background_cells == 9  # the least the spec allows
    for bad in (case.refined, case.with_cycles, case.refined_dt):
        with pytest.raises(ValueError, match="> 0"):
            bad(0.0)


@pytest.mark.parametrize("wing", study.WINGS)
def test_the_study_points_are_those_of_the_plan(wing: str) -> None:
    points = {g: study.study_case(wing, g).case_spec() for g in study.GRIDS}
    assert {g: study.n_cells(s) for g, s in points.items()} == {
        "present": 42_560,
        "coarse": 23_844,
        "fine": 75_580,
        "double-dt": 42_560,
        "half-dt": 42_560,
    }
    assert [round(s.max_courant, 2) for s in points.values()] == [2.0, 1.5, 2.67, 4.0, 1.0]
    end = {g: s.end_time_cycles * s.motion.period for g, s in points.items()}
    assert end.pop("present") > 14 * points["present"].motion.period > 100.0
    assert all(11 * points["fine"].motion.period < t < 100.0 for t in end.values())
    # The present setting is the registered case, only shorter.
    registered = FLAPPING_CASES[wing].case_spec()
    assert points["present"] == registered.model_copy(update={"end_time_cycles": 14.25})


@pytest.mark.parametrize(("name", "grid"), [(study.DELAYED, "fine"), (SYM, "finest")])
def test_anything_else_is_not_a_study_point(name: str, grid: str) -> None:
    with pytest.raises(study.StudyError):
        study.study_case(name, grid)


# --- the rule for one part ---------------------------------------------------------------
SIZES = (2.0, 1.0, 0.5)


def test_the_approved_limits() -> None:
    assert (study.MAX_UNCERTAINTY, study.WINDOW, study.SAFETY) == (0.08, (9, 11), 1.25)
    assert (study.MIN_ORDER, study.MAX_ORDER, study.RANGE_FACTOR) == (0.5, 2.0, 3.0)
    assert (study.JUMP, study.JUMP_CYCLES, study.MAX_JUMPS) == (0.1, (13, 14), 10)
    assert math.isclose(study.RATIO, 4.0 / 3.0)


@pytest.mark.parametrize("sizes", [SIZES, (4 / 3, 1.0, 3 / 4), (1.33, 1.0, 0.76)])
@pytest.mark.parametrize("order", [0.6, 1.0, 1.9])
def test_steady_convergence_uses_the_grid_convergence_index(
    order: float, sizes: tuple[float, float, float]
) -> None:
    """An exact power law: the index must find its order and its error on the present setting."""
    limit = 0.48
    coarse, present, fine = (limit - 0.01 * s**order for s in sizes)
    got = study.numerical_uncertainty((coarse, present, fine), sizes)
    assert got.method == "GCI"
    assert got.order == pytest.approx(order, abs=1e-6)
    assert got.fraction == pytest.approx(1.25 * (limit - present) / present, rel=1e-6)


def test_an_order_above_two_counts_as_two() -> None:
    """The smaller order gives the larger uncertainty."""
    values = tuple(0.48 - 0.01 * s**3 for s in SIZES)
    got = study.numerical_uncertainty(values, SIZES)
    assert got.order == pytest.approx(3.0) and got.method == "GCI with order 2"
    step = values[2] - values[1]
    assert got.fraction == pytest.approx(1.25 * step * 4.0 / 3.0 / values[1])
    assert got.fraction > 1.25 * 0.01 / values[1]


@pytest.mark.parametrize(
    "values",
    [
        (0.46, 0.47, 0.46),  # goes back
        (0.46, 0.47, 0.49),  # the steps grow, which the library function calls monotone
        (0.46, 0.47, 0.4775),  # steady, but with an order of 0.4
        (0.46, 0.47, 0.47),  # no second step, so no order
    ],
)
def test_anything_else_uses_the_largest_difference(values: tuple[float, float, float]) -> None:
    got = study.numerical_uncertainty(values, SIZES)
    assert got.fraction == pytest.approx(3.0 * (max(values) - min(values)) / values[1])
    assert got.method.startswith("3 x largest difference")


def test_nonsense_is_refused() -> None:
    with pytest.raises(study.StudyError, match="zero"):
        study.numerical_uncertainty((0.1, 0.0, 0.1), SIZES)
    with pytest.raises(study.StudyError, match="ordered"):
        study.numerical_uncertainty((0.1, 0.2, 0.3), (1.0, 1.0, 0.5))


# --- made-up runs ------------------------------------------------------------------------
STEPS = {"present": 400, "coarse": 400, "fine": 400, "double-dt": 200, "half-dt": 800}


def _forces(
    run_dir: Path,
    spec: Any,
    lift: float,
    *,
    steps: int = 400,
    cycles: float | None = None,
    jumps: int = 0,
    drift: float = 0.0,
) -> None:
    """A periodic wing whose lift is wrong at the start; ``jumps`` spikes per cycle after t = 100."""
    period = spec.motion.period
    n_l, _ = wbd_quasi_steady_normalisers(
        spec.motion.kinematics, rho=RHO_INF, chord=spec.chord, span=spec.span
    )
    n = round((cycles or spec.end_time_cycles) * steps)
    t = np.arange(1, n + 1) * period / steps
    cycle = t / period
    level = lift * np.where(cycle < 5.0, 2.0, 1.0 + drift * cycle)
    fy = n_l * level * (1.0 + 0.8 * np.sin(4.0 * math.pi * cycle))
    if jumps:
        # Down in the upper half of the stroke's lift and up in the lower half: mean and amplitude
        # stay, so the convergence rule does not see them.
        place = np.arange(1, n + 1) % steps - (steps // 4 - 3 * (jumps // 2))
        hit = (t > 100.0) & (place >= 0) & (place < 3 * jumps) & (place % 3 == 0)
        fy = fy + np.where(hit, np.where(place < 3 * (jumps // 2), -0.15, 0.15), 0.0)
    path = study.force_file(run_dir)
    path.parent.mkdir(parents=True)
    path.write_text(
        "".join(
            f"{a:.12g} ((0.01 {y:.10g} 0) (0 0 0) (0 0 0))\n" for a, y in zip(t, fy, strict=True)
        )
    )


@pytest.fixture
def finished(tmp_path: Path) -> Any:
    """A finished study that converges steadily; `write` replaces one of its points."""
    records = tmp_path / "records"
    records.mkdir()
    count = iter(range(100))

    def write(name: str, grid: str, lift: float, *, how: Any = None, **changes: Any) -> None:
        case = study.study_case(name, grid)
        run_dir = tmp_path / f"{name}-{grid}-{next(count)}" / "postProcessing"
        _forces(run_dir, case.case_spec(), lift, **({"steps": STEPS[grid]} | (how or {})))
        record = {
            "case": name,
            "grid": grid,
            "git_sha": "a" * 40,
            "config_hash": study.case_hash(case),
            "mlflow_run_id": f"{name}-{grid}",
            "run_dir": str(run_dir),
            "force_sha256": study.sha256(study.force_file(run_dir)),
        }
        (records / f"{name}.{grid}.json").write_text(json.dumps(record | changes))

    for wing in study.WINGS:
        write(wing, "present", 0.4700)
        write(wing, "coarse", 0.4760)
        write(wing, "fine", 0.4665)
        write(wing, "double-dt", 0.4560)
        write(wing, "half-dt", 0.4770)
    return SimpleNamespace(records=records, write=write, out=tmp_path / "out.json")


def _assess(f: Any) -> tuple[int, dict[str, Any]]:
    rc = study.main(["assess", "--records", str(f.records), "--out", str(f.out)])
    return rc, json.loads(f.out.read_text()) if f.out.exists() else {}


def test_all_three_cases_may_start(finished: Any) -> None:
    rc, out = _assess(finished)
    assert rc == 0
    assert out["start"] == [SYM, ADV, study.DELAYED] and out["waits"] == []
    wing = out["wings"][SYM]
    present = wing["points"]["present"]
    assert present["lift"] == pytest.approx(0.47, rel=1e-3)  # not the start-up
    assert present["steps_per_cycle"] == pytest.approx(400, abs=1)
    assert (wing["mesh"]["method"], wing["time_step"]["method"]) == ("GCI", "GCI")
    assert wing["time_step"]["order"] == pytest.approx(1.0, abs=0.02)
    # The two parts are added, not combined by squares.
    assert wing["uncertainty"] == pytest.approx(
        wing["mesh"]["fraction"] + wing["time_step"]["fraction"]
    )
    assert 0.0 < wing["uncertainty"] < 0.08
    assert out["test"][ADV] == {"jumps": {"13": 0, "14": 0}, "settled": True, "passed": True}


@pytest.mark.parametrize("grid", ["fine", "half-dt"])
def test_a_wing_over_the_limit_waits_alone(finished: Any, grid: str) -> None:
    finished.write(ADV, grid, 0.4850)
    rc, out = _assess(finished)
    assert rc == 0
    assert (out["start"], out["waits"]) == ([SYM, study.DELAYED], [ADV])
    assert "over 8%" in out["wings"][ADV]["waits_because"]


def test_spikes_after_t_100_stop_everything(finished: Any) -> None:
    finished.write(ADV, "present", 0.4700, how={"jumps": 20})
    rc, out = _assess(finished)
    assert rc == 3
    assert out["start"] == [] and len(out["waits"]) == 3
    assert out["test"][ADV] == {"jumps": {"13": 20, "14": 20}, "settled": True, "passed": False}
    assert out["test"][SYM]["passed"]


def test_a_few_spikes_are_allowed(finished: Any) -> None:
    # Each made-up spike counts once: its neighbours see half of it, 0.075.
    finished.write(ADV, "present", 0.4700, how={"jumps": 9})
    rc, out = _assess(finished)
    assert rc == 0 and out["test"][ADV]["jumps"] == {"13": 9, "14": 9}
    finished.write(ADV, "present", 0.4700, how={"jumps": 10})
    assert _assess(finished)[0] == 3


def test_a_present_run_that_does_not_settle_fails_the_test(finished: Any) -> None:
    finished.write(SYM, "present", 0.4700, how={"drift": 0.05})
    rc, out = _assess(finished)
    assert rc == 3 and out["test"][SYM]["settled"] is False and out["start"] == []


def test_a_study_run_that_does_not_settle_or_is_missing_holds_its_wing(finished: Any) -> None:
    finished.write(SYM, "fine", 0.4665, how={"drift": 0.05})
    (finished.records / f"{ADV}.half-dt.json").unlink()
    rc, out = _assess(finished)
    assert rc == 0 and out["start"] == [study.DELAYED]
    assert out["wings"][SYM]["waits_because"] == "not settled: fine"
    assert out["wings"][ADV]["waits_because"] == "missing: half-dt"


def test_without_both_tests_there_is_no_decision(finished: Any) -> None:
    (finished.records / f"{SYM}.present.json").unlink()
    assert _assess(finished) == (2, {})


@pytest.mark.parametrize(
    "changes", [{"config_hash": "0" * 64}, {"force_sha256": "0" * 64}, {"git_sha": "b" * 40}]
)
def test_a_record_that_does_not_fit_gives_no_decision(finished: Any, changes: Any) -> None:
    finished.write(SYM, "fine", 0.4665, **changes)
    assert _assess(finished) == (2, {})


def test_a_run_that_stopped_early_is_refused(tmp_path: Path) -> None:
    spec = study.study_case(SYM, "fine").case_spec()
    _forces(tmp_path, spec, 0.47, cycles=10.5)
    with pytest.raises(study.StudyError, match="10 whole cycles, 11 are needed"):
        study.measure(tmp_path, spec)


# --- the run command ---------------------------------------------------------------------
@pytest.fixture
def cluster(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Any:
    """`run` with the cluster replaced: the runner writes forces instead of solving."""
    seen = SimpleNamespace(calls=[], metrics={}, tags={}, error=None, how={})

    class Runner:
        def __init__(self, **kw: Any) -> None:
            seen.runner = kw

        def measure_scalar(self, case: Any, metric: str, *, provenance: Any, repo_root: Any) -> Any:
            seen.calls.append((case.name, metric))
            if seen.error is not None and not isinstance(seen.error, SolveFailedError):
                raise seen.error
            run_dir = tmp_path / f"run{len(seen.calls)}" / "postProcessing"
            _forces(run_dir, case.case_spec(), 0.47, **seen.how)
            if seen.error is not None:
                seen.error.output, seen.error.mlflow_run_id = run_dir, "r1"
                raise seen.error
            return SimpleNamespace(run_dir=str(run_dir), mlflow_run_id="r1", n_elements=42_560)

    class Client:
        def __init__(self, **_: Any) -> None: ...

        def log_metric(self, _run: str, key: str, value: float) -> None:
            seen.metrics[key] = value

        def set_tag(self, _run: str, key: str, value: str) -> None:
            seen.tags[key] = value

    tracking: Any = ModuleType("mlflow.tracking")
    tracking.MlflowClient = Client
    monkeypatch.setitem(sys.modules, "mlflow", ModuleType("mlflow"))
    monkeypatch.setitem(sys.modules, "mlflow.tracking", tracking)
    monkeypatch.setattr("aero.vv.BenchmarkRunner", Runner)
    monkeypatch.setattr("aero.cli._vv_settings", lambda _root: ("uri", "experiment", "sif"))
    monkeypatch.setattr("aero.provenance.db.resolve_dsn", lambda: "dsn")
    monkeypatch.setattr(
        "aero.provenance.four_fold.compute_provenance",
        lambda **_kw: SimpleNamespace(git_sha="a" * 40, config_hash="c" * 64),
    )
    seen.record = tmp_path / "records" / f"{SYM}.present.json"
    seen.argv = ["run", "--case", SYM, "--grid", "present", "--record", str(seen.record)]
    return seen


def test_run_records_where_the_forces_are(cluster: Any) -> None:
    assert study.main(cluster.argv) == 0
    record = json.loads(cluster.record.read_text())
    assert record["force_sha256"] == study.sha256(study.force_file(Path(record["run_dir"])))
    assert (record["case"], record["grid"], record["mlflow_run_id"]) == (SYM, "present", "r1")
    assert cluster.metrics["mean_lift_cycles_9_to_11"] == pytest.approx(0.47, rel=1e-3)
    assert cluster.tags == {"wing_study_grid": "present"}
    assert cluster.runner["executor"].long_timeout_s == 72 * 3600


def test_a_run_that_does_not_settle_still_has_a_record(cluster: Any) -> None:
    """A failed test is a result: the spikes are counted from this run."""
    cluster.error = SolveFailedError("no steady state", reason="not-converged", case_dir=None)
    cluster.how = {"drift": 0.05, "jumps": 20}
    assert study.main(cluster.argv) == 5
    record = json.loads(cluster.record.read_text())
    assert record["mlflow_run_id"] == "r1"
    spec = study.study_case(SYM, "present").case_spec()
    got = study.measure(Path(record["run_dir"]), spec)
    assert not got.settled and min(got.jumps) >= 10


@pytest.mark.parametrize(
    "error",
    [
        BenchmarkError("lost to infrastructure"),
        SolveFailedError("diverged", reason="solver-crashed", case_dir=None),
    ],
)
def test_a_failed_run_leaves_no_record_and_a_finished_one_is_not_repeated(
    cluster: Any, error: Exception
) -> None:
    cluster.error = error
    assert study.main(cluster.argv) == 1
    assert not cluster.record.exists()
    cluster.error = None
    assert study.main(cluster.argv) == 0
    assert study.main(cluster.argv) == 2
    assert len(cluster.calls) == 2
