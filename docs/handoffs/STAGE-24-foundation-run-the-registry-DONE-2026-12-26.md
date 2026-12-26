---
stage: 24
stage_name: "Stage 24 — Foundation III: Run the Registry"
status: partial
date_started: 2026-12-26
date_completed: 2026-12-26
session_duration_hours: 1
claude_code_version: "2.1.150 (Claude Code)"
model: "claude-opus-5-6"
git_sha_start: e49a52fe20cd87f6c57decd4ec93dbbeefc3a6c1
git_sha_end: e49a52fe20cd87f6c57decd4ec93dbbeefc3a6c1
stage_tag: v0.1.3
next_stage: 25
next_stage_name: "Stage 25 — Foundation IV: The Turbulent Canonical Cases"
---

# Stage 24 — Foundation III: Run the Registry — IN PROGRESS

> **Stage 24 is open and `partial`.** The compute plan is approved, both preparatory pull requests are
> merged (#90, #92), wave 1 is done (6 pass, 4 fail, §6a) and wave 2 started on 2026-12-26 at 13:10 UTC.
>
> - **The prompt of record** is `docs/handoff-bundle/STAGE-24-foundation-run-the-registry.md`.
> - **The compute plan** is `docs/operator/stage-24-compute-plan.md`, approved by the operator on
>   2026-12-26 as written, before any run. It corrects three statements of the prompt (§3).
> - **The V&V gate is RED at stage open** (openfoam: 7 pass, 4 fail, 9 missing).
> - No tolerance moves. No case becomes `pass` without a passing run. Stage 20 stays closed. PR #21 is
>   left alone.

## 1. Deliverables status

| # | Deliverable (from the stage prompt) | Status | Note |
|---|---|:-:|---|
| 1 | Bookkeeping (first commit) | ✅ | `.aero-stage` 24, Dependabot prefix `ci(stage-24)`, this handoff, README regenerated |
| 2 | The compute plan, approved before the first run | ✅ | approved 2026-12-26 (§2) |
| 3 | Every active-stack case runs once through the registry path, and is read back | ⚠️ | wave 1 done (10 cases), wave 2 running (5), wave 3 to come (4) |
| 4 | The triage, one row per case | ⚠️ | wave 1 in §6a |
| 5 | The gate change (D1, D5) | ⚠️ | D5 is on; D1 is built (`--require-v1`) and becomes the default after wave 3 |
| 6 | The close: `v0.1.3` | ❌ | — |

(✅ = done, ⚠️ = partial, ❌ = not done / blocked)

**PR 2, before any run:**

- `aero vv run --timeout-hours`.
- A failed solve is logged as `fail` with its four terms, a reason and no measured value. A solve lost
  to infrastructure, or a defect in the analysis code, logs nothing.
- The gate counts only runs whose commit is on `main`, and shows the scheme beside each row.
- The weekly `moving-vv` keeps only the lock-in cylinder.
- `hg2007_rigid_foil` is deferred (ADR-046, amended 2026-12-26).

**The gate right after PR 2** (openfoam): 5 pass, 2 fail, 12 missing, 2 deferred. Before, it was 7
pass, 4 fail and 9 missing. No physics changed. Four cases have only runs from branches, so they read
`missing` until the waves re-run them: `t3a_flat_plate_transition`, `turek_hron_cfd3` and the two `st03`
foils. The rigid foil moved from `missing` to `deferred`.

## 2. Decisions made

The operator approved the plan on 2026-12-26 with all of its recommendations:

| # | Decision |
|---|---|
| D1 | The gate counts only runs under both v1 schemes, **switched on after wave 3**. Until then the report shows the scheme beside each row |
| D2 | Long and coupled cases run through `aero vv run` with the new time limit. The Turek-Hron pair runs single-shot, without the mesh ladder |
| D3 | Three waves, about 45 to 50 h of cluster CPU, no cloud cost |
| D4 | One diagnosis section per failing case in this handoff: measured against reference, the log evidence, ranked causes |
| D5 | Runs from pull requests do not count: a run counts only if its commit is on `main` |
| D6 | The Stage-17 surrogate certificate lapses on 2027-01-20. The `dataset_hash` ADR comes before any renewal |
| D7 | `hg2007_rigid_foil` is deferred, like its flexible twin: Stage 20 left the values its time step needs empty for good |

## 3. Deviations from the stage plan

Three statements of the stage prompt were wrong. The compute plan corrects them, and the prompt stays
as written:

- "Longest recorded run 24.3 h" for the flapping cases: those runs were stopped at 80 to 98 % of their
  end time. A full run is estimated at 25.0 to 30.7 h.
- "The CLI's executor ceiling is 30 min" for `turek_hron_fsi3`: a coupled case brings its own ceiling
  (48 h).
- "They log to the same experiment (`ci_event` tag)": no such tag exists, so D5 checks the commit.

## 4. Environment / dependency / schema changes

- **The NAS storage app `aero-minio` is switched off (2026-12-26,** with the operator's approval). Its
  root login had leaked into a transcript in October and still worked. No client used it. Its data is
  kept, and every object also exists in the `aero-nfs` DVC remote with the same size. The `aero-nas`
  DVC remote therefore answers at no address; it was already dead at `192.168.2.100:9000`.

## 5. CI/CD changes

- The Dependabot prefix is `ci(stage-24)`.
- `moving-vv`: the schedule runs `oscillating_cylinder_lockin` only (limit 4 h per solve). A dispatch
  can name any moving case (limit 16 h per solve, 18 h per job).
- `vv-smoke`, `vv-transonic` and `vv-scale-resolving` check out the full history, which the report
  needs to tell which runs count.
- The V&V jobs' own output files are git-ignored, and a V&V CI run on a dirty tree now fails.

## 6. Gotchas discovered

- **Every CI run on `main` since 2026-10-16 is tagged `<sha>-dirty`.** Stage 22 made the V&V suite
  write `vv-deselected.jsonl` into the checkout at collection, before the first tuple is computed, and
  git does not ignore that file. Those runs name no clean commit, so D5 would ignore the nightly runs
  too. PR 2 fixes the cause and pins it with a test; the recorded runs keep their tags.
- **`scripts/stage11_moving_vv.py` exits 0 when the verdict is `fail`**, so `moving-vv` would show a
  completed plunging-foil run as PASS. None has completed in that job so far. PR 2 fixes it.
- **The required `pytest unit` job installs only the `dev` extra.** A unit test that goes through the
  CLI can pass here, where every extra is installed, and fail there with "missing dependency". Check in
  a second environment: `UV_PROJECT_ENVIRONMENT=<dir> uv sync --locked --extra dev`.
- **Before merging, check that no scheduled run is in progress on `main`.** GitHub started the 05:00 UTC
  smoke run of 2026-12-26 at 11:30, and merging #92 cancelled it half way (`cancel-in-progress`). Its
  cylinder solve then ran on without an owner on aero-build, although `AERO_RUN_LONG_REAP=1` was set:
  a cancelled job still leaves its solver behind. It logged nothing. The cause is not investigated.
- **`tests/stage_04/test_hydra_config.py::test_case_yaml_covers_every_casespec_field` fails on `main`**
  and in no CI job, because the `tests/stage_*` suites are not gated. `CaseSpec.section` (Stage 15)
  is missing from `conf/case/naca0012.yaml`, so an `aero run naca0012` `config_hash` does not name
  the section. V&V runs are not affected: they hash the whole spec. Not fixed in this stage so far.

## 6a. The triage (D4)

Every run below was made on `main` at `ffc860f` through `aero vv run`, carries both v1 schemes, and was
read back with `scripts/provenance_readback.py --mirror` (all checks pass).

### Wave 1 (2026-12-26, 11:47 to 13:10 UTC; estimated 3 h)

| Case | Result | Measured error (limit) | MLflow run |
|---|---|---|---|
| `blasius_flat_plate` | pass | Cf 2.15 % (5 %) | `d2d326723eee4a75a972ce7578ee0604` |
| `laminar_airfoil_naca0012` | pass | Cl 0.23 % (1 %), Cd 0.16 % (10 %) | `448b479b3e924d19913df0d10fb29427` |
| `cylinder_strouhal_re100` | pass | St 4.01 % (5 %) | `2f2a08fe96ce4ad497184b1e810bfedc` |
| `t3a_flat_plate_transition` | pass | onset 18.4 % (20 %), Cf 24.4 % (25 %) | `ef96913e2e77446995aac712a95cd088` |
| `turek_hron_cfd2` | pass | Cd 0.39 % (5 %), Cl 0.24 % (10 %) | `9acebf8731ca417ca2025878ca96915d` |
| `flat_plate_te` | **fail** | Cf 12.63 % (5 %) | `37ae1eb8f0f74eafb00dc691ab6f987a` |
| `bump_2d` | **fail** | Cp 23.6 % (3 %), Cf 64.3 % (5 %) | `92b434e742504064b5e49608d9aed2a1` |
| `naca0012_verification` | **fail** | none: `solver-crashed` | `fddf754bae8c4ad3a91725377b8a4aba` |
| `turek_hron_cfd3` | **fail** | amplitude 29.8 % (15 %); Cd 3.77 % (5 %), f 2.93 % (5 %) | `4aed2d9ace294523943b4655d9967617` |
| `oscillating_cylinder_lockin` | pass | St 0.63 % (3 %) | `2de7639cda344463b1d089ca436be024` |

The first eight ran one after another on aero-build, the last two side by side on aero-dev.

### `flat_plate_te`: the case runs at half the reference Reynolds number

- **Measured:** Cf is 10 to 12.6 % above the CFL3D SST data along the whole plate. The solve converged
  (1043 iterations, all residuals below 1e-6).
- **Cause, shown from this run's output:** NASA defines Re = 5e6 per unit length, so 1e7 over the
  2-unit plate, and `data/references/tmr/flat_plate/reference.md` says the same. `FlatPlateSpec.reynolds`
  is based on the plate length, and the case sets it to 5e6. The solve therefore used nu = 4e-7
  instead of 2e-7 (`constant/transportProperties`).
- **Check:** at equal Re_x (our Cf at `x` against the reference at `x/2`, 179 points over
  x = 0.05 to 0.99) the largest deviation is **0.41 %**. That is a comparison, not a result: the case
  stays `fail` until it is run at the right Reynolds number.
- **Not the cause:** the solver, the mesh (y+ of the first cell centre is below 0.1) and the
  turbulence model. The "correlation-spread" explanation of Stage 10 is wrong.
- **For Stage 25:** `reynolds=1.0e7`. This moves the case's `config_hash`. The SU2 path reads the same spec.

### `bump_2d`: the floor ahead of and behind the bump is a solid wall

- **Measured:** the suction peak is a quarter too weak (Cp -0.34 against -0.45 at x = 0.67). Cf is 26 to
  64 % too low, and worst at the start of the wall: 0.0020 against 0.0056 at x = 0.005.
- **Cause 1, shown from the case files:** NASA has a viscous wall only from x = 0 to 1.5 and symmetry
  planes on the floor on both sides. `Bump2DSpec` describes exactly that, but `_bump_blockmesh` puts all three floor
  blocks into the no-slip patch `wall` (`blockMeshDict`). The boundary layer has grown over 10 units
  before it reaches the bump. Cf near x = 0 is what a flat plate has at Re_x = 3e7 (0.0020 to 0.0022).
- **Open, in order of likelihood:** (2) the solve stopped at its 3000-iteration limit with p residuals of
  1e-4 to 1.3e-3 over the last 1000 iterations, so it did not converge to its own criterion; this is the plateau known since Stage 10,
  and it may have the same cause; (3) the inlet and outlet runs are 10 units long, against NASA's 25.
- **For Stage 25:** split the floor patch, then re-run before touching anything else.
- **A gap in the gate:** a steady solve that stops at its iteration limit is scored like a converged one.
  Nothing records it. Ledger item.

### `naca0012_verification`: numerical divergence from the first iterations

- **Measured:** nothing. `simpleFoam` died of a floating-point exception after 85 iterations.
- **Log evidence:** the Ux residual rises from iteration 5 on (0.003, then 0.056 at iteration 24) and never
  falls back. At iteration 40 the forces are already unphysical (Cl = -2.97 and Cd = -2.58 for a symmetric
  airfoil at zero incidence). The continuity error jumps from 8e-6 to 1.7e-2 between iterations 54 and 60.
- **Correction to ADR-017:** it reports "~83 stable iterations" and reads the blow-up as the shedding
  wake of a blunt base. This run was never stable, so that reading has no support here.
- **Ranked causes, none tested:** (1) an impulsive start with second-order momentum convection, SIMPLEC
  and U relaxation 0.7; (2) the cells at the blunt trailing edge (`trailing_edge_thickness` 0.0025, 8
  cells) with a first cell of 2e-6; (3) a truly unsteady wake, once the first two are out of the way.
- **For Stage 25:** start from a first-order or potential-flow field with lower relaxation, and log the
  mesh quality first.

### `turek_hron_cfd3`: the registered case has no wall layers, the July pass had them

- **Measured:** lift amplitude 2.842 against 2.189 (29.8 %, limit 15 %) is the only miss. Mean drag 3.77 %
  and frequency 2.93 % are within their 5 %. MLflow `4aed2d9ace294523943b4655d9967617`, 47 min on aero-dev.
- **Log evidence:** the oscillation is settled. The half-range is 2.839 in every one-second window from t = 6
  to 12, so neither the scoring window nor a transient explains it.
- **Cause, from comparing the case files:** the July run (`turek_hron_cfd3-r0-20260726-040629`, amplitude 2.197,
  a pass) was rung R0 of the mesh ladder, with 2 surface layers. The registered case has
  `n_surface_layers = 0`, and `aero vv run` walks no ladder (ADR-034, D2). `snappyHexMeshDict` differs in the
  layer block only; every other dictionary is identical (40 404 against 40 800 cells).
- **The compute plan expected a pass, wrongly:** its basis was the July run on the other mesh.
- **What it means:** 396 near-wall cells move the amplitude by 30 %, so the July pass is not mesh-converged
  evidence either. `turek_hron_cfd2` has no layers too and passes, because it is steady.
- **For the fix (needs a decision, Stage 25 or later):** give the registered case the 2 layers of R0, and
  run a mesh study before calling it a pass.

## 7. Open items for the next stage (and beyond)

- **PR 2, then waves 1 to 3** of the compute plan, with a read-back after each wave.
- **Operator:**
  - replace the Zenodo webhook token before the next release (disconnect GitHub in the Zenodo account
    settings, reconnect, switch the repository back on);
  - the Vault stays sealed until it is needed (signing a new SIF). Back up `/etc/aero/minio.env` and
    `/etc/aero/mlflow.env` on LXC 212 first, because the Vault Agent rewrites both.
- **Storage keys:** the Vault copy `aero/minio/dvc-sa` is outdated; MLflow's MinIO account still
  inherits the root user's rights, and limiting it to `aero-mlflow` does not need the Vault; the
  disabled old account can be deleted once nothing has missed it.
- **orjson and pillow** each carry an advisory with no fixed release. The diskcache waiver is due for
  review by 2027-01-31, and a unit test fails after that date.
- **Next stage's prompt:** `docs/handoff-bundle/STAGE-25-*.md`, to be written before this stage closes.

## 8. Pointers for the next session

- **Read first:** this file, the compute plan, then ADR-051 row 24, ADR-052 and ADR-053.
- **Run first:** `aero vv report --latest`, and `scripts/run_long.sh list root@aero-dev` (and
  `root@aero-build`) to see whether a wave is running.

## 9. Artifacts produced

- `docs/operator/stage-24-compute-plan.md`.

## 10. Confidence / risk note

- **Sure:** the wall-time estimates of the single-solver cases, which come from full or nearly full
  recorded runs.
- **Not sure:** `turek_hron_fsi3` has never run through `aero vv run`, and its slowdown beside other
  solves is unknown. Its loading and scoring were rehearsed on 2026-12-26 on the
  Stage-19 output `turek_hron_fsi3-20260727-152140`, without logging: all five quantities load and are
  within tolerance (errors 0.9 to 4.7 %).
