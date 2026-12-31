#!/usr/bin/env python
"""Grid and time-step study of the plunging foils (docs/operator/plunging-foil-compute-plan.md).

``run`` solves one study point (a coarse mesh, a fine mesh, or the present mesh with half the time
step) for 12 plunge cycles. It is logged with the four provenance terms under ``<case>-sweep``, a
tag the V&V gate ignores, so a study run can never become a verdict. A JSON record says where its
forces are.

``assess`` reads the records and the wave-2 runs, which are the present mesh, and applies the rule
that the operator approved on 2026-12-29, before any run: block B may start only if the numerical
uncertainty of the present mesh is at most 5 % of the thrust in all four cases. It never reads the
experiment, so a mesh cannot be preferred because it fits better.

    python scripts/foil_grid_study.py run --case plunging_airfoil_hg2007_st02 --grid fine \\
        --record /some/dir/plunging_airfoil_hg2007_st02.fine.json
    python scripts/foil_grid_study.py assess --records /some/dir --out /some/dir/assessment.json

Exit codes of ``assess``: 0 block B may start, 3 the operator decides, 2 the study is incomplete or
a record does not match its files.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path
from typing import Any, NamedTuple

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))  # the code of this checkout, not of an installed one

RATIO = 1.5  # cell size between neighbouring meshes
CYCLES = 12.25  # 12 whole cycles; the rest covers the first time step, which cuts a cycle short
WINDOW = (9, 12)  # the cycles that count, from 1. Checked on wave 2: within 0.2 % of the end value
MAX_UNCERTAINTY = 0.05  # of the thrust on the present mesh; fixed before any run
SAFETY = 1.25  # ASME V&V 20, three meshes
ORDER_RANGE = (1.0, 2.0)  # first order in time, second in space
RANGE_FACTOR = 3.0  # on the largest difference, when the three meshes do not converge steadily
GRIDS = ("coarse", "fine", "half-dt")
HALF_DT_CASES = ("plunging_airfoil_hg2007_st02", "plunging_airfoil_hg2007_st03")
SIF_NAME = "openfoam-esi.sif"


class Wave2(NamedTuple):
    """A recorded run on the present mesh (commit ffc860f, on `main`)."""

    mlflow_run_id: str
    run_dir: str
    force_sha256: str


PRESENT: dict[str, Wave2] = {
    "plunging_airfoil_hg2007_st02": Wave2(
        "7ea68de31e2543b994ff1867410edabd",
        "plunging_airfoil_hg2007_st02-20261226-131001-2f8687",
        "fc79611e6dda56245c72dbb048ae38051b4c291480efa277fd91d0627317cf65",
    ),
    "plunging_airfoil_hg2007_st02_lm": Wave2(
        "e1110e1ef311424994ff22aafddb3be0",
        "plunging_airfoil_hg2007_st02_lm-20261226-131004-d55c61",
        "91cbf91f0787b1fbfaf36246123218d425a8eeb0152853f9650b827d3e040df5",
    ),
    "plunging_airfoil_hg2007_st03": Wave2(
        "9ae3ddf055ed43e094e4d20f59bbaab7",
        "plunging_airfoil_hg2007_st03-20261226-131007-c38118",
        "84a13c567bfd3372224a1113d7899f3e3463de3badd95ed7f906a154d815d099",
    ),
    "plunging_airfoil_hg2007_st03_lm": Wave2(
        "c2d5cd975e534bde8a8eb4547b14c4df",
        "plunging_airfoil_hg2007_st03_lm-20261226-131010-903423",
        "4cb160f7e0a7821ac42787ab9f710f3f6f60b30af317dac6001cc2e73aca6d7a",
    ),
}


class StudyError(RuntimeError):
    """The study is incomplete, or a record does not describe the files it names."""


class Uncertainty(NamedTuple):
    """The numerical uncertainty of the present mesh, as a fraction of its thrust."""

    fraction: float
    order: float | None
    method: str


# --- the study points ---------------------------------------------------------
def study_case(name: str, grid: str) -> Any:
    """The case that one study point solves."""
    from aero.vv.unsteady import UNSTEADY_CASES

    if name not in PRESENT:
        raise StudyError(f"{name!r} is not part of the study: {', '.join(PRESENT)}")
    if grid == "half-dt" and name not in HALF_DT_CASES:
        raise StudyError(f"the time-step runs cover only {', '.join(HALF_DT_CASES)}, not {name}")
    case: Any = UNSTEADY_CASES[name]
    refined = {
        "coarse": lambda: case.refined(RATIO),
        "fine": lambda: case.refined(1.0 / RATIO),
        "half-dt": lambda: case.refined_dt(0.5),
    }
    if grid not in refined:
        raise StudyError(f"unknown grid {grid!r}: {', '.join(GRIDS)}")
    return refined[grid]().with_cycles(CYCLES)


def case_hash(case: Any) -> str:
    from aero.provenance.four_fold import config_hash

    return config_hash(case.case_spec().model_dump(mode="json"))


def force_file(run_dir: Path) -> Path:
    return run_dir / "forces1" / "0" / "force.dat"


def sha256(path: Path) -> str:
    with path.open("rb") as fh:
        return hashlib.file_digest(fh, "sha256").hexdigest()


def window_thrust(run_dir: Path, spec: Any) -> float:
    """Mean thrust coefficient over the counted cycles, from the logged forces."""
    from aero.adapters.openfoam._foam_common import RHO_INF, U_INF
    from aero.adapters.openfoam.force_io import read_force_history
    from aero.postprocess._base import Signal
    from aero.postprocess.phase_averaging import segment_cycles

    forces = read_force_history(force_file(run_dir))
    q_aref = 0.5 * RHO_INF * U_INF**2 * spec.chord * spec.span
    thrust = -(forces.pressure[:, 0] + forces.viscous[:, 0]) / q_aref
    cycles = segment_cycles(
        Signal.from_arrays(forces.t, thrust, name="thrust"), period=1.0 / spec.motion.frequency
    ).per_cycle_mean
    first, last = WINDOW
    if len(cycles) < last:
        raise StudyError(f"{run_dir} holds {len(cycles)} whole cycles, {last} are needed")
    return sum(cycles[first - 1 : last]) / (last - first + 1)


# --- the rule -----------------------------------------------------------------
def numerical_uncertainty(
    coarse: float, present: float, fine: float, *, cells: tuple[int, int, int]
) -> Uncertainty:
    """The approved rule. ``cells`` are the cell counts, coarse to fine.

    Steady convergence means that both steps go the same way and the second one is smaller. The
    second half is checked here because `grid_convergence_index` calls a series monotone even when
    its steps grow.
    """
    from aero.vv import BenchmarkError
    from aero.vv.mesh_sweep import GridPoint, grid_convergence_index

    if present == 0.0:
        raise StudyError("the thrust on the present mesh is zero")
    step_1, step_2 = present - coarse, fine - present
    largest = max(coarse, present, fine) - min(coarse, present, fine)
    fallback = RANGE_FACTOR * largest / abs(present)
    if step_1 * step_2 <= 0.0 or abs(step_2) >= abs(step_1):
        return Uncertainty(fallback, None, "3 x largest difference (no steady convergence)")
    points = [
        GridPoint(refinement_ratio=r, n_cells=n, representative_h=n**-0.5, metric_value=v)
        for r, n, v in zip(
            (1.0, RATIO, RATIO**2), reversed(cells), (fine, present, coarse), strict=True
        )
    ]
    try:
        order, limit, _, _ = grid_convergence_index((points[0], points[1], points[2]))
    except BenchmarkError:
        return Uncertainty(fallback, None, "3 x largest difference (no observed order)")
    if not ORDER_RANGE[0] <= order <= ORDER_RANGE[1]:
        return Uncertainty(fallback, order, "3 x largest difference (order outside 1 to 2)")
    return Uncertainty(SAFETY * abs(present - limit) / abs(present), order, "GCI")


def load_record(path: Path) -> dict[str, Any]:
    """A study record whose forces and configuration are what it says."""
    record: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    case = study_case(record["case"], record["grid"])
    if record["config_hash"] != case_hash(case):
        raise StudyError(f"{path.name}: its config_hash is not that of this study point")
    if record["force_sha256"] != sha256(force_file(Path(record["run_dir"]))):
        raise StudyError(f"{path.name}: the forces in {record['run_dir']} have changed")
    record["thrust"] = window_thrust(Path(record["run_dir"]), case.case_spec())
    return record


def assess(records: Path, runs_root: Path) -> dict[str, Any]:
    from aero.vv.unsteady import UNSTEADY_CASES

    loaded = {(r["case"], r["grid"]): r for r in map(load_record, sorted(records.glob("*.*.json")))}
    want = [(c, g) for c in PRESENT for g in GRIDS if g != "half-dt" or c in HALF_DT_CASES]
    missing = [f"{c} {g}" for c, g in want if (c, g) not in loaded]
    if missing:
        raise StudyError("missing study runs: " + ", ".join(missing))
    commits = sorted({r["git_sha"] for r in loaded.values()})
    if len(commits) != 1:
        raise StudyError(f"the study runs come from different commits: {', '.join(commits)}")

    cases: dict[str, Any] = {}
    for name, wave2 in PRESENT.items():
        base_dir = runs_root / wave2.run_dir / "postProcessing"
        if sha256(force_file(base_dir)) != wave2.force_sha256:
            raise StudyError(f"the forces in {base_dir} are not those of run {wave2.mlflow_run_id}")
        spec: Any = UNSTEADY_CASES[name].case_spec()
        present = window_thrust(base_dir, spec)
        coarse, fine = loaded[name, "coarse"], loaded[name, "fine"]
        n_present = spec.n_normal * 2 * (spec.n_front + 2 * spec.n_surface + spec.n_wake)
        u = numerical_uncertainty(
            coarse["thrust"],
            present,
            fine["thrust"],
            cells=(coarse["n_cells"], n_present, fine["n_cells"]),
        )
        cases[name] = {
            "thrust": {"coarse": coarse["thrust"], "present": present, "fine": fine["thrust"]},
            "cells": {"coarse": coarse["n_cells"], "present": n_present, "fine": fine["n_cells"]},
            "observed_order": u.order,
            "uncertainty": u.fraction,
            "method": u.method,
            "within_limit": u.fraction <= MAX_UNCERTAINTY,
            "mlflow_runs": {
                "coarse": coarse["mlflow_run_id"],
                "present": wave2.mlflow_run_id,
                "fine": fine["mlflow_run_id"],
            },
        }
        if name in HALF_DT_CASES:
            half = loaded[name, "half-dt"]
            cases[name]["half_time_step"] = {
                "thrust": half["thrust"],
                "change": half["thrust"] / present - 1.0,
                "mlflow_run": half["mlflow_run_id"],
            }
    return {
        "format": "aero-foil-grid-study/v1",
        "git_sha": commits[0],
        "rule": {"max_uncertainty": MAX_UNCERTAINTY, "cycles": list(WINDOW), "safety": SAFETY},
        "cases": cases,
        "block_b_may_start": all(c["within_limit"] for c in cases.values()),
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
    from mlflow.tracking import MlflowClient

    record: Path = args.record
    if record.exists():
        raise StudyError(f"{record} exists: a finished study point is not run again")
    case = study_case(args.case, args.grid)
    tracking_uri, experiment, _ = _vv_settings(REPO)
    try:
        provenance = compute_provenance(
            repo_root=REPO,
            container_sif=SIF_NAME,
            resolved_config=case.case_spec().model_dump(mode="json"),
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
        started = time.monotonic()
        seen = runner.measure_scalar(case, case.sweep_metric, provenance=provenance, repo_root=REPO)
    except ProvenanceError as exc:
        print(f"provenance error: {exc}", file=sys.stderr)
        return 4
    except BenchmarkError as exc:
        print(f"study run failed: {exc}", file=sys.stderr)
        return 1
    hours = (time.monotonic() - started) / 3600
    assert seen.run_dir is not None and seen.mlflow_run_id is not None
    run_dir = Path(seen.run_dir)
    thrust = window_thrust(run_dir, case.case_spec())
    client = MlflowClient(tracking_uri=tracking_uri)
    client.log_metric(seen.mlflow_run_id, "thrust_coefficient_cycles_9_to_12", thrust)
    client.set_tag(seen.mlflow_run_id, "foil_study_grid", args.grid)
    record.parent.mkdir(parents=True, exist_ok=True)
    record.write_text(
        json.dumps(
            {
                "case": args.case,
                "grid": args.grid,
                "git_sha": provenance.git_sha,
                "config_hash": provenance.config_hash,
                "mlflow_run_id": seen.mlflow_run_id,
                "run_dir": str(run_dir),
                "force_sha256": sha256(force_file(run_dir)),
                "n_cells": seen.n_elements,
                "wall_hours": round(hours, 2),
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"  case        {args.case} ({args.grid}, {seen.n_elements} cells, {hours:.1f} h)")
    print(f"  thrust      {thrust:.5f} (mean of cycles {WINDOW[0]} to {WINDOW[1]})")
    print(f"  MLflow run  {seen.mlflow_run_id}")
    return 0


def _assess(args: argparse.Namespace) -> int:
    result = assess(args.records, args.runs_root or _nfs_root() / "runs")
    if args.out is not None:
        args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    for name, c in result["cases"].items():
        t = c["thrust"]
        order = "-" if c["observed_order"] is None else f"{c['observed_order']:.2f}"
        print(
            f"  {name:<32} coarse {t['coarse']:.4f}  present {t['present']:.4f}  "
            f"fine {t['fine']:.4f}  order {order}  uncertainty {c['uncertainty']:.1%} "
            f"({c['method']}){'' if c['within_limit'] else '  OVER'}"
        )
        if "half_time_step" in c:
            print(f"  {'':<32} half the time step: {c['half_time_step']['change']:+.2%}")
    go = bool(result["block_b_may_start"])
    print(
        f"  block B {'may start' if go else 'waits for the operator'} (limit 5 %, all four cases)"
    )
    return 0 if go else 3


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = ap.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="solve one study point")
    run.add_argument("--case", required=True, choices=tuple(PRESENT))
    run.add_argument("--grid", required=True, choices=GRIDS)
    run.add_argument("--record", required=True, type=Path)
    run.add_argument("--host", default="aero-dev")
    run.add_argument("--timeout-hours", type=float, default=36.0)
    run.set_defaults(func=_run)
    judge = sub.add_parser("assess", help="apply the approved rule to the finished study")
    judge.add_argument("--records", required=True, type=Path)
    judge.add_argument("--runs-root", type=Path, default=None)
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
