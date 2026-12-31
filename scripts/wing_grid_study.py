#!/usr/bin/env python
"""Grid and time-step study of the flapping wings (docs/operator/flapping-wing-compute-plan.md).

``run`` solves one study point: the present setting for 14 cycles, which is also the test across
t = 100, or a coarser mesh, a finer mesh, twice or half the time step for 11 cycles. It is logged
with the four provenance terms under ``<case>-sweep``, a tag the V&V gate ignores, so a study run can
never become a verdict. A JSON record says where its forces are.

``assess`` reads the records and applies the rule that the operator approved on 2026-12-31, before
any run. The registered cases stay where they are if the force spikes are still there after t = 100.
If they are gone, the delayed wing may start, and each of the other two if the numerical uncertainty
of its present setting is at most 8 % of its lift. It never reads the experiment.

    python scripts/wing_grid_study.py run --case flapping_wing_wbd2004 --grid fine \\
        --record /some/dir/flapping_wing_wbd2004.fine.json
    python scripts/wing_grid_study.py assess --records /some/dir --out /some/dir/assessment.json

Exit codes of ``run``: 0 done, 1 the solve failed, 2 study error, 4 provenance refused, 5 the solve
finished but did not settle (it has a record).
Exit codes of ``assess``: 0 the cases listed under ``start`` may start, 3 the test failed, 2 the study
is incomplete or a record does not match its files.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Any, NamedTuple

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))  # the code of this checkout, not of an installed one

WINGS = ("flapping_wing_wbd2004", "flapping_wing_wbd2004_advanced")
DELAYED = "flapping_wing_wbd2004_delayed"  # not studied: its lift does not repeat
GRIDS = ("present", "coarse", "fine", "double-dt", "half-dt")
RATIO = 4.0 / 3.0  # cell size between neighbouring meshes
CYCLES = {"present": 14.25}  # across t = 100 (cycle 11.4) and through cycles 13 and 14
STUDY_CYCLES = 11.25  # ends at t = 99, before the spikes
WINDOW = (9, 11)  # the cycles that count, from 1
MAX_UNCERTAINTY = 0.08  # mesh plus time step, of the mean lift on the present setting
SAFETY = 1.25  # ASME V&V 20, three points
MIN_ORDER, MAX_ORDER = 0.5, 2.0  # below: not used; above: 2 is used
RANGE_FACTOR = 3.0  # on the largest difference, without steady convergence
JUMP = 0.1  # vertical pressure force against the mean of its two neighbours
JUMP_CYCLES = (13, 14)
MAX_JUMPS = 10  # fewer than this in each of these cycles; 150 to 235 before the fix
SIF_NAME = "openfoam-esi.sif"


class StudyError(RuntimeError):
    """The study is incomplete, or a record does not describe the files it names."""


class Uncertainty(NamedTuple):
    """One part of the numerical uncertainty, as a fraction of the lift on the present setting."""

    fraction: float
    order: float | None
    method: str


class Measured(NamedTuple):
    """What the logged forces of one study point say."""

    lift: float  # mean over the counted cycles
    drag: float
    steps_per_cycle: float
    settled: bool  # the platform's own convergence rule, on the whole record
    jumps: tuple[int, ...]  # in the cycles of the test; empty for the shorter runs


# --- the study points ---------------------------------------------------------
def study_case(name: str, grid: str) -> Any:
    """The case that one study point solves. Mesh points keep the time step of the present one."""
    from aero.vv.flapping import FLAPPING_CASES

    if name not in WINGS:
        raise StudyError(f"{name!r} is not part of the study: {', '.join(WINGS)}")
    case: Any = FLAPPING_CASES[name]
    points = {
        "present": lambda: case,
        "coarse": lambda: case.refined(RATIO).refined_dt(1.0 / RATIO),
        "fine": lambda: case.refined(1.0 / RATIO).refined_dt(RATIO),
        "double-dt": lambda: case.refined_dt(2.0),
        "half-dt": lambda: case.refined_dt(0.5),
    }
    if grid not in points:
        raise StudyError(f"unknown grid {grid!r}: {', '.join(GRIDS)}")
    return points[grid]().with_cycles(CYCLES.get(grid, STUDY_CYCLES))


def n_cells(spec: Any) -> int:
    return int(4 * spec.n_azimuthal * spec.n_radial + spec.background_cells**2)


def case_hash(case: Any) -> str:
    from aero.provenance.four_fold import config_hash

    return config_hash(case.case_spec().model_dump(mode="json"))


def force_file(run_dir: Path) -> Path:
    return run_dir / "forces1" / "0" / "force.dat"


def sha256(path: Path) -> str:
    with path.open("rb") as fh:
        return hashlib.file_digest(fh, "sha256").hexdigest()


def measure(run_dir: Path, spec: Any) -> Measured:
    from aero.adapters.openfoam._foam_common import RHO_INF
    from aero.adapters.openfoam.force_io import read_force_history
    from aero.postprocess._base import Signal
    from aero.postprocess.cycle_detection import detect_cycle_convergence
    from aero.postprocess.flapping_forces import flapping_trace
    from aero.postprocess.phase_averaging import segment_cycles

    forces = read_force_history(force_file(run_dir))
    trace = flapping_trace(
        forces.t,
        forces.pressure,
        forces.viscous,
        motion=spec.motion.kinematics,
        rho=RHO_INF,
        chord=spec.chord,
        span=spec.span,
    )
    period = spec.motion.period
    t = np.asarray(trace.t)
    lift, drag = (
        segment_cycles(Signal.from_arrays(t, np.asarray(y), name=name), period=period)
        for name, y in (("lift", trace.cl), ("drag", trace.cd))
    )
    # Short of the end by more than the run's own surplus of a quarter cycle: it stopped early.
    whole = int(spec.end_time_cycles)
    if lift.n_cycles < whole:
        raise StudyError(f"{run_dir} holds {lift.n_cycles} whole cycles, {whole} are needed")
    first, last = WINDOW
    cycle = np.floor(t / period).astype(int) + 1
    push = np.asarray(forces.pressure)[:, 1]
    jump = np.abs(push[1:-1] - 0.5 * (push[:-2] + push[2:])) > JUMP
    return Measured(
        lift=float(np.mean(lift.per_cycle_mean[first - 1 : last])),
        drag=float(np.mean(drag.per_cycle_mean[first - 1 : last])),
        steps_per_cycle=float(((cycle >= first) & (cycle <= last)).sum()) / (last - first + 1),
        settled=detect_cycle_convergence(lift).converged,
        jumps=tuple(
            int(jump[cycle[1:-1] == c].sum()) for c in JUMP_CYCLES if whole >= max(JUMP_CYCLES)
        ),
    )


# --- the rule -----------------------------------------------------------------
def numerical_uncertainty(values: Sequence[float], sizes: Sequence[float]) -> Uncertainty:
    """The approved rule for one of the two parts.

    ``values`` are the mean lifts from coarse over present to fine, ``sizes`` the cell sizes or time
    steps that belong to them. Steady convergence means that both steps go the same way and the
    second one is smaller. `grid_convergence_index` calls a series monotone even when its steps
    grow, so that is checked here.
    """
    from aero.vv import BenchmarkError
    from aero.vv.mesh_sweep import GridPoint, grid_convergence_index

    coarse, present, fine = values
    if present == 0.0:
        raise StudyError("the lift on the present setting is zero")
    if not sizes[0] > sizes[1] > sizes[2] > 0.0:
        raise StudyError(f"the three settings are not ordered coarse to fine: {sizes}")
    fallback = RANGE_FACTOR * (max(values) - min(values)) / abs(present)
    step_1, step_2 = present - coarse, fine - present
    if step_1 * step_2 <= 0.0 or abs(step_2) >= abs(step_1):
        return Uncertainty(fallback, None, "3 x largest difference (no steady convergence)")
    points = [
        GridPoint(refinement_ratio=s / sizes[2], n_cells=1, representative_h=s, metric_value=v)
        for s, v in zip(reversed(sizes), reversed(values), strict=True)
    ]
    try:
        order, _, _, _ = grid_convergence_index((points[0], points[1], points[2]))
    except BenchmarkError:
        return Uncertainty(fallback, None, "3 x largest difference (no observed order)")
    if order < MIN_ORDER:
        return Uncertainty(fallback, order, "3 x largest difference (order below 0.5)")
    used = min(order, MAX_ORDER)
    gain = (sizes[1] / sizes[2]) ** used
    error = abs(step_2) * gain / (gain - 1.0)  # from the present setting to the limit
    method = "GCI" if used == order else "GCI with order 2"
    return Uncertainty(SAFETY * error / abs(present), order, method)


def load_record(path: Path) -> dict[str, Any]:
    """A study record whose forces and configuration are what it says."""
    record: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    case = study_case(record["case"], record["grid"])
    if record["config_hash"] != case_hash(case):
        raise StudyError(f"{path.name}: its config_hash is not that of this study point")
    if record["force_sha256"] != sha256(force_file(Path(record["run_dir"]))):
        raise StudyError(f"{path.name}: the forces in {record['run_dir']} have changed")
    spec = case.case_spec()
    record["n_cells"] = n_cells(spec)
    record["measured"] = measure(Path(record["run_dir"]), spec)
    return record


def _assess_wing(points: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """The uncertainty of one wing, or why it has none."""
    seen: dict[str, Measured] = {g: p["measured"] for g, p in points.items()}
    out: dict[str, Any] = {
        "points": {
            g: {
                "lift": m.lift,
                "drag": m.drag,
                "steps_per_cycle": round(m.steps_per_cycle, 1),
                "n_cells": points[g]["n_cells"],
                "settled": m.settled,
                "mlflow_run": points[g]["mlflow_run_id"],
            }
            for g, m in seen.items()
        },
        "within_limit": False,
    }
    missing = [g for g in GRIDS if g not in points]
    unsettled = [g for g, m in seen.items() if not m.settled]
    if missing or unsettled:
        why = [f"missing: {', '.join(missing)}"] if missing else []
        why += [f"not settled: {', '.join(unsettled)}"] if unsettled else []
        return out | {"waits_because": "; ".join(why)}
    mesh = ("coarse", "present", "fine")
    step = ("double-dt", "present", "half-dt")
    parts = {
        "mesh": numerical_uncertainty(
            [seen[g].lift for g in mesh], [points[g]["n_cells"] ** -0.5 for g in mesh]
        ),
        "time_step": numerical_uncertainty(
            [seen[g].lift for g in step], [1.0 / seen[g].steps_per_cycle for g in step]
        ),
    }
    total = sum(u.fraction for u in parts.values())
    out |= {k: u._asdict() for k, u in parts.items()}
    out |= {"uncertainty": total, "within_limit": total <= MAX_UNCERTAINTY}
    if not out["within_limit"]:
        out["waits_because"] = f"uncertainty {total:.1%}, over {MAX_UNCERTAINTY:.0%}"
    return out


def assess(records: Path) -> dict[str, Any]:
    loaded = {(r["case"], r["grid"]): r for r in map(load_record, sorted(records.glob("*.*.json")))}
    absent = [w for w in WINGS if (w, "present") not in loaded]
    if absent:
        raise StudyError(f"the test across t = 100 is missing for {', '.join(absent)}")
    commits = sorted({r["git_sha"] for r in loaded.values()})
    if len(commits) != 1:
        raise StudyError(f"the study runs come from different commits: {', '.join(commits)}")

    test = {}
    for wing in WINGS:
        m: Measured = loaded[wing, "present"]["measured"]
        test[wing] = {
            "jumps": dict(zip(map(str, JUMP_CYCLES), m.jumps, strict=True)),
            "settled": m.settled,
            "passed": m.settled and all(n < MAX_JUMPS for n in m.jumps),
        }
    passed = all(t["passed"] for t in test.values())
    wings = {w: _assess_wing({g: r for (c, g), r in loaded.items() if c == w}) for w in WINGS}
    start = [w for w in WINGS if wings[w]["within_limit"]] + [DELAYED] if passed else []
    return {
        "format": "aero-wing-grid-study/v1",
        "git_sha": commits[0],
        "rule": {
            "max_uncertainty": MAX_UNCERTAINTY,
            "cycles": list(WINDOW),
            "safety": SAFETY,
            "orders": [MIN_ORDER, MAX_ORDER],
            "jump": JUMP,
            "fewer_jumps_than": MAX_JUMPS,
        },
        "test": test,
        "test_passed": passed,
        "wings": wings,
        "start": start,
        "waits": [w for w in (*WINGS, DELAYED) if w not in start],
    }


# --- commands -----------------------------------------------------------------
def _nfs_root() -> Path:
    return Path("/mnt/aero-nfs") if os.path.ismount("/mnt/aero-nfs") else Path("/mnt/aero")


def _run(args: argparse.Namespace) -> int:
    from aero.adapters.openfoam.solver import OpenFOAMSolver
    from aero.cli import _SOLVER_VERSIONS, _vv_settings
    from aero.orchestration import LocalSSHExecutor
    from aero.provenance.db import resolve_dsn
    from aero.provenance.four_fold import ProvenanceError, compute_provenance
    from aero.vv import BenchmarkError, BenchmarkRunner
    from aero.vv._base import SolveFailedError
    from mlflow.tracking import MlflowClient

    record: Path = args.record
    if record.exists():
        raise StudyError(f"{record} exists: a finished study point is not run again")
    case = study_case(args.case, args.grid)
    spec = case.case_spec()
    tracking_uri, experiment, _ = _vv_settings(REPO)
    started = time.monotonic()
    try:
        provenance = compute_provenance(
            repo_root=REPO,
            container_sif=SIF_NAME,
            resolved_config=spec.model_dump(mode="json"),
            dvc_inputs=case.dvc_inputs,
        )
        runner = BenchmarkRunner(
            solver=OpenFOAMSolver(host_nfs_root=_nfs_root(), remote_nfs_root=Path("/mnt/aero")),
            executor=LocalSSHExecutor(
                host=args.host,
                ssh_user="root",
                repo_root=REPO,
                long_timeout_s=round(args.timeout_hours * 3600),
            ),
            tracking_uri=tracking_uri,
            experiment=experiment,
            db_dsn=resolve_dsn(),
            solver_version=_SOLVER_VERSIONS["openfoam"],
            stage="24",
        )
        seen = runner.measure_scalar(case, case.sweep_metric, provenance=provenance, repo_root=REPO)
        where = Path(seen.run_dir) if seen.run_dir else None
        run_id = seen.mlflow_run_id
    except ProvenanceError as exc:
        print(f"provenance error: {exc}", file=sys.stderr)
        return 4
    except SolveFailedError as exc:
        print(f"study run failed ({exc.reason}): {exc}", file=sys.stderr)
        if exc.reason != "not-converged":
            print(f"  MLflow run  {exc.mlflow_run_id}")
            return 1
        where, run_id = exc.output, exc.mlflow_run_id  # finished: its forces belong to the test
    except BenchmarkError as exc:
        print(f"study run failed: {exc}", file=sys.stderr)
        return 1
    hours = (time.monotonic() - started) / 3600
    assert where is not None and run_id is not None
    print(f"  MLflow run  {run_id}")
    run_dir = where
    m = measure(run_dir, spec)
    client = MlflowClient(tracking_uri=tracking_uri)
    client.log_metric(run_id, "mean_lift_cycles_9_to_11", m.lift)
    client.log_metric(run_id, "mean_drag_cycles_9_to_11", m.drag)
    client.set_tag(run_id, "wing_study_grid", args.grid)
    record.parent.mkdir(parents=True, exist_ok=True)
    record.write_text(
        json.dumps(
            {
                "case": args.case,
                "grid": args.grid,
                "git_sha": provenance.git_sha,
                "config_hash": provenance.config_hash,
                "mlflow_run_id": run_id,
                "run_dir": str(run_dir),
                "force_sha256": sha256(force_file(run_dir)),
                "wall_hours": round(hours, 2),
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"  case        {args.case} ({args.grid}, {n_cells(spec)} cells, {hours:.1f} h)")
    print(f"  lift, drag  {m.lift:.5f}, {m.drag:.5f} (cycles {WINDOW[0]} to {WINDOW[1]})")
    print(
        f"  steps       {m.steps_per_cycle:.0f} per cycle; settled: {'yes' if m.settled else 'NO'}"
    )
    if m.jumps:
        print(
            f"  jumps       {m.jumps} in cycles {JUMP_CYCLES}, fewer than {MAX_JUMPS} each allowed"
        )
    return 0 if m.settled else 5


def _assess(args: argparse.Namespace) -> int:
    result = assess(args.records)
    if args.out is not None:
        args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    for wing, t in result["test"].items():
        print(
            f"  test across t = 100, {wing}: {'passed' if t['passed'] else 'FAILED'} (jumps "
            f"{t['jumps']}, settled: {'yes' if t['settled'] else 'NO'})"
        )
    for wing, w in result["wings"].items():
        print(f"  {wing}")
        for grid, p in w["points"].items():
            print(
                f"    {grid:<10} lift {p['lift']:.4f}  drag {p['drag']:.4f}  "
                f"{p['steps_per_cycle']:.0f} steps per cycle, {p['n_cells']} cells"
            )
        for part in ("mesh", "time_step"):
            if part in w:
                u = w[part]
                order = "-" if u["order"] is None else f"{u['order']:.2f}"
                print(f"    {part:<10} {u['fraction']:.1%} ({u['method']}, order {order})")
        if "uncertainty" in w:
            print(f"    together   {w['uncertainty']:.1%} (limit {MAX_UNCERTAINTY:.0%})")
        if "waits_because" in w:
            print(f"    WAITS for the operator: {w['waits_because']}")
    if not result["test_passed"]:
        print("  the test across t = 100 failed: no registered case starts")
        return 3
    print("  may start: " + ", ".join(result["start"]))
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = ap.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="solve one study point")
    run.add_argument("--case", required=True, choices=WINGS)
    run.add_argument("--grid", required=True, choices=GRIDS)
    run.add_argument("--record", required=True, type=Path)
    run.add_argument("--host", default="aero-dev")
    run.add_argument("--timeout-hours", type=float, default=72.0)
    run.set_defaults(func=_run)
    judge = sub.add_parser("assess", help="apply the approved rule to the finished study")
    judge.add_argument("--records", required=True, type=Path)
    judge.add_argument("--out", type=Path, default=None)
    judge.set_defaults(func=_assess)
    args = ap.parse_args(argv)
    try:
        return int(args.func(args))
    except (StudyError, FileNotFoundError) as exc:
        print(f"study error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
