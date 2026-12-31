"""The `aero` command-line interface.

`aero run <case>` drives a reference CFD case end-to-end (prepare -> mesh ->
solve -> load) and logs the four-fold provenance tuple to the remote MLflow
server, mirrored into Postgres.

The case is composed by Hydra from `conf/` and validated, in exactly one
place, into the strict `CaseSpec` pydantic model — the Hydra->pydantic
boundary of `.claude/rules/fail-loud-pydantic.md`. Heavy dependencies are
checked up front so a missing extra fails fast with a friendly message.
"""

from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Annotated, Any, cast

import typer
from loguru import logger
from pydantic import ValidationError

from aero.adapters._base import Solver
from aero.adapters.jax_fluids import JaxFluidsSolver
from aero.adapters.nekrs import NekRSSolver
from aero.adapters.openfoam import OpenFOAMSolver
from aero.adapters.openfoam.schemas import CaseSpec
from aero.adapters.precice import PreciceCoupledSolver
from aero.adapters.pyfr import PyFRSolver
from aero.adapters.su2 import SU2Solver
from aero.orchestration import LocalSSHExecutor
from aero.orchestration._base import Executor
from aero.provenance import ProvenanceError, compute_provenance

if TYPE_CHECKING:
    from omegaconf import DictConfig

    from aero.adapters.precice.config import PreciceConfigExpectation

app = typer.Typer(name="aero", help="aero-research-platform CLI.", no_args_is_help=True)

# One platform version-string per solver, logged as the MLflow `solver_version`
# tag (Invariant 3) — the concrete SIF SHA256 also enters the four-fold tuple.
_SOLVER_VERSIONS: dict[str, str] = {
    "openfoam": "OpenFOAM-ESI v2412",
    "su2": "SU2 v8",
    "pyfr": "PyFR 1.15.0",
    "nekrs": "NekRS v23.0",
    "jax-fluids": "JAX-Fluids v0.2.1+ac7c090f",  # pinned commit, not the broken v0.2.1 tag (ADR-008)
    # The coupled stack, not a single solver: OpenFOAM v2412 fluid + Nutils solid,
    # coupled by preCICE 3.4.1 with openfoam-adapter 2c3062c (ADR-035). This is the
    # Stage-19 (Turek-Hron) participant pair; Stage 20 couples a CalculiX solid instead
    # and overrides both this and the stage below by CASE -- see _CASE_PROVENANCE.
    "precice": "preCICE 3.4.1 (OpenFOAM-ESI v2412 + Nutils 9.2)",
}

#: Per-CASE overrides for the two provenance-bearing strings that were derived from the
#: SOLVER name. Both ride into MLflow tags, and one solver adapter can drive materially
#: different physics: `precice` runs a Nutils solid for Turek-Hron FSI3 and a CalculiX solid
#: for Heathcote-Gursul, across two containers. Keyed by case name, so a Stage-20 bundle
#: cannot inherit Stage 19's stack description or its stage number (ADR-037).
_CASE_PROVENANCE: dict[str, tuple[str, str]] = {
    "hg2007_flexible_foil": (
        "20",
        "preCICE 3.4.1 (OpenFOAM-ESI v2412 + CalculiX 2.20 / calculix-adapter v2.20.1)",
    ),
    "hg2007_rigid_foil": (
        "20",
        "preCICE 3.4.1 (OpenFOAM-ESI v2412 + CalculiX 2.20 / calculix-adapter v2.20.1)",
    ),
}

# Per-solver SIF basenames — looked up in containers/SHA256SUMS during
# compute_provenance to populate the four-fold tuple's container_sif_sha256.
_SOLVER_SIF: dict[str, str] = {
    "openfoam": "openfoam-esi.sif",
    "su2": "su2-v8.sif",
    "pyfr": "pyfr.sif",
    "nekrs": "nekrs.sif",
    "jax-fluids": "jax-fluids.sif",
    "precice": "precice-fsi.sif",
}

# Per-solver runtime imports, checked up front so the CLI fails fast rather
# than mid-solve. `provenance` extras (mlflow/hydra/omegaconf/psycopg2/boto3)
# are common to every path; the openfoam path keeps xarray for downstream
# field post-processing; pyfr/nekrs host-side need only h5py + numpy + the
# provenance core (the solver binaries live inside the SIFs).
_PROVENANCE_MODULES = ("mlflow", "hydra", "omegaconf", "psycopg2", "boto3")
_REQUIRED_MODULES_BY_SOLVER: dict[str, tuple[str, ...]] = {
    "openfoam": ("xarray", *_PROVENANCE_MODULES),
    "su2": _PROVENANCE_MODULES,
    "pyfr": ("h5py", "mako", *_PROVENANCE_MODULES),
    "nekrs": _PROVENANCE_MODULES,
    # Stage 08 — host-side only needs h5py to load JAX-Fluids HDF5 outputs in
    # the adapter's load() step. jax / jaxlib / jaxfluids run inside the SIF
    # (or in-process on aero-dev for differentiable_run); not required for
    # the standard `aero run` CLI path.
    "jax-fluids": ("h5py", *_PROVENANCE_MODULES),
    # Stage 19 — host-side the coupled path is stdlib file parsing only; pyprecice
    # lives inside the SIF (see the `precice` extra comment in pyproject.toml).
    "precice": _PROVENANCE_MODULES,
}

# Per-solver `aero[<extras>]` hint shown when a required module is missing.
_SOLVER_EXTRAS_HINT: dict[str, str] = {
    "openfoam": "openfoam,provenance",
    "su2": "su2,provenance",
    "pyfr": "pyfr,provenance",
    "nekrs": "nekrs,provenance",
    "jax-fluids": "jax-fluids,provenance",
    "precice": "provenance",
}


def _build_solver(
    name: str,
    *,
    host_root: Path,
    remote_root: Path,
    repo_root: Path,
    case_name: str | None = None,
) -> Solver:
    """Construct the named solver adapter — openfoam/su2/pyfr/nekrs/jax-fluids."""
    if name == "openfoam":
        return OpenFOAMSolver(host_nfs_root=host_root, remote_nfs_root=remote_root)
    if name == "su2":
        return SU2Solver(host_nfs_root=host_root, remote_nfs_root=remote_root, repo_root=repo_root)
    if name == "pyfr":
        return PyFRSolver(host_nfs_root=host_root, remote_nfs_root=remote_root, repo_root=repo_root)
    if name == "nekrs":
        return NekRSSolver(
            host_nfs_root=host_root, remote_nfs_root=remote_root, repo_root=repo_root
        )
    if name == "jax-fluids":
        return JaxFluidsSolver(
            host_nfs_root=host_root, remote_nfs_root=remote_root, repo_root=repo_root
        )
    if name == "precice":
        return PreciceCoupledSolver(
            host_nfs_root=host_root,
            remote_nfs_root=remote_root,
            expectation=_precice_expectation(case_name),
        )
    raise typer.BadParameter(
        f"unknown solver {name!r} — choose one of 'openfoam', 'su2', 'pyfr', 'nekrs', "
        "'jax-fluids', 'precice'"
    )


def _coupled_spec_or_none(spec: object) -> Any:
    """`spec` as a `CoupledCaseSpec`, or None.

    Lazy-imported so the single-solver CLI paths do not pull the coupled adapter (which
    since ADR-037 carries the OpenFOAM and CalculiX writers) for a case that has no use
    for it.
    """
    from aero.adapters.precice.case import CoupledCaseSpec

    return spec if isinstance(spec, CoupledCaseSpec) else None


def _precice_expectation(case_name: str | None) -> PreciceConfigExpectation | None:
    """The configuration expectation for a coupled case, resolved by NAME.

    Was hard-wired to `TUREK_HRON_FSI3_EXPECTATION`, which is wrong for any second coupled
    case: an authored case's expectation is DERIVED from its own spec (every rendered token
    has to be observable in the parsed model), not a module constant. So this is a registry
    of resolvers rather than of values.

    The expectation never enters `config_hash`: it describes what the configuration must
    say, not what the case IS, and `PreciceCoupledSolver` takes it as a constructor argument
    rather than a spec field precisely so it cannot.
    """
    from aero.vv.fsi import TUREK_HRON_FSI3_EXPECTATION

    if case_name is None or case_name == "turek_hron_fsi3":
        return TUREK_HRON_FSI3_EXPECTATION
    if case_name.startswith("hg2007_"):
        # Derived per run from the spec the solver is about to materialize; the authored
        # materializer asserts it itself inside `write_precice_config`, so passing None here
        # is not a gap -- it avoids asserting the SAME expectation twice from two sources,
        # which is how two copies drift.
        return None
    return TUREK_HRON_FSI3_EXPECTATION


def _refuse_unguarded_path(command: str, why: str) -> None:
    """Refuse a path that would record a SIF digest no launch was checked against (ADR-053)."""
    typer.echo(
        f"{command}: refused. {why} Since Stage 23 a recorded run's container digest is checked "
        "against the SIF on the solve host at every launch (ADR-053), and this path cannot do "
        "that (docs/operator/deferred-work-ledger.md, Stage 23).",
        err=True,
    )
    raise typer.Exit(code=4)


def _build_executor(
    name: str,
    *,
    host: str,
    repo_root: Path,
    pod_type: str,
    container_image: str | None,
    projected_hours: float,
    timeout_hours: float | None = None,
) -> Executor:
    """Construct the named executor — `local-ssh` or `runpod`.

    `runpod` requires `RUNPOD_API_KEY` in the environment (Vault-rendered;
    see operator-followups §3 of Stage-07). The cost-cap ledger path
    defaults to `/etc/aero/runpod-ledger.json` (CONSTITUTION Invariant 8).
    """
    if name == "local-ssh":
        if timeout_hours is None:
            return LocalSSHExecutor(host=host, ssh_user="root", repo_root=repo_root)
        return LocalSSHExecutor(
            host=host,
            ssh_user="root",
            repo_root=repo_root,
            long_timeout_s=round(timeout_hours * 3600),
        )
    if name == "runpod":
        api_key = os.environ.get("RUNPOD_API_KEY")
        if not api_key:
            raise typer.BadParameter(
                "RUNPOD_API_KEY env var not set — provision it via Vault "
                "(operator-followups §3) before launching a paid GPU run."
            )
        if container_image is None:
            raise typer.BadParameter(
                "--container-image is required for --executor runpod "
                "(e.g. ghcr.io/ernesto01louis/aero-pyfr:v1.15.0)."
            )
        from aero.orchestration.cost_cap import CostCap
        from aero.orchestration.runpod import RunPodExecutor

        return RunPodExecutor(
            api_key=api_key,
            pod_type=pod_type,
            container_image=container_image,
            cost_cap=CostCap(),
            repo_root=repo_root,
            projected_hours=projected_hours,
        )
    raise typer.BadParameter(f"unknown executor {name!r} — choose 'local-ssh' or 'runpod'")


def _train_domino_cli(
    *,
    executor: str,
    host: str,
    config_path: str | None,
    pod_type: str,
    container_image: str | None,
    projected_hours: float,
    allow_dirty: bool,
) -> None:
    """Submit the Stage-09 DoMINO training run via the chosen executor.

    DoMINO is geometry-aware and GPU-resident, so it does NOT train in-process
    like the smoke baselines. The training runs inside ``physicsnemo.sif`` on the
    executor target — a RunPod H100 pod (the production path) or an aero LXC (a
    local-GPU dry-run) — driven by the on-pod entrypoint
    ``scripts/stage09_domino_train.py`` (dvc pull -> baseline + Predictor-Corrector
    -> cert -> eight MLflow tags -> surrogate_vv). The cost-cap gate (CONSTITUTION
    Invariant 8) fires inside ``RunPodExecutor.run`` before any spend.
    """
    import time as _time

    repo_root = _repo_root()
    cfg_rel = config_path or "conf/surrogate/domino.yaml"
    if not (repo_root / cfg_rel).is_file():
        typer.echo(f"DoMINO config not found: {cfg_rel}", err=True)
        raise typer.Exit(code=2)

    flags = " --allow-dirty" if allow_dirty else ""
    entry = f"python scripts/stage09_domino_train.py --config {cfg_rel}{flags}"

    if executor == "runpod":
        image = container_image or "ghcr.io/ernesto01louis/aero-physicsnemo:25.08"
        ex = _build_executor(
            "runpod",
            host=host,
            repo_root=repo_root,
            pod_type=pod_type,
            container_image=image,
            projected_hours=projected_hours,
        )
        # On RunPod the pod IS the physicsnemo container — the script runs in it.
        command = entry
        typer.echo(
            f"submitting DoMINO training to RunPod ({pod_type}, image {image}); "
            f"cost-cap gate fires before launch (projected {projected_hours}h — set "
            "--projected-hours to the operator-approved estimate)."
        )
    else:
        ex = _build_executor(
            "local-ssh",
            host=host,
            repo_root=repo_root,
            pod_type=pod_type,
            container_image=container_image,
            projected_hours=projected_hours,
        )
        # On an aero LXC the script runs inside the SIF. --shm-size=1g is set by
        # run.sh on the RunPod path; apptainer shares the host /dev/shm here.
        command = f"apptainer exec --nv /opt/aero/containers/physicsnemo.sif {entry}"
        typer.echo(f"running DoMINO training on {host} via physicsnemo.sif")

    result = ex.run(command, long_running=True, session=f"domino-train-{int(_time.time())}")
    if not result.ok:
        typer.echo(f"DoMINO training failed (rc={result.returncode}) on {result.host}", err=True)
        if result.stderr:
            typer.echo(result.stderr[-2000:], err=True)
        raise typer.Exit(code=1)
    typer.echo(f"DoMINO training done on {result.host} ({result.duration_s:.0f}s)")
    if result.stdout:
        typer.echo(result.stdout[-2000:])


@app.callback()
def _cli() -> None:
    """aero-research-platform command-line interface.

    A no-op callback so typer always treats `run` as a named subcommand
    (`aero run ...`) rather than collapsing it into the root command.
    """


def _repo_root() -> Path:
    """Repo root of the source checkout; fails loudly under a wheel install (ADR-049 H-16)."""
    from aero._repo import source_checkout_root

    return source_checkout_root()


def _detect_nfs_roots() -> tuple[Path, Path]:
    """(host root, in-LXC root) for the shared aero NFS dataset.

    On the Proxmox host the dataset is mounted at /mnt/aero-nfs and the LXC
    sees it at /mnt/aero; when the CLI runs on aero-build itself (the CI
    runner) both are /mnt/aero.
    """
    if os.path.ismount("/mnt/aero-nfs"):
        return Path("/mnt/aero-nfs"), Path("/mnt/aero")
    return Path("/mnt/aero"), Path("/mnt/aero")


def _compose_config(repo_root: Path, case: str) -> DictConfig:
    """Compose the layered Hydra config for `case` from `conf/`.

    Uses the Compose API (`initialize_config_dir` + `compose`), not
    `@hydra.main` — the latter hijacks `sys.argv` and the working directory,
    which collides with typer's own argument parsing. See ADR-004.
    """
    from hydra import compose, initialize_config_dir
    from hydra.core.global_hydra import GlobalHydra

    conf_dir = repo_root / "conf"
    GlobalHydra.instance().clear()
    with initialize_config_dir(version_base=None, config_dir=str(conf_dir)):
        return compose(config_name="config", overrides=[f"case={case}"])


def _format_validation_error(exc: ValidationError) -> str:
    """Render a pydantic ValidationError as friendly CLI output."""
    lines = ["invalid case config:"]
    for err in exc.errors():
        loc = ".".join(str(part) for part in err["loc"]) or "(root)"
        lines.append(f"  {loc}: {err['msg']}")
    return "\n".join(lines)


def _case_spec_from_cfg(cfg: DictConfig) -> CaseSpec:
    """The Hydra->pydantic boundary: resolve `cfg.case`, strict-validate it."""
    from omegaconf import OmegaConf

    plain = OmegaConf.to_container(cfg.case, resolve=True)
    try:
        return CaseSpec.model_validate(plain)
    except ValidationError as exc:
        typer.echo(_format_validation_error(exc), err=True)
        raise typer.Exit(code=2) from exc


@app.command()
def run(
    case: str = typer.Argument(..., help="Reference case name (e.g. 'naca0012')."),
    executor: str = typer.Option(
        "local-ssh", "--executor", help="Executor backend — 'local-ssh' or 'runpod' (Stage 07)."
    ),
    solver_name: str = typer.Option(
        "openfoam",
        "--solver",
        help="Solver adapter — 'openfoam', 'su2', 'pyfr', 'nekrs' (Stage 07), or "
        "'jax-fluids' (Stage 08).",
    ),
    host: str = typer.Option(
        "aero-build", "--host", help="LXC the solve runs on (local-ssh only)."
    ),
    pod_type: str = typer.Option(
        "NVIDIA H100 PCIe",
        "--pod-type",
        help="RunPod pod-type (runpod executor only) — see POD_TYPE_HOURLY_USD.",
    ),
    container_image: str | None = typer.Option(
        None,
        "--container-image",
        help="OCI image (GHCR tag) for the RunPod pod (runpod executor only).",
    ),
    projected_hours: float = typer.Option(
        0.5,
        "--projected-hours",
        help="Projected pod uptime in hours; used for the cost-cap check.",
    ),
    allow_dirty: bool = typer.Option(
        False,
        "--allow-dirty",
        help="Log an exploration run from a dirty tree (SHA tagged '-dirty').",
    ),
) -> None:
    """Run a reference CFD case end-to-end and report its drag coefficient."""
    logger.remove()
    logger.add(sys.stderr, level="INFO", format="<level>{level: <7}</level> {message}")

    if executor not in {"local-ssh", "runpod"}:
        typer.echo(
            f"unknown executor '{executor}' — choose 'local-ssh' or 'runpod' (Stage 07)",
            err=True,
        )
        raise typer.Exit(code=2)
    if executor == "runpod":
        _refuse_unguarded_path(
            "aero run --executor runpod",
            "No SIF exists on the pod (it runs the OCI image), so there is no file to hash.",
        )
    if solver_name not in _REQUIRED_MODULES_BY_SOLVER:
        known = ", ".join(_REQUIRED_MODULES_BY_SOLVER)
        typer.echo(f"unknown solver '{solver_name}' — choose one of: {known}", err=True)
        raise typer.Exit(code=2)
    extras_hint = _SOLVER_EXTRAS_HINT[solver_name]
    for module in _REQUIRED_MODULES_BY_SOLVER[solver_name]:
        if importlib.util.find_spec(module) is None:
            typer.echo(
                f"missing dependency '{module}' — install the extras:\n"
                f"  pip install -e '.[{extras_hint}]'",
                err=True,
            )
            raise typer.Exit(code=3)

    repo_root = _repo_root()
    if not (repo_root / "conf" / "case" / f"{case}.yaml").is_file():
        typer.echo(f"unknown case '{case}' — no conf/case/{case}.yaml", err=True)
        raise typer.Exit(code=2)

    # --- compose + validate the case (Hydra -> pydantic boundary) -------------
    cfg = _compose_config(repo_root, case)
    spec = _case_spec_from_cfg(cfg)

    # --- four-fold provenance, computed BEFORE the solve so a dirty tree or a
    #     missing component fails fast (and before any MLflow run exists) ------
    from omegaconf import OmegaConf

    from aero.provenance.db import resolve_dsn
    from aero.provenance.mlflow import log_artifact, log_metrics, start_provenance_run

    resolved = cast(dict[str, Any], OmegaConf.to_container(cfg, resolve=True))
    try:
        db_dsn = resolve_dsn()
        provenance = compute_provenance(
            repo_root=repo_root,
            container_sif=str(cfg.provenance.container_sif),
            resolved_config=resolved,
            # A conf/case run declares no DVC input (ADR-052): every case under conf/case/ is
            # generated from its parameters, and a staging read of a DVC output is refused.
            dvc_inputs=(),
            allow_dirty=allow_dirty,
        )
    except ProvenanceError as exc:
        typer.echo(f"provenance error: {exc}", err=True)
        raise typer.Exit(code=4) from exc
    logger.info(f"provenance git_sha={provenance.git_sha}")

    # --- solve ---------------------------------------------------------------
    host_root, remote_root = _detect_nfs_roots()
    solver = _build_solver(
        solver_name,
        host_root=host_root,
        remote_root=remote_root,
        repo_root=repo_root,
        case_name=case,
    )
    ssh = _build_executor(
        executor,
        host=host,
        repo_root=repo_root,
        pod_type=pod_type,
        container_image=container_image,
        projected_hours=projected_hours,
    )

    # The case carries the tuple, and every launch is pinned from it (ADR-053): a solver whose
    # SIF the tuple does not name (`--solver su2` with the OpenFOAM SIF configured) is refused at
    # its first launch, and a SIF that does not hash to the recorded digest never starts.
    from aero.adapters._base import assert_launches_guarded

    try:
        case_dir = solver.prepare(spec, provenance=provenance)
        typer.echo(f"prepared case {case_dir.run_id} at {case_dir.host_path}")

        mesh = solver.mesh(case_dir, ssh)
        if not mesh.ok:
            typer.echo(f"{solver_name} meshing failed — case did not mesh", err=True)
            raise typer.Exit(code=1)
        typer.echo(f"meshed ({mesh.n_elements} elements); running {solver_name} on {host} ...")

        result = solver.run(case_dir, ssh)
        if result.returncode != 0:
            typer.echo(f"{solver_name} solver failed (rc={result.returncode})", err=True)
            raise typer.Exit(code=1)
        assert_launches_guarded(case_dir, provenance)
    except ProvenanceError as exc:
        typer.echo(f"provenance error: {exc}", err=True)
        raise typer.Exit(code=4) from exc

    solve = solver.load(result)
    iterations = solve.iterations_to_convergence
    final_residual = solve.final_residual

    # --- log: four-fold tuple as MLflow tags + the Postgres mirror -----------
    metrics: dict[str, float] = {
        "iterations_to_convergence": float(iterations),
        "final_residual": final_residual,
    }
    if solve.cd is not None:
        metrics["cd"] = solve.cd
    if solve.cl is not None:
        metrics["cl"] = solve.cl
    metrics.update(solve.scalars)
    with start_provenance_run(
        tracking_uri=str(cfg.mlflow.tracking_uri),
        experiment=str(cfg.mlflow.experiment),
        provenance=provenance,
        case_name=spec.name,
        db_dsn=db_dsn,
        extra_tags={"solver_version": _SOLVER_VERSIONS[solver_name]},
    ) as mlflow_run:
        log_metrics(metrics)
        log_artifact(result.output_host_path)
        run_id = str(mlflow_run.info.run_id)

    typer.echo("")
    re_str = (
        f"  case        {spec.name}  (Re={spec.reynolds:.2g}, AoA={spec.aoa_deg} deg)"
        if hasattr(spec, "reynolds") and hasattr(spec, "aoa_deg")
        else f"  case        {spec.name}"
    )
    typer.echo(re_str)
    if solve.cd is not None:
        typer.echo(f"  Cd          {solve.cd:.6f}")
    if solve.cl is not None:
        typer.echo(f"  Cl          {solve.cl:.6f}")
    for k, v in solve.scalars.items():
        typer.echo(f"  {k:<11} {v:.6g}")
    typer.echo(f"  iterations  {iterations}")
    typer.echo(f"  config_hash {provenance.config_hash}")
    typer.echo(f"  MLflow run  {run_id}")


# =============================================================================
# `aero vv` — the V&V harness against NASA TMR reference cases (Stage 05)
# =============================================================================
vv_app = typer.Typer(
    name="vv",
    help="V&V harness — run NASA TMR verification cases and report their status.",
    no_args_is_help=True,
)
app.add_typer(vv_app, name="vv")

# Extra modules the `vv run` / `vv report` paths need on top of `_REQUIRED_MODULES`.
_VV_MODULES = ("scipy",)


def _vv_settings(repo_root: Path) -> tuple[str, str, str]:
    """`(tracking_uri, experiment, container_sif)` for V&V runs, from `conf/`.

    The V&V cases are Python-defined (`aero.vv.tmr.TMR_CASES`), so only the
    non-case Hydra layers are needed; composing the default config yields them.
    """
    cfg = _compose_config(repo_root, "naca0012")
    return (
        str(cfg.mlflow.tracking_uri),
        str(cfg.mlflow.experiment),
        str(cfg.provenance.container_sif),
    )


@vv_app.command("list")
def vv_list() -> None:
    """List the registered V&V benchmark cases (TMR + forward-regime + transonic + scale-resolving)."""
    from aero.vv.ercoftac import ERCOFTAC_CASES
    from aero.vv.external_geometry import EXTERNAL_GEOMETRY_CASES
    from aero.vv.flapping import FLAPPING_CASES
    from aero.vv.forward_regime import FORWARD_REGIME_CASES
    from aero.vv.fsi import FSI_CASES
    from aero.vv.scale_resolving import SCALE_RESOLVING_CASES
    from aero.vv.tmr import TMR_CASES
    from aero.vv.transonic import TRANSONIC_CASES
    from aero.vv.unsteady import UNSTEADY_CASES

    for header, cases in (
        ("V&V benchmark cases (NASA TMR):", TMR_CASES),
        ("V&V benchmark cases (forward-regime — Stage 10):", FORWARD_REGIME_CASES),
        ("V&V benchmark cases (transition / ERCOFTAC — Stage 13):", ERCOFTAC_CASES),
        ("V&V benchmark cases (unsteady / moving-body — Stage 11):", UNSTEADY_CASES),
        ("V&V benchmark cases (flapping wing — Stage 14):", FLAPPING_CASES),
        ("V&V benchmark cases (transonic — Stage 06):", TRANSONIC_CASES),
        ("V&V benchmark cases (scale-resolving — Stage 07):", SCALE_RESOLVING_CASES),
        ("V&V benchmark cases (external geometry — Stage 18):", EXTERNAL_GEOMETRY_CASES),
        ("V&V benchmark cases (FSI — Stage 19):", FSI_CASES),
    ):
        typer.echo(header + "\n")
        for name, case in cases.items():
            typer.echo(f"  {name}")
            typer.echo(f"      {case.description}")
            metrics = ", ".join(f"{m.name} ({m.tolerance:.0%})" for m in case.metrics())
            typer.echo(f"      metrics: {metrics}\n")


@vv_app.command("run")
def vv_run(
    case: str = typer.Option(..., "--case", help="V&V case name (see `aero vv list`)."),
    executor: str = typer.Option(
        "local-ssh",
        "--executor",
        help="Executor backend — 'local-ssh' or 'runpod' (Stage 07).",
    ),
    solver_name: str = typer.Option(
        "openfoam",
        "--solver",
        help="Solver adapter — 'openfoam', 'su2', 'pyfr', or 'nekrs' (Stage 07).",
    ),
    host: str = typer.Option(
        "aero-build", "--host", help="LXC the solve runs on (local-ssh only)."
    ),
    pod_type: str = typer.Option(
        "NVIDIA H100 PCIe",
        "--pod-type",
        help="RunPod pod-type (runpod executor only).",
    ),
    container_image: str | None = typer.Option(
        None,
        "--container-image",
        help="OCI image for the RunPod pod (runpod executor only).",
    ),
    projected_hours: float = typer.Option(
        0.5, "--projected-hours", help="Projected pod uptime in hours; gates the cost cap."
    ),
    allow_dirty: bool = typer.Option(
        False, "--allow-dirty", help="Allow a dirty tree (SHA tagged '-dirty')."
    ),
    mesh_sweep: bool = typer.Option(
        False, "--mesh-sweep", help="Run a 3-grid GCI study instead of a single solve."
    ),
    timeout_hours: float | None = typer.Option(
        None,
        "--timeout-hours",
        min=0.01,
        help=(
            "Wall-clock limit of each detached mesh or solve step (local-ssh only; default 0.5). "
            "A coupled case brings its own limit in its spec and refuses this option."
        ),
    ),
) -> None:
    """Run one V&V case (TMR / transonic / scale-resolving) and report its status."""
    logger.remove()
    logger.add(sys.stderr, level="INFO", format="<level>{level: <7}</level> {message}")

    if executor not in {"local-ssh", "runpod"}:
        typer.echo(f"unknown executor '{executor}' — choose 'local-ssh' or 'runpod'", err=True)
        raise typer.Exit(code=2)
    if executor == "runpod":
        _refuse_unguarded_path(
            "aero vv run --executor runpod",
            "No SIF exists on the pod (it runs the OCI image), so there is no file to hash.",
        )
    if solver_name not in _REQUIRED_MODULES_BY_SOLVER:
        known = ", ".join(_REQUIRED_MODULES_BY_SOLVER)
        typer.echo(f"unknown solver '{solver_name}' — choose one of: {known}", err=True)
        raise typer.Exit(code=2)
    extras_hint = f"{_SOLVER_EXTRAS_HINT[solver_name]},vv"
    for module in (*_REQUIRED_MODULES_BY_SOLVER[solver_name], *_VV_MODULES):
        if importlib.util.find_spec(module) is None:
            typer.echo(
                f"missing dependency '{module}' — install the extras:\n"
                f"  pip install -e '.[{extras_hint}]'",
                err=True,
            )
            raise typer.Exit(code=3)

    from aero.vv import BenchmarkError, BenchmarkRunner, MeshSweep, SolveFailedError
    from aero.vv.stacks import registered_cases

    all_cases = registered_cases()
    if case not in all_cases:
        known = ", ".join(all_cases)
        typer.echo(f"unknown V&V case '{case}' — known cases: {known}", err=True)
        raise typer.Exit(code=2)

    repo_root = _repo_root()
    benchmark = all_cases[case]
    spec = benchmark.case_spec()

    from aero.provenance.db import resolve_dsn

    tracking_uri, experiment, default_sif = _vv_settings(repo_root)
    # The Hydra config's `container_sif` points at the OpenFOAM SIF; per-solver
    # selection overrides that with the SIF the solver actually runs in. The
    # config_hash is the case spec (mesh-agnostic), so cross-solver runs share
    # a config_hash, distinguished only by `solver_version` and the SIF SHA.
    # A COUPLED case knows which containers it runs; a single-solver case does not, and the
    # per-solver table is the right answer there. `_SOLVER_SIF` is `dict[str, str]` feeding a
    # single-SIF `compute_provenance`, so widening it cannot express a two-container run --
    # the spec's own `container_of_record` / `extra_container_sifs` are what ADR-038 added
    # for exactly this, and they resolve to real digests in the tuple's roster.
    from aero.adapters.precice.case import CoupledCaseError, assert_provenance_describes

    coupled = _coupled_spec_or_none(spec)
    if coupled is not None and timeout_hours is not None:
        typer.echo(
            f"--timeout-hours does not apply to the coupled case '{case}': its spec sets the limit "
            f"({coupled.wall_clock_ceiling_s / 3600:g} h), which is part of its config_hash",
            err=True,
        )
        raise typer.Exit(code=2)
    if coupled is not None:
        container_sif = coupled.container_of_record
        extra_container_sifs: tuple[str, ...] = coupled.extra_container_sifs
    else:
        container_sif = _SOLVER_SIF.get(solver_name, Path(default_sif).name)
        extra_container_sifs = ()
    try:
        db_dsn = resolve_dsn()
        provenance = compute_provenance(
            repo_root=repo_root,
            container_sif=container_sif,
            # The case spec IS the V&V run's config — hash it for config_hash.
            resolved_config=spec.model_dump(mode="json"),
            dvc_inputs=benchmark.dvc_inputs,
            allow_dirty=allow_dirty,
            extra_container_sifs=extra_container_sifs,
        )
        if coupled is not None:
            # ADR-038's real obligation, enforced at the point the digests exist and BEFORE
            # anything runs: a run's provenance must name every SIF it runs, or the four-fold
            # tuple does not describe what happened. This replaced Stage 19's blanket refusal
            # of gated multi-container runs, and until now it had no call site.
            assert_provenance_describes(coupled, provenance)
    except ProvenanceError as exc:
        typer.echo(f"provenance error: {exc}", err=True)
        raise typer.Exit(code=4) from exc
    except CoupledCaseError as exc:
        typer.echo(f"provenance does not describe the case: {exc}", err=True)
        raise typer.Exit(code=4) from exc

    host_root, remote_root = _detect_nfs_roots()
    solver = _build_solver(
        solver_name,
        host_root=host_root,
        remote_root=remote_root,
        repo_root=repo_root,
        case_name=case,
    )
    ssh = _build_executor(
        executor,
        host=host,
        repo_root=repo_root,
        pod_type=pod_type,
        container_image=container_image,
        projected_hours=projected_hours,
        timeout_hours=timeout_hours,
    )
    # Stage and solver_version are provenance-bearing: both ride into MLflow tags. They
    # default to the adapter that introduced the solver, but one adapter can drive materially
    # different physics -- `precice` runs a Nutils solid for Turek-Hron and a CalculiX solid
    # for Heathcote-Gursul -- so a per-CASE override wins where one is registered. Without it
    # a Stage-20 bundle claims a Nutils solid and Stage-19 provenance (ADR-037).
    if solver_name == "precice":
        stage_str = "19"
    elif solver_name == "jax-fluids":
        stage_str = "08"
    elif solver_name in {"pyfr", "nekrs"}:
        stage_str = "07"
    else:
        stage_str = "06"
    solver_version = _SOLVER_VERSIONS[solver_name]
    stage_str, solver_version = _CASE_PROVENANCE.get(case, (stage_str, solver_version))
    runner = BenchmarkRunner(
        solver=solver,
        executor=ssh,
        tracking_uri=tracking_uri,
        experiment=experiment,
        db_dsn=db_dsn,
        solver_version=solver_version,
        stage=stage_str,
    )

    def _provenance_of(grid_case: Any) -> Any:
        # One tuple per solved grid (Stage 23): the runner refuses a tuple whose config_hash is
        # not the spec it solves, and a refined grid's spec is not the base case's.
        return compute_provenance(
            repo_root=repo_root,
            container_sif=container_sif,
            resolved_config=grid_case.case_spec().model_dump(mode="json"),
            dvc_inputs=grid_case.dvc_inputs,
            allow_dirty=allow_dirty,
            extra_container_sifs=extra_container_sifs,
        )

    try:
        if mesh_sweep:
            report = MeshSweep(benchmark, metric=benchmark.sweep_metric).run(
                runner, provenance_of=_provenance_of, repo_root=repo_root
            )
            typer.echo("")
            typer.echo(f"  GCI mesh sweep — {report.case_name}  (metric: {report.metric})")
            for g in report.grids:
                typer.echo(
                    f"    ratio {g.refinement_ratio:>4}  "
                    f"{g.n_cells:>8} cells  {report.metric} = {g.metric_value:.6g}"
                )
            typer.echo(f"  observed order p     {report.observed_order_p:.3f}")
            typer.echo(f"  extrapolated value   {report.extrapolated_value:.6g}")
            typer.echo(f"  GCI (fine grid)      {report.gci_fine_pct:.3f} %")
            typer.echo(f"  monotonic            {report.monotonic}")
            if not report.monotonic:
                typer.echo("  WARNING: non-monotone convergence — GCI is not strictly valid")
            return

        result = runner.run(benchmark, provenance=provenance, repo_root=repo_root)
    except ProvenanceError as exc:
        typer.echo(f"provenance error: {exc}", err=True)
        raise typer.Exit(code=4) from exc
    except SolveFailedError as exc:
        typer.echo(f"benchmark error: {exc}", err=True)
        typer.echo("")
        typer.echo(f"  case        {case}")
        typer.echo(f"  status      FAIL  ({exc.reason}; no value measured)")
        if exc.mlflow_run_id is not None:
            typer.echo(f"  MLflow run  {exc.mlflow_run_id}")
        raise typer.Exit(code=1) from exc
    except BenchmarkError as exc:
        typer.echo(f"benchmark error: {exc}", err=True)
        raise typer.Exit(code=1) from exc

    typer.echo("")
    typer.echo(f"  case        {result.case_name}")
    typer.echo(f"  status      {result.status.upper()}")
    for m in result.metrics:
        mark = "ok " if m.passed else "OVER"
        typer.echo(f"  {m.name:<10}  {mark}  error {m.error:.4%}  (tolerance {m.tolerance:.1%})")
    typer.echo(f"  MLflow run  {result.mlflow_run_id}")
    if result.status != "pass":
        raise typer.Exit(code=1)


def _vv_report_client() -> tuple[Any, str]:
    """`(MlflowClient, experiment name)` for the V&V report; exits 3 when mlflow is missing.

    The one seam the report's unit tests replace with a fake client (no cluster in CI).
    """
    if importlib.util.find_spec("mlflow") is None:
        typer.echo("missing dependency 'mlflow' — install '.[provenance]'", err=True)
        raise typer.Exit(code=3)
    tracking_uri, experiment, _ = _vv_settings(_repo_root())
    from mlflow.tracking import MlflowClient

    return MlflowClient(tracking_uri=tracking_uri), experiment


@vv_app.command("report")
def vv_report(
    latest: bool = typer.Option(
        False,
        "--latest",
        help="The production gate: the newest run of every registered case on its own stack.",
    ),
    json_out: bool = typer.Option(False, "--json", help="Emit machine-readable JSON (an array)."),
    html_path: str = typer.Option(
        "", "--html", help="Also write the HTML dashboard here (needs --latest)."
    ),
    limit: int = typer.Option(
        1000, "--limit", min=1, help="History listing only: list at most this many gated runs."
    ),
    require_v1: bool = typer.Option(
        True,
        "--require-v1/--no-require-v1",
        help=(
            "With --latest, count only runs under both Stage-23 provenance schemes (the gate, "
            "operator decision D1). --no-require-v1 also counts older runs, for a look back."
        ),
    ),
) -> None:
    """Report V&V status from MLflow — `--latest` is the production-gate check (ADR-005).

    `--latest` queries MLflow once per registered case and stack (no window), so a run of any age
    is found (Stage 22). A run counts only if its commit is on `main` and it carries both Stage-23
    provenance schemes (Stage 24). Without `--latest` it lists the run history, paging the whole
    experiment and stating its bound. The verdict is per solver stack (ADR-051 D2): a
    production-tagged run is gated by its own stack's verdict; frozen and deferred cases never
    count as a pass.
    """
    import json as _json

    from aero.vv import DashboardEntry, render_dashboard
    from aero.vv.report import (
        CountingRule,
        ReportError,
        RunSearcher,
        collect_history,
        collect_latest,
        main_history,
        render_history,
        render_latest,
    )
    from aero.vv.stacks import registered_cases

    if html_path and not latest:
        typer.echo("--html renders the production gate and needs --latest", err=True)
        raise typer.Exit(code=2)

    raw_client, experiment = _vv_report_client()
    client = cast("RunSearcher", raw_client)
    exp = client.get_experiment_by_name(experiment)
    if exp is None:
        typer.echo(f"no MLflow experiment '{experiment}'", err=True)
        raise typer.Exit(code=1)
    experiment_id = str(exp.experiment_id)

    # The expected case set comes from the REGISTRY, not from whatever MLflow happens to return
    # (Stage 19): a registered case with no run is `missing`, which is red, so the suite cannot
    # reach "all green" by attrition. Since Stage 22 each case is ASKED FOR by name, so no window
    # of recent runs can hide a case either.
    names = list(registered_cases())

    if not latest:
        listing = collect_history(client, experiment_id, limit)
        if json_out:
            typer.echo(_json.dumps([r.model_dump() for r in listing.rows], indent=2))
            return
        typer.echo(render_history(listing))
        return

    try:
        main_commits, main_ref = main_history(_repo_root())
    except ReportError as exc:
        typer.echo(f"cannot tell which runs count: {exc}", err=True)
        raise typer.Exit(code=1) from exc
    rule = CountingRule(main_commits=main_commits, main_ref=main_ref, require_v1=require_v1)
    rows = collect_latest(client, experiment_id, names, rule)
    if html_path:
        render_dashboard(
            [
                DashboardEntry(
                    case_name=r.case,
                    status=r.status,
                    stack=r.stack,
                    disposition=r.disposition,
                    git_sha=r.git_sha,
                    mlflow_run_id=r.run_id,
                    metric_errors=r.metric_errors,
                )
                for r in rows
            ],
            Path(html_path),
        )
        typer.echo(f"dashboard written to {html_path}")
    if json_out:
        typer.echo(_json.dumps([r.model_dump() for r in rows], indent=2))
        return
    # The verdict is stated per solver stack rather than left to be eyeballed off the rows. A
    # registered case with no run has NOT been evaluated, so it can never count towards green.
    typer.echo(render_latest(rows, rule))


@vv_app.command("surrogate")
def vv_surrogate(
    name: str = typer.Argument(
        "domino", help="Surrogate to cross-check (Stage 09 ships 'domino')."
    ),
    baseline: bool = typer.Option(
        False, "--baseline", help="Cross-check the baseline (no-PC) checkpoint."
    ),
    report_path: str = typer.Option(
        "", "--report", help="Render a saved surrogate_vv JSON report (host-runnable)."
    ),
) -> None:
    """Surrogate-vs-CFD cross-check report (Stage 09, aero/vv/surrogate).

    The LIVE comparison (predict held-out DrivAerML, compare to CFD) needs the
    trained checkpoint + the PhysicsNeMo engine, so it runs inside physicsnemo.sif
    on the RunPod pod / aero-vv — the on-pod entrypoint
    (scripts/stage09_domino_train.py) writes the ``surrogate_vv`` report there.
    Host-side, ``--report <surrogate_vv.json>`` renders that saved report — the
    falsifiable evidence behind DoMINO's cert (CONSTITUTION Invariant 9; ADR-010
    de-conflates this from the solver-V&V dashboard).
    """
    import json as _json

    if name != "domino":
        typer.echo(f"unknown surrogate {name!r} — Stage 09 ships 'domino'", err=True)
        raise typer.Exit(code=2)

    if report_path:
        p = Path(report_path)
        if not p.is_file():
            typer.echo(f"report not found: {report_path}", err=True)
            raise typer.Exit(code=2)
        data = _json.loads(p.read_text(encoding="utf-8"))
        passed = bool(data.get("passed"))
        typer.echo(
            f"\n  surrogate V&V — {data.get('surrogate_name')} "
            f"({data.get('model_architecture')})  ·  cert {data.get('cert_status')}"
        )
        typer.echo(
            f"  Cd within {float(data.get('cd_tolerance', 0.05)):.0%}: "
            f"{data.get('cd_within_tolerance')}  ·  envelope: {data.get('envelope_respected')}"
        )
        rel = data.get("rel_rmse", {})
        if isinstance(rel, dict):
            for k in data.get("target_names", []):
                typer.echo(f"    {k!s:<6} rel-RMSE {float(rel.get(k, 0.0)):.4%}")
        typer.echo(f"  verdict: {'PASS' if passed else 'FAIL'}  ({data.get('n_cases')} cases)")
        if not passed:
            raise typer.Exit(code=1)
        return

    typer.echo(
        f"live cross-check of '{name}' (baseline={baseline}) runs inside physicsnemo.sif "
        "on the training target (needs the trained checkpoint + aero[physicsnemo-cu12]); "
        "the on-pod entrypoint writes the surrogate_vv report. Re-run with "
        "`--report <surrogate_vv.json>` to render it host-side.",
        err=True,
    )
    raise typer.Exit(code=3)


# =============================================================================
# `aero cost` — cost-cap ledger inspection (Stage 07)
# =============================================================================
cost_app = typer.Typer(
    name="cost",
    help="RunPod cost-cap ledger inspection — see CONSTITUTION Invariant 8.",
    no_args_is_help=True,
)
app.add_typer(cost_app, name="cost")


@cost_app.command("show")
def cost_show(
    n: int = typer.Option(10, "--last", help="Show the last N ledger entries (default 10)."),
) -> None:
    """Show the current cost-cap ledger — MTD spend, cap, recent entries.

    Reads `/etc/aero/runpod-ledger.json` (or whatever `CostCap.ledger_path`
    points at). Useful as a pre-launch dry-run before `aero run --executor
    runpod` and as the post-mortem after a paid GPU session.
    """
    from aero.orchestration.cost_cap import CostCap

    cap = CostCap()
    ledger = cap.ensure_ledger()
    mtd = ledger.month_to_date_usd()
    typer.echo("")
    typer.echo(f"  cap                ${cap.cap_usd:.2f}")
    typer.echo(f"  month-to-date      ${mtd:.2f}")
    typer.echo(f"  remaining          ${cap.cap_usd - mtd:.2f}")
    typer.echo(f"  ledger entries     {len(ledger.entries)}")
    if ledger.has_orphaned():
        typer.echo("  WARNING: orphaned entries present — launches will be REFUSED")
    typer.echo("")
    if not ledger.entries:
        typer.echo("  (no entries)")
        return
    typer.echo(f"  last {min(n, len(ledger.entries))} entries:")
    for e in ledger.entries[-n:]:
        tag = e.tag.upper()
        billed = e.billed_cost_usd
        actual = f"{e.actual_hours:.3f}h" if e.actual_hours is not None else "running"
        typer.echo(f"    [{tag:<8}] {e.run_id:<32} {e.pod_type:<24} {actual:<12} ${billed:.2f}")


@cost_app.command("clear-orphan")
def cost_clear_orphan(
    run_id: str = typer.Argument(..., help="run_id of the orphan entry to retag."),
    new_tag: str = typer.Option(
        "errored",
        "--tag",
        help="Replacement tag: 'ok' or 'errored' (cannot be 'running' or 'orphaned').",
    ),
) -> None:
    """Manually re-tag an orphaned ledger entry so further launches are permitted.

    Use after verifying out-of-band (via the RunPod console) that the pod
    is actually terminated. CONSTITUTION Invariant 8 — operator action,
    not automatic.
    """
    if new_tag not in {"ok", "errored"}:
        typer.echo(f"--tag must be 'ok' or 'errored', got {new_tag!r}", err=True)
        raise typer.Exit(code=2)
    from aero.orchestration.cost_cap import CostCap

    cap = CostCap()
    ledger = cap.ensure_ledger()
    for i, e in enumerate(ledger.entries):
        if e.run_id == run_id and e.tag == "orphaned":
            ledger.entries[i] = e.model_copy(update={"tag": new_tag})
            cap._write_ledger(ledger)
            typer.echo(f"cleared orphan {run_id!r} -> tag={new_tag}")
            return
    typer.echo(f"no orphaned entry with run_id={run_id!r}", err=True)
    raise typer.Exit(code=1)


# =============================================================================
# `aero surrogate` — train surrogate baselines, log the eight provenance tags,
# attach the CertificateOfValidity as a JSON artifact (Stage 08, ADR-008)
# =============================================================================
surrogate_app = typer.Typer(
    name="surrogate",
    help="Train surrogate baselines (MLP / FNO / MGN); enforce CertificateOfValidity.",
    no_args_is_help=True,
)
app.add_typer(surrogate_app, name="surrogate")


@surrogate_app.command("train")
def surrogate_train(
    baseline: str = typer.Option(
        ...,
        "--baseline",
        help="Baseline name: 'mlp_baseline' | 'fno_smoke' | 'mgn_smoke'.",
    ),
    config_path: str = typer.Option(
        None,
        "--config",
        help="Hydra-style YAML config. Default: conf/surrogate/baselines/<baseline>.yaml.",
    ),
    executor: str = typer.Option(
        "local-ssh",
        "--executor",
        help="'local-ssh' (in-process / on an aero LXC) or 'runpod' (DoMINO production path).",
    ),
    host: str = typer.Option(
        "aero-dev",
        "--host",
        help="LXC the training runs on (local-ssh / DoMINO local-GPU dry-run).",
    ),
    pod_type: str = typer.Option(
        "NVIDIA H100 PCIe",
        "--pod-type",
        help="RunPod pod-type (runpod executor only).",
    ),
    container_image: str | None = typer.Option(
        None,
        "--container-image",
        help="OCI image for the RunPod pod (runpod executor only).",
    ),
    projected_hours: float = typer.Option(
        0.1,
        "--projected-hours",
        help="Pre-launch cost estimate (cost-cap gate; runpod only).",
    ),
    allow_dirty: bool = typer.Option(
        False,
        "--allow-dirty",
        help="Log a `-dirty` SHA instead of refusing — exploration runs only.",
    ),
) -> None:
    """Train a surrogate baseline and log the eight Stage-08 provenance tags.

    REFUSED since Stage 23 (ADR-053, exit 4): neither path launches a SIF through the guard, so
    the container digest it would record is one no launch checked. The flow below is kept for
    the port (docs/operator/deferred-work-ledger.md, Stage 23).

    The flow (Stage 08, ADR-008):

    1. Resolve the four-fold provenance tuple
       (``ProvenanceTuple(git_sha, dvc_input_hash, container_sif_sha256,
       config_hash)``); refuses to start if any component cannot be
       computed.
    2. Load the dataset via the discriminated loader (CC-BY-SA path or
       CC-BY-NC quarantined path).
    3. Construct the baseline + applicability envelope from the resolved
       config.
    4. ``fit()`` — runs in-process for ``local-ssh`` (Stage 08 default; the
       three smoke baselines all complete in seconds-to-minutes on CPU).
       The ``runpod`` path is plumbed but defers to Stage 09's production
       training entrypoint for the on-pod training script.
    5. ``set_certificate()`` — builds the cert, propagating the
       ``non_commercial`` taint flag.
    6. ``SurrogateProvenanceTags.from_certificate(...)`` composes the
       four-fold tuple + four surrogate tags, which are set on the run this
       command opened.
    7. The cert JSON lands as the MLflow artifact
       ``certificates/<baseline>.json``.
    """
    import json
    from datetime import UTC, datetime

    if baseline not in {"mlp_baseline", "fno_smoke", "mgn_smoke", "domino"}:
        typer.echo(
            f"unknown baseline {baseline!r} — choose 'mlp_baseline', 'fno_smoke', "
            "'mgn_smoke', or 'domino'",
            err=True,
        )
        raise typer.Exit(code=2)
    if executor not in {"local-ssh", "runpod"}:
        typer.echo(f"unknown executor {executor!r}", err=True)
        raise typer.Exit(code=2)
    # Stage 23 (ADR-053): neither path launches a SIF through the guard. The smoke baselines
    # train in-process and would record `surrogate-smoke.sif` without running it; the DoMINO
    # launch is frozen (ADR-013) and runs the pod's OCI image or a hand-built apptainer line.
    _refuse_unguarded_path(
        f"aero surrogate train --baseline {baseline}",
        "It records a container digest that no guarded launch checked: the smoke baselines "
        "train in-process, and the frozen DoMINO launch has no guarded path.",
    )

    # Stage 09 — DoMINO is the production surrogate. It does NOT train in-process;
    # the run is submitted to physicsnemo.sif on the executor target. Route early.
    if baseline == "domino":
        _train_domino_cli(
            executor=executor,
            host=host,
            config_path=config_path,
            pod_type=pod_type,
            container_image=container_image,
            projected_hours=projected_hours,
            allow_dirty=allow_dirty,
        )
        return

    # The three smoke baselines train in-process via local-ssh; their runpod
    # path is intentionally not wired (DoMINO is the production GPU path).
    if executor == "runpod":
        typer.echo(
            "the runpod executor is wired for --baseline domino (the Stage-09 "
            "production path); the smoke baselines (mlp/fno/mgn) train in-process "
            "via --executor local-ssh.",
            err=True,
        )
        raise typer.Exit(code=2)

    # Validate the host-side modules the smoke training needs are present.
    for module in ("torch", "mlflow"):
        if importlib.util.find_spec(module) is None:
            typer.echo(
                f"module {module!r} is not installed — install "
                "`aero[surrogate-smoke,provenance]` before running this command.",
                err=True,
            )
            raise typer.Exit(code=2)

    repo_root = Path.cwd()

    cfg_path = (
        Path(config_path)
        if config_path
        else repo_root / "conf" / "surrogate" / "baselines" / f"{baseline}.yaml"
    )
    if not cfg_path.is_file():
        typer.echo(f"config not found: {cfg_path}", err=True)
        raise typer.Exit(code=2)

    from omegaconf import OmegaConf

    cfg = OmegaConf.load(cfg_path)
    resolved = OmegaConf.to_container(cfg, resolve=True)
    assert isinstance(resolved, dict)
    assert isinstance(resolved.get("dataset"), dict)
    assert isinstance(resolved.get("train"), dict)
    assert isinstance(resolved.get("envelope"), dict)

    # --- four-fold provenance up front ----------------------------------------
    from aero.provenance.four_fold import (
        compute_provenance,
    )
    from aero.surrogates._common._dataset_pick import build_loader  # local helper below
    from aero.surrogates._common.certificate import ApplicabilityEnvelope
    from aero.surrogates._common.loaders import dataset_hash
    from aero.surrogates._common.provenance import SurrogateProvenanceTags, hparam_hash

    container_sif_basename = "surrogate-smoke.sif"
    # `resolved` is the OmegaConf -> plain dict result and is always keyed on
    # str; the cast is purely to give mypy strict the precise Mapping[str, Any]
    # the four-fold provenance contract requires.
    resolved_str_keys = cast(dict[str, Any], resolved)
    try:
        provenance = compute_provenance(
            repo_root=repo_root,
            container_sif=container_sif_basename,
            resolved_config=resolved_str_keys,
            dvc_inputs=(),  # refused above; the DVC datasets are `.dir` outputs (ADR-052)
            allow_dirty=allow_dirty,
        )
    except Exception as exc:
        typer.echo(f"provenance computation failed: {exc}", err=True)
        raise typer.Exit(code=2) from exc

    # --- dataset --------------------------------------------------------------
    loader = build_loader(
        dataset_id=resolved["dataset"]["id"],
        repo_root=repo_root,
        acknowledge_noncommercial=bool(resolved["dataset"].get("acknowledge_noncommercial", False)),
    )
    train_dvc_hash = dataset_hash(repo_root, loader.dvc_path)

    # --- baseline construction ------------------------------------------------
    envelope = ApplicabilityEnvelope(
        re_range=tuple(resolved["envelope"]["re_range"]),
        mach_range=tuple(resolved["envelope"]["mach_range"]),
        aoa_range_deg=tuple(resolved["envelope"]["aoa_range_deg"]),
        geometry_class=str(resolved["envelope"]["geometry_class"]),
    )
    from aero.surrogates._common.base import Surrogate
    from aero.surrogates.baselines import FNOSmoke, MGNSmoke, MLPBaseline

    # Explicit if/elif dispatch (not a class-table dict) because the latter
    # makes mypy strict treat the value type as `type[Surrogate]`, which is
    # abstract and rejects the concrete subclasses' kwargs.
    surrogate: Surrogate
    if baseline == "mlp_baseline":
        surrogate = MLPBaseline(
            training_dataset_dvc_hash=train_dvc_hash,
            dataset_id=loader.dataset_id,
            applicability_envelope=envelope,
        )
    elif baseline == "fno_smoke":
        surrogate = FNOSmoke(
            training_dataset_dvc_hash=train_dvc_hash,
            dataset_id=loader.dataset_id,
            applicability_envelope=envelope,
        )
    elif baseline == "mgn_smoke":
        surrogate = MGNSmoke(
            training_dataset_dvc_hash=train_dvc_hash,
            dataset_id=loader.dataset_id,
            applicability_envelope=envelope,
        )
    else:  # pragma: no cover — guarded by the up-front baseline-validity check
        raise typer.BadParameter(f"unknown baseline {baseline!r}")

    typer.echo(f"training {baseline} on {loader.dataset_id} ({len(loader)} samples) ...")
    surrogate.fit(iter(loader), **resolved["train"])
    cert = surrogate.set_certificate()
    typer.echo(f"  cert_status={cert.cert_status} non_commercial={cert.non_commercial}")

    # --- MLflow run + eight tags + cert artifact ------------------------------
    import mlflow

    mlflow.set_experiment("aero-surrogates")
    with mlflow.start_run(run_name=f"{baseline}-{loader.dataset_id}") as run:
        tags = SurrogateProvenanceTags.from_certificate(
            provenance=provenance,
            cert=cert,
            hparam_hash=hparam_hash(resolved["train"]),
        )
        for k, v in tags.as_mlflow_tags().items():
            mlflow.set_tag(k, v)
        # Cert JSON as an artifact under certificates/
        import tempfile

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump(cert.model_dump(mode="json"), f, indent=2, default=str)
            cert_tmp = Path(f.name)
        mlflow.log_artifact(str(cert_tmp), artifact_path="certificates")
        cert_tmp.unlink(missing_ok=True)
        typer.echo(f"  logged 8 tags + certificate JSON to MLflow run {run.info.run_id}")
        typer.echo(
            f"  fingerprint: git={provenance.git_sha[:12]} "
            f"dvc-inputs={provenance.dvc_input_hash[:12]} "
            f"cfg={provenance.config_hash[:12]} "
            f"train-data={train_dvc_hash[:12]} (issued {datetime.now(UTC).isoformat()})"
        )


# =============================================================================
# `aero geometry` — external-geometry ingestion + quality gate (Stage 18, ADR-033)
# =============================================================================
geometry_app = typer.Typer(
    name="geometry",
    help="Ingest external geometry (STL/3MF core; STEP via aero[cad]) through the quality gate.",
    no_args_is_help=True,
)
app.add_typer(geometry_app, name="geometry")


@geometry_app.command("ingest")
def geometry_ingest(
    path: str = typer.Argument(..., help="Geometry file (.stl, .3mf, .step/.stp)."),
    do_repair: bool = typer.Option(
        False,
        "--repair/--no-repair",
        help="Run the bounded declared repair pass (every action is ledgered).",
    ),
    json_out: str = typer.Option(
        "", "--json", help="Write the IngestedGeometry record (sans surface) as JSON here."
    ),
    min_feature_size: float | None = typer.Option(
        None,
        "--min-feature-size",
        help="Q5 floor on min(min_edge_length, min_altitude), absolute units.",
    ),
) -> None:
    """Load, quality-check, optionally repair, and gate an external geometry.

    Exit codes: 0 = passed the gate; 5 = GeometryError (malformed input, failed
    quality gate, or repair bounds exceeded) — the message names every failed check.
    """
    import json

    from aero.geometry import (
        GeometryError,
        IngestConfig,
        QualityGateConfig,
        RepairConfig,
        ingest,
    )

    config = IngestConfig(
        gate=QualityGateConfig(min_feature_size=min_feature_size),
        repair=RepairConfig() if do_repair else None,
    )
    try:
        record = ingest(Path(path), config=config)
    except GeometryError as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(code=5) from exc
    q = record.quality
    typer.echo(f"  ingested           {record.source} ({record.fmt})")
    typer.echo(f"  surface sha256     {record.surface_sha256}")
    typer.echo(f"  vertices / faces   {record.n_vertices} / {record.n_faces}")
    typer.echo(f"  watertight         {q.watertight}")
    typer.echo(f"  manifold           {q.manifold} (orientation ok: {q.orientation_consistent})")
    typer.echo(
        f"  intersections      {q.n_intersecting_pairs} (checked: {q.self_intersections_checked})"
    )
    typer.echo(f"  degenerate faces   {q.n_degenerate_faces}")
    typer.echo(f"  min edge / alt     {q.min_edge_length:.4e} / {q.min_altitude:.4e}")
    typer.echo(f"  bbox               {q.bbox_min} .. {q.bbox_max}")
    typer.echo(f"  area / volume      {q.surface_area:.6e} / {q.signed_volume:.6e}")
    if record.repairs:
        typer.echo("  repairs applied:")
        for action in record.repairs:
            typer.echo(f"    - {action.kind} (x{action.count}): {action.detail}")
    else:
        typer.echo("  repairs applied    (none)")
    if json_out:
        Path(json_out).write_text(json.dumps(record.model_dump(mode="json"), indent=2) + "\n")
        typer.echo(f"  record written     {json_out}")


# =============================================================================
# `aero crate` — result crates, the RESULTS-MUST-TRAVEL bundle (Stage 21, ADR-047)
# =============================================================================
crate_app = typer.Typer(
    name="crate",
    help="Verify, inspect and pack result crates (works without the cluster).",
    no_args_is_help=True,
)
app.add_typer(crate_app, name="crate")


def _crate_main(argv: list[str]) -> None:
    # The stdlib CLI is the one implementation; `python -I -B -m aero.crate` is the
    # clean-machine entry point (no typer needed), and this group is a convenience over it.
    from aero.crate.__main__ import main as crate_main

    raise typer.Exit(code=crate_main(argv))


@crate_app.command("verify")
def crate_verify(
    paths: Annotated[list[str], typer.Argument(help="Crate directories or .crate.zip files.")],
    expect_digests: str = typer.Option("", "--expect-digests", help="JSON {crate_id: digest}."),
) -> None:
    """Verify crates: hash every member, parse strictly, re-derive every number and verdict."""
    _crate_main(
        ["verify", *(["--expect-digests", expect_digests] if expect_digests else []), *paths]
    )


@crate_app.command("show")
def crate_show(path: str = typer.Argument(..., help="A crate directory or .crate.zip.")) -> None:
    """Verify one crate and print its claim tier, verdicts and limitations."""
    _crate_main(["show", path])


@crate_app.command("numbers")
def crate_numbers(
    paths: Annotated[list[str], typer.Argument(help="Crate directories or .crate.zip files.")],
) -> None:
    """Verify crates and print every number they carry (floats as float.hex) as JSON."""
    _crate_main(["numbers", *paths])


@crate_app.command("pack")
def crate_pack(
    directory: str = typer.Argument(..., help="A crate directory."),
    output: str = typer.Argument(..., help="The .crate.zip to write (never overwritten)."),
) -> None:
    """Verify a crate directory and write its deterministic .crate.zip."""
    _crate_main(["pack", directory, output])


if __name__ == "__main__":
    app()
