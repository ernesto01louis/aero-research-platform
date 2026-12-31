"""A solve that ends without a result leaves a record; a lost run does not (Stage 24).

Until Stage 24 `BenchmarkRunner.run` raised before it logged, so a case whose solve crashed, timed
out or never converged read `missing`: `plunging_airfoil_hg2007` had more than 60 finished solves
and no run. These tests pin the replacement with fakes (no cluster, no mlflow):

* a crash, a timeout, a failed mesh, a non-converged and a non-finite solve are each logged as
  `vv_status=fail` with a reason, and with no metric at all;
* a solve lost to infrastructure logs nothing, because it says nothing about the case;
* a defect in the analysis code logs nothing either: it must never read as a failed case;
* a failure is only recorded under a tuple whose launches went through the SIF guard.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from aero.orchestration._base import ExecResult
from aero.postprocess import LimitCycleError, LimitCycleNotSettledError, NotConvergedError
from aero.provenance.four_fold import ProvenanceError
from aero.vv._base import (
    BenchmarkError,
    BenchmarkRunner,
    MetricSpec,
    ReferenceData,
    SolveFailedError,
)

from tests.unit._launch_fixtures import REPO, case_dir, run_tuple

pytestmark = [pytest.mark.stage_24]

SIF = "/opt/aero/containers/openfoam-esi.sif"


def _exec(rc: int = 0, **kw: Any) -> ExecResult:
    return ExecResult(command="c", returncode=rc, duration_s=1.0, host="aero-build", **kw)


class _Executor:
    def __init__(self, mesh: ExecResult, solve: ExecResult) -> None:
        self._results = iter((mesh, solve))

    def run(self, command: str, **_: Any) -> ExecResult:
        return next(self._results)


class _Solver:
    """Meshes and solves through the executor, dropping everything but the return code."""

    def __init__(self, *, guarded: bool = True) -> None:
        self.guarded = guarded

    def prepare(self, case: Any, *, provenance: Any) -> Any:
        return case_dir(case, Path("/tmp/none"), provenance=provenance)

    def mesh(self, case_dir: Any, executor: Any) -> Any:
        if self.guarded:
            case_dir.pin(SIF)
        result = executor.run("blockMesh")
        return SimpleNamespace(ok=result.ok, n_elements=1, failure="blockMesh said no")

    def run(self, case_dir: Any, executor: Any) -> Any:
        result = executor.run("pimpleFoam", long_running=True)
        return SimpleNamespace(
            returncode=result.returncode, solver_log="FOAM FATAL ERROR", output_host_path=None
        )


class _Case:
    name = "blasius_flat_plate"
    sweep_metric = "cd"
    dvc_inputs: tuple[str, ...] = ()

    def __init__(self, outcome: Any) -> None:
        self._outcome = outcome

    def case_spec(self) -> Any:
        from aero.vv.forward_regime.blasius_flat_plate import BlasiusFlatPlate

        return BlasiusFlatPlate().case_spec()

    def metrics(self) -> tuple[MetricSpec, ...]:
        return (MetricSpec(name="cd", kind="scalar", tolerance=0.05),)

    def reference(self, repo_root: Path) -> ReferenceData:
        return ReferenceData(case_name=self.name, source="test", scalars={"cd": 0.01})

    def evaluate(self, solver: Any, result: Any) -> dict[str, Any]:
        if isinstance(self._outcome, Exception):
            raise self._outcome
        return dict(self._outcome)


class _Logged:
    def __init__(self) -> None:
        self.runs: list[dict[str, Any]] = []


@pytest.fixture
def logged(monkeypatch: pytest.MonkeyPatch) -> _Logged:
    seen = _Logged()

    @contextmanager
    def start(**kw: Any) -> Iterator[Any]:
        seen.runs.append({"tags": kw["extra_tags"], "provenance": kw["provenance"], "metrics": {}})
        yield SimpleNamespace(info=SimpleNamespace(run_id=f"run-{len(seen.runs)}"))

    monkeypatch.setattr("aero.provenance.mlflow.start_provenance_run", start)
    monkeypatch.setattr(
        "aero.provenance.mlflow.log_metrics", lambda m: seen.runs[-1]["metrics"].update(m)
    )
    monkeypatch.setattr(
        "aero.provenance.mlflow.log_text", lambda t, n: seen.runs[-1].update({n: t})
    )
    monkeypatch.setattr("aero.vv._base._check_tuple_describes", lambda *a: None)
    return seen


OK = {"cd": 0.0101}


def _run(
    outcome: Any = OK,
    *,
    mesh: ExecResult | None = None,
    solve: ExecResult | None = None,
    solver: _Solver | None = None,
    study: bool = False,
    **kw: Any,
) -> Any:
    runner = BenchmarkRunner(
        solver=solver or _Solver(),  # type: ignore[arg-type]
        executor=_Executor(mesh or _exec(), solve or _exec()),
        tracking_uri="unused",
        experiment="unused",
        db_dsn="unused",
        solver_version="fake",
    )
    case: Any = _Case(outcome)
    if study:
        return runner.measure_scalar(case, "cd", provenance=run_tuple(), repo_root=REPO, **kw)
    return runner.run(case, provenance=run_tuple(), repo_root=REPO, **kw)


@pytest.mark.parametrize(
    ("reason", "kwargs"),
    [
        ("mesh-failed", {"mesh": _exec(1)}),
        ("solver-crashed", {"solve": _exec(136)}),
        ("timed-out", {"solve": _exec(124, interrupted="timed-out")}),
        ("timed-out", {"mesh": _exec(124, interrupted="timed-out")}),
        ("not-converged", {"outcome": NotConvergedError("no periodic steady state")}),
        ("not-converged", {"outcome": LimitCycleNotSettledError("still drifting")}),
        ("non-finite", {"outcome": {"cd": float("nan")}}),
    ],
)
def test_a_solve_without_a_result_is_logged_as_fail_with_no_number(
    logged: _Logged, reason: str, kwargs: dict[str, Any]
) -> None:
    with pytest.raises(SolveFailedError) as caught:
        _run(**kwargs)
    (run,) = logged.runs
    assert (run["tags"]["vv_status"], run["tags"]["vv_failure"]) == ("fail", reason)
    assert run["tags"]["validation_tag"] == "blasius_flat_plate"
    assert run["provenance"] == run_tuple()
    assert run["metrics"] == {}, "a failed solve has no measured value"
    assert run["failure.txt"] == str(caught.value)
    assert (caught.value.reason, caught.value.mlflow_run_id) == (reason, "run-1")


@pytest.mark.parametrize(
    "lost",
    [
        {"mesh": _exec(255, transport_error="ssh exited 255")},
        {"solve": _exec(255, transport_error="ssh exited 255")},
        {"solve": _exec(4, interrupted="vanished")},
    ],
)
def test_a_solve_lost_to_infrastructure_is_not_a_verdict(
    logged: _Logged, lost: dict[str, Any]
) -> None:
    with pytest.raises(BenchmarkError, match="lost to infrastructure") as caught:
        _run(**lost)
    assert not isinstance(caught.value, SolveFailedError)
    assert logged.runs == []


@pytest.mark.parametrize(
    "defect", [KeyError("cl"), ValueError("differ in length"), LimitCycleError("no signal 'x'")]
)
def test_a_defect_in_the_analysis_is_never_recorded_as_a_failed_case(
    logged: _Logged, defect: Exception
) -> None:
    with pytest.raises(type(defect)):
        _run(defect)
    assert logged.runs == []


def test_a_failure_is_not_recorded_under_an_unguarded_launch(logged: _Logged) -> None:
    with pytest.raises(ProvenanceError, match="SIF guard"):
        _run(solve=_exec(1), solver=_Solver(guarded=False))
    assert logged.runs == []


def test_log_mlflow_false_logs_no_failure(logged: _Logged) -> None:
    with pytest.raises(SolveFailedError) as caught:
        _run(solve=_exec(1), log_mlflow=False)
    assert caught.value.mlflow_run_id is None and logged.runs == []


def test_a_failed_study_run_is_logged_where_the_gate_does_not_look(logged: _Logged) -> None:
    """`measure_scalar` logged nothing for a failed solve; the gate asks for exactly `<case>`."""
    with pytest.raises(SolveFailedError) as caught:
        _run(NotConvergedError("still drifting"), study=True)
    (run,) = logged.runs
    assert run["tags"]["validation_tag"] == "blasius_flat_plate-sweep"
    assert (run["tags"]["vv_status"], run["tags"]["vv_failure"]) == ("fail", "not-converged")
    assert run["metrics"] == {} and caught.value.mlflow_run_id == "run-1"
    with pytest.raises(SolveFailedError):
        _run(solve=_exec(1), study=True, log_mlflow=False)
    with pytest.raises(BenchmarkError, match="lost to infrastructure"):
        _run(solve=_exec(4, interrupted="vanished"), study=True)
    assert len(logged.runs) == 1


def test_a_measured_run_is_unchanged(logged: _Logged) -> None:
    assert _run().status == "pass"
    (run,) = logged.runs
    assert run["tags"]["vv_status"] == "pass" and "vv_failure" not in run["tags"]
    assert run["metrics"]["cd"] == pytest.approx(0.0101)


# --- the loaders and the executor say which of these it was ------------------------------------


def test_the_gate_errors_keep_their_old_types() -> None:
    """Callers catch these by their old bases; the new type is an addition."""
    from aero.adapters.precice.logs import CouplingConvergenceError, CouplingNotConvergedError

    assert issubclass(NotConvergedError, ValueError)
    assert issubclass(LimitCycleNotSettledError, LimitCycleError)
    assert issubclass(CouplingNotConvergedError, CouplingConvergenceError)
    assert issubclass(CouplingNotConvergedError, NotConvergedError)


@pytest.mark.parametrize(
    ("wait_rc", "remote_rc", "fault"),
    [(2, 0, "timed-out"), (4, 0, "vanished"), (1, None, "vanished"), (1, 136, ""), (0, 0, "")],
)
def test_the_executor_names_how_a_detached_job_ended(
    monkeypatch: pytest.MonkeyPatch, wait_rc: int, remote_rc: int | None, fault: str
) -> None:
    from aero.orchestration import local_ssh

    def fake(argv: list[str], **_: Any) -> Any:
        rc, out = 0, ""
        if "wait" in argv:
            rc = wait_rc
        elif argv[0] == "ssh":
            rc, out = (255, "") if remote_rc is None else (0, f"{remote_rc}\n")
        return SimpleNamespace(returncode=rc, stdout=out, stderr="")

    monkeypatch.setattr(local_ssh.subprocess, "run", fake)
    executor = local_ssh.LocalSSHExecutor(host="aero-dev", repo_root=REPO)
    result = executor.run("pimpleFoam", long_running=True, session="s")
    assert result.fault == fault
    assert result.ok is (wait_rc == 0)


def test_a_refused_submission_never_reads_as_a_solver_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from aero.orchestration import local_ssh

    monkeypatch.setattr(
        local_ssh.subprocess,
        "run",
        lambda *a, **k: SimpleNamespace(returncode=64, stdout="", stderr="session already running"),
    )
    executor = local_ssh.LocalSSHExecutor(host="aero-dev", repo_root=REPO)
    assert executor.run("x", long_running=True, session="s").fault == "unreachable"


# --- `aero vv run --timeout-hours` -------------------------------------------------------------


def _invoke(monkeypatch: pytest.MonkeyPatch, *args: str) -> tuple[Any, list[Any]]:
    import aero.cli as aero_cli
    from typer.testing import CliRunner

    executors: list[Any] = []

    class _Runner:
        def __init__(self, **kw: Any) -> None:
            executors.append(kw["executor"])

        def run(self, case: Any, **_: Any) -> Any:
            failure = SolveFailedError("it blew up", reason="solver-crashed", case_dir=None)
            failure.mlflow_run_id = "run-9"
            raise failure

    monkeypatch.setattr("aero.vv.BenchmarkRunner", _Runner)
    monkeypatch.setattr("aero.provenance.db.resolve_dsn", lambda: "unused")
    monkeypatch.setattr(aero_cli, "compute_provenance", lambda **_: run_tuple())
    # Hosted CI installs only the `dev` extra: without these the command stops at its (correct)
    # "missing dependency" check and never builds an executor.
    monkeypatch.setitem(aero_cli._REQUIRED_MODULES_BY_SOLVER, "openfoam", ())
    monkeypatch.setattr(aero_cli, "_VV_MODULES", ())
    monkeypatch.setattr(aero_cli, "_vv_settings", lambda _: ("unused", "unused", "x.sif"))
    return CliRunner().invoke(aero_cli.app, ["vv", "run", *args]), executors


def test_the_cli_sets_the_limit_and_reports_a_failed_solve(monkeypatch: pytest.MonkeyPatch) -> None:
    result, (executor,) = _invoke(
        monkeypatch, "--case", "plunging_airfoil_hg2007", "--timeout-hours", "16"
    )
    assert executor.long_timeout_s == 57600
    assert result.exit_code == 1
    assert "FAIL  (solver-crashed; no value measured)" in result.output
    assert "run-9" in result.output


def test_the_cli_keeps_the_default_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    _, (executor,) = _invoke(monkeypatch, "--case", "blasius_flat_plate")
    assert executor.long_timeout_s == 1800
