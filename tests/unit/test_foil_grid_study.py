"""The plunging-foil grid study: a true mesh family, the same present mesh, and the approved rule.

The study compares new coarse and fine runs with the wave-2 runs of 2026-12-26, so the present mesh
must stay exactly what those runs solved. Its rule was approved before any run
(docs/operator/plunging-foil-compute-plan.md) and is pinned here.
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
from aero.adapters.openfoam._foam_common import cell_ratio
from aero.adapters.openfoam.plunging_airfoil import write_plunging_airfoil_case
from aero.vv import BenchmarkError
from aero.vv.unsteady import UNSTEADY_CASES

pytestmark = [pytest.mark.stage_24]

REPO = Path(__file__).resolve().parents[2]
FOILS = sorted(n for n in UNSTEADY_CASES if n.startswith("plunging_airfoil_hg2007"))
CELLS = (18_800, 42_000, 94_500)


def _load() -> Any:
    name = "foil_grid_study"
    spec = importlib.util.spec_from_file_location(name, REPO / "scripts" / f"{name}.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


study = _load()

#: One digest per case over all its generated files, from commit ffc860f, which the wave-2 runs
#: used. St 0.4 runs longer now, so its controlDict is left out of its digest.
WAVE2_CASE_DIGESTS = {
    "plunging_airfoil_hg2007": "54183b2e639c769350b2811846db74f59a7b1b30e7663bfe95b3af49e04037a7",
    "plunging_airfoil_hg2007_st02": "e832ae53ead135e6bedc5ca6df04b13e31b1484dd2590f7112afd9306e3fcb22",
    "plunging_airfoil_hg2007_st02_lm": "737b833fc0a880b0e4a3820f4083d6eaef7ecb557107ba411f401c9e7499c871",
    "plunging_airfoil_hg2007_st03": "ce47231bd170cd827f24b5470bc321c74b37636951d6baf4217c9053ffa55f53",
    "plunging_airfoil_hg2007_st03_lm": "72c8edfbc4956bacc9945887c0b4d03437c672d7639dd569a7c34f5a9825b550",
}


def _case_digest(name: str, folder: Path) -> str:
    write_plunging_airfoil_case(UNSTEADY_CASES[name].case_spec(), folder)
    total = hashlib.sha256()
    for part in ("0", "constant", "system"):
        for path in sorted((folder / part).iterdir()):
            if name == "plunging_airfoil_hg2007" and path.name == "controlDict":
                continue
            total.update(f"{part} {path.name}\n".encode() + path.read_bytes())
    return total.hexdigest()


# --- the present mesh is the one the recorded runs solved -------------------------
@pytest.mark.parametrize("name", FOILS)
def test_the_present_mesh_is_unchanged(name: str, tmp_path: Path) -> None:
    assert _case_digest(name, tmp_path) == WAVE2_CASE_DIGESTS[name]


def test_st04_runs_103_cycles(tmp_path: Path) -> None:
    spec = UNSTEADY_CASES["plunging_airfoil_hg2007"].case_spec()
    assert spec.end_time_convective * spec.motion.frequency == pytest.approx(103.0)
    write_plunging_airfoil_case(spec, tmp_path)
    assert "endTime         90.125;" in (tmp_path / "system" / "controlDict").read_text()


# --- refinement --------------------------------------------------------------------
@pytest.mark.parametrize("name", FOILS)
@pytest.mark.parametrize("ratio", [1.5, 1.0 / 1.5])
def test_refined_scales_every_cell(name: str, ratio: float) -> None:
    case: Any = UNSTEADY_CASES[name]
    base, new = case.case_spec(), case.refined(ratio).case_spec()
    assert case.refined(ratio).name == name
    assert new.max_courant == base.max_courant and new.motion == base.motion
    for count, first in (
        ("n_normal", "first_cell_height"),
        ("n_front", "first_cell_front"),
        ("n_wake", "first_cell_wake"),
    ):
        assert getattr(new, first) == pytest.approx(ratio * getattr(base, first))
        length = base.farfield_extent_chords
        growth = cell_ratio(length, getattr(base, count), getattr(base, first))
        # A family: one new cell covers what `ratio` cells of the base mesh cover.
        assert cell_ratio(length, getattr(new, count), getattr(new, first)) == pytest.approx(
            growth**ratio, abs=0.004
        )
    assert new.n_surface == pytest.approx(base.n_surface / ratio)


def test_scaling_by_nothing_is_refused() -> None:
    case: Any = UNSTEADY_CASES["plunging_airfoil_hg2007_st02"]
    assert case.refined(1.0).case_spec() == case.case_spec()
    for bad in (case.refined, case.with_cycles, case.refined_dt):
        with pytest.raises(ValueError, match="> 0"):
            bad(0.0)


def test_the_study_points() -> None:
    fine = study.study_case("plunging_airfoil_hg2007_st03_lm", "fine").case_spec()
    assert (fine.n_surface, fine.n_normal, fine.n_front, fine.n_wake) == (135, 105, 72, 108)
    assert fine.first_cell_height == pytest.approx(0.002 / 1.5)
    assert fine.end_time_convective * fine.motion.frequency == pytest.approx(12.25)
    half = study.study_case("plunging_airfoil_hg2007_st02", "half-dt").case_spec()
    assert half.max_courant == 0.5 and half.n_surface == 90
    for name, grid in (
        ("plunging_airfoil_hg2007_st02_lm", "half-dt"),
        ("plunging_airfoil_hg2007", "fine"),
        ("plunging_airfoil_hg2007_st02", "finest"),
    ):
        with pytest.raises(study.StudyError):
            study.study_case(name, grid)


# --- the rule ----------------------------------------------------------------------
def test_the_approved_limits() -> None:
    assert (study.MAX_UNCERTAINTY, study.WINDOW, study.SAFETY) == (0.05, (9, 12), 1.25)
    assert (study.ORDER_RANGE, study.RANGE_FACTOR, study.RATIO) == ((1.0, 2.0), 3.0, 1.5)


@pytest.mark.parametrize("order", [1.2, 1.5, 1.9])
def test_steady_convergence_uses_the_grid_convergence_index(order: float) -> None:
    """An exact power law: the index must find its order and its error on the present mesh."""
    limit, h = 0.15, [n**-0.5 for n in CELLS]
    coarse, present, fine = (limit - 0.8 * x**order for x in h)
    got = study.numerical_uncertainty(coarse, present, fine, cells=CELLS)
    assert got.method == "GCI"
    assert got.order == pytest.approx(order, abs=1e-6)
    assert got.fraction == pytest.approx(1.25 * (limit - present) / present, rel=1e-6)


@pytest.mark.parametrize(
    "values",
    [
        (0.13, 0.12, 0.13),  # goes back
        (0.12, 0.13, 0.15),  # the steps grow, which the library function calls monotone
        (0.12, 0.13, 0.131),  # far above second order
        (0.10, 0.12, 0.138),  # below first order
    ],
)
def test_anything_else_uses_the_largest_difference(values: tuple[float, float, float]) -> None:
    got = study.numerical_uncertainty(*values, cells=CELLS)
    assert got.fraction == pytest.approx(3.0 * (max(values) - min(values)) / values[1])
    assert got.method.startswith("3 x largest difference")


def test_three_equal_meshes_have_no_uncertainty() -> None:
    assert study.numerical_uncertainty(0.13, 0.13, 0.13, cells=CELLS).fraction == 0.0


# --- records and the decision ---------------------------------------------------------
def _forces(run_dir: Path, spec: Any, thrust: float, cycles: float = 12.25) -> None:
    """A periodic run whose thrust is wrong before the counted cycles, as in a start-up."""
    period = 1.0 / spec.motion.frequency
    t = np.arange(1e-4, cycles * period, period / 40.0)
    level = np.where(t < 7.9 * period, 2.0 * thrust, thrust)
    fx = -0.5 * level * (1.0 + 0.5 * np.sin(4.0 * math.pi * t / period))
    path = study.force_file(run_dir)
    path.parent.mkdir(parents=True)
    path.write_text(
        "\n".join(f"{a:.8g} (({x:.8g} 0 0) (0 0 0) (0 0 0))" for a, x in zip(t, fx, strict=True))
    )


@pytest.fixture
def finished(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Any:
    """A finished study that converges steadily; `write` replaces one of its points."""
    records, runs = tmp_path / "records", tmp_path / "runs"
    records.mkdir()
    present: dict[str, Any] = {}
    count = iter(range(100))

    def write(name: str, grid: str, thrust: float, **changes: Any) -> None:
        case = study.study_case(name, grid)
        run_dir = runs / f"{name}-{grid}-{next(count)}" / "postProcessing"
        _forces(run_dir, case.case_spec(), thrust)
        record = {
            "case": name,
            "grid": grid,
            "git_sha": "a" * 40,
            "config_hash": study.case_hash(case),
            "mlflow_run_id": f"{name}-{grid}",
            "run_dir": str(run_dir),
            "force_sha256": study.sha256(study.force_file(run_dir)),
            "n_cells": {"coarse": CELLS[0], "fine": CELLS[2], "half-dt": CELLS[1]}[grid],
        }
        (records / f"{name}.{grid}.json").write_text(json.dumps(record | changes))

    for name in study.PRESENT:
        folder = runs / f"{name}-present"
        _forces(folder / "postProcessing", UNSTEADY_CASES[name].case_spec(), 0.200)
        digest = study.sha256(study.force_file(folder / "postProcessing"))
        present[name] = study.Wave2("wave2", folder.name, digest)
        write(name, "coarse", 0.1965)
        write(name, "fine", 0.202)
        if name in study.HALF_DT_CASES:
            write(name, "half-dt", 0.201)
    monkeypatch.setattr(study, "PRESENT", present)
    return SimpleNamespace(records=records, runs=runs, write=write, tmp=tmp_path)


def _assess(f: Any) -> int:
    argv = ["assess", "--records", str(f.records), "--runs-root", str(f.runs)]
    return int(study.main([*argv, "--out", str(f.tmp / "out.json")]))


def test_block_b_may_start_when_all_four_cases_are_within_the_limit(finished: Any) -> None:
    assert _assess(finished) == 0
    out = json.loads((finished.tmp / "out.json").read_text())
    assert out["block_b_may_start"] is True and len(out["cases"]) == 4
    case = out["cases"]["plunging_airfoil_hg2007_st02"]
    assert case["cells"] == {"coarse": CELLS[0], "present": CELLS[1], "fine": CELLS[2]}
    assert case["thrust"]["present"] == pytest.approx(0.2, rel=1e-3)  # not the start-up
    assert case["method"] == "GCI" and 0.0 < case["uncertainty"] < 0.05
    assert case["half_time_step"]["change"] == pytest.approx(0.005, abs=1e-3)


def test_one_case_over_the_limit_stops_block_b(finished: Any) -> None:
    finished.write("plunging_airfoil_hg2007_st03_lm", "fine", 0.190)
    assert _assess(finished) == 3
    assert json.loads((finished.tmp / "out.json").read_text())["block_b_may_start"] is False


@pytest.mark.parametrize(
    "changes", [{"config_hash": "0" * 64}, {"force_sha256": "0" * 64}, {"git_sha": "b" * 40}]
)
def test_a_record_that_does_not_fit_gives_no_decision(finished: Any, changes: Any) -> None:
    finished.write("plunging_airfoil_hg2007_st02", "fine", 0.202, **changes)
    assert _assess(finished) == 2
    assert not (finished.tmp / "out.json").exists()


def test_an_unfinished_study_gives_no_decision(finished: Any) -> None:
    (finished.records / "plunging_airfoil_hg2007_st02.half-dt.json").unlink()
    assert _assess(finished) == 2


def test_a_run_that_stopped_early_is_refused(tmp_path: Path) -> None:
    spec = UNSTEADY_CASES["plunging_airfoil_hg2007_st02"].case_spec()
    _forces(tmp_path, spec, 0.13, cycles=11.5)
    with pytest.raises(study.StudyError, match="11 whole cycles"):
        study.window_thrust(tmp_path, spec)


# --- the run command ---------------------------------------------------------------
@pytest.fixture
def cluster(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Any:
    """`run` with the cluster replaced: the runner writes forces instead of solving."""
    seen = SimpleNamespace(calls=[], metrics={}, tags={}, fail=False)

    class Runner:
        def __init__(self, **kw: Any) -> None:
            seen.runner = kw

        def measure_scalar(self, case: Any, metric: str, *, provenance: Any, repo_root: Any) -> Any:
            seen.calls.append((case.name, metric))
            if seen.fail:
                raise BenchmarkError("diverged")
            run_dir = tmp_path / "run" / "postProcessing"
            _forces(run_dir, case.case_spec(), 0.131)
            return SimpleNamespace(run_dir=str(run_dir), mlflow_run_id="r1", n_elements=94_500)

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
    seen.record = tmp_path / "records" / "plunging_airfoil_hg2007_st02.fine.json"
    seen.argv = ["run", "--case", "plunging_airfoil_hg2007_st02", "--grid", "fine"]
    seen.argv += ["--record", str(seen.record)]
    return seen


def test_run_records_where_the_forces_are(cluster: Any) -> None:
    assert study.main(cluster.argv) == 0
    record = json.loads(cluster.record.read_text())
    assert record["force_sha256"] == study.sha256(study.force_file(Path(record["run_dir"])))
    assert (record["grid"], record["n_cells"]) == ("fine", 94_500)
    assert cluster.metrics["thrust_coefficient_cycles_9_to_12"] == pytest.approx(0.131, rel=1e-3)
    assert cluster.tags == {"foil_study_grid": "fine"}
    assert cluster.runner["executor"].long_timeout_s == 48 * 3600


def test_a_finished_point_is_not_run_again_and_a_failed_one_leaves_no_record(cluster: Any) -> None:
    cluster.fail = True
    assert study.main(cluster.argv) == 1
    assert not cluster.record.exists()
    cluster.fail = False
    assert study.main(cluster.argv) == 0
    assert study.main(cluster.argv) == 2
    assert len(cluster.calls) == 2


def test_study_runs_are_tagged_so_that_the_gate_ignores_them() -> None:
    """`measure_scalar` logs `<case>-sweep`; the gate asks for exactly `<case>`."""
    from aero.vv.report import case_filter

    for name in study.PRESENT:
        assert f"validation_tag = '{name}'" in case_filter(name, "OpenFOAM")
    source = (REPO / "aero" / "vv" / "_base.py").read_text(encoding="utf-8")
    assert '"validation_tag": f"{case.name}-sweep"' in source
