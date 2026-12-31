---
stage: 24
stage_name: "Stage 24 — Foundation III: Run the Registry"
status: complete
date_started: 2026-12-26
date_completed: 2026-12-31
session_duration_hours: 4
claude_code_version: "2.1.150 (Claude Code)"
model: "claude-opus-5-6"
git_sha_start: e49a52fe20cd87f6c57decd4ec93dbbeefc3a6c1
git_sha_end: 4ffb45b64102e7ca85a27e5e369a96c3cca91072
stage_tag: v0.1.3
next_stage: 25
next_stage_name: "Stage 25 — Foundation IV: The Turbulent Canonical Cases"
---

# Stage 24 — Foundation III: Run the Registry — COMPLETE (v0.1.3 tagged)

> **Stage 24 is `complete`: GO.** All 19 cases that can run have run once through the registry path, under both v1
> schemes, and were read back: **7 pass, 12 fail**, each failure with a first diagnosis (§6a). `git_sha_end` is the last code
> commit of the release pull request (`4ffb45b`).
>
> **`v0.1.3` is tagged and published (2026-12-31),** each step with the operator's approval. #98 merged at 14:36 UTC as `9ec25fc`;
> `release_readiness.py --gate release --online` printed `READY TO TAG v0.1.3 at 9ec25fc` (12/12 PASS); the files come from
> `release-readiness` run 52989398358, dispatched before the tag; annotated tag object `c383f2c`; `tag-handoff-gate` run
> 53004607634 succeeded. Zenodo archived the GitHub Release as
> **10.5281/zenodo.25842271**. The first publication at 17:02 UTC did not reach Zenodo, because the repository's switch
> there was still off. The same Release was published again at 17:49 UTC, with tag, notes and files unchanged.
>
> - **The V&V gate stays RED** (openfoam: 7 pass, 12 fail, 2 deferred). That is this stage's result, not a gap in it.
> - **The main finding:** most of the misses come from our own set-up or reference, not from the solver. Two references were misread
>   (ADR-054, ADR-055), and all three turbulent NASA cases are set up differently from NASA's.
> - **Two mesh studies are not finished** (§7). They were approved separately, do not belong to this stage's exit, and report into
>   the Stage-25 handoff.
> - No tolerance moved. No case became `pass` without a passing run. Stage 20 stays closed. PR #21 is left alone.
> - Prompt of record: `docs/handoff-bundle/STAGE-24-foundation-run-the-registry.md`. Compute plan:
>   `docs/operator/stage-24-compute-plan.md`, approved 2026-12-26 before any run.

## 1. Deliverables status

| # | Deliverable (from the stage prompt) | Status | Note |
|---|---|:-:|---|
| 1 | Bookkeeping (first commit) | ✅ | `.aero-stage` 24, Dependabot prefix `ci(stage-24)`, this handoff, README regenerated |
| 2 | The compute plan, approved before the first run | ✅ | approved 2026-12-26 (§2) |
| 3 | Every active-stack case runs once through the registry path, and is read back | ✅ | 19 of 19, all read back: 7 pass, 12 fail |
| 4 | The triage, one row per case | ✅ | §6a, all three waves |
| 5 | The gate change (D1, D5) | ✅ | D5 since #92; D1 (`--require-v1`) is the default since 2026-12-31 |
| 6 | The close: `v0.1.3` | ✅ | #98 merged, tag and GitHub Release published, DOI 10.5281/zenodo.25842271; the Stage-25 prompt is written |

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

**The gate at the close (2026-12-31, `main` at `6f4df1c`):** 7 pass, 12 fail, 4 frozen, 2 deferred. Switching D1 on changed no row.
`scripts/vv_report_crosscheck.py` read all 3368 runs of the experiment on its own route and agrees for all 25 cases, with and without
the scheme condition. Five rows are newer than §6a because CI repeats those cases, with the same verdicts.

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

**ADR-054, accepted by the operator on 2026-12-29** ("yes, I accept ADR-054 as written"): the plunging-foil
reference moves to thesis Fig 6.7, the 15 % tolerance stays, and only new runs can change a verdict.

**Merges, approved by the operator on 2026-12-29** ("open the pull requests once the wings are done", "merge
the pull requests once their checks pass"): the pull requests of `stage-24-wave-results`,
`stage-24-foil-reference` and `stage-24-foil-study`, in this order. Tags and releases are not included.
All are merged since 2026-12-31: #93 (wave results), #94 (foil reference), #95 (foil study), #96 (wing reference,
ADR-055) and #97 (wing study), the last two on approvals of their own.

## 3. Deviations from the stage plan

Three statements of the stage prompt were wrong. The compute plan corrects them, and the prompt stays
as written:

- "Longest recorded run 24.3 h" for the flapping cases: those runs were stopped at 80 to 98 % of their
  end time. A full run is estimated at 25.0 to 30.7 h.
- "The CLI's executor ceiling is 30 min" for `turek_hron_fsi3`: a coupled case brings its own ceiling
  (48 h).
- "They log to the same experiment (`ci_event` tag)": no such tag exists, so D5 checks the commit.

**One change to an approved plan:** the plunging-foil runs may take 48 h each instead of 36 h (operator, 2026-12-31,
while block A was running). The limit enters no result. Reason and affected runs:
`docs/operator/plunging-foil-compute-plan.md`, "Changed on 2026-12-31".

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
- **Found at the close (2026-12-31): the case is not NASA's.** NASA's airfoil closes to a sharp trailing edge
  (`naca0012_val.html`), ours has a blunt one of 0.00252 chords. NASA's boundary is about 500 chords away, ours 100. Our cells
  along the surface are 0.0043 chords long, also at the nose; NASA's finest families have 0.0000125 there. So even a stable run could not have
  reproduced the reference. Details and the suggested route: the Stage-25 prompt.
- **Ranked causes of the divergence, none tested:** (1) an impulsive start with second-order momentum convection, SIMPLEC
  and U relaxation 0.7; (2) the cells at the blunt trailing edge (`trailing_edge_thickness` 0.0025, 8
  cells) with a first cell of 2e-6; (3) a truly unsteady wake, once the first two are out of the way.
- **For Stage 25:** NASA's sharp airfoil first (an operator decision). Then a first-order or potential-flow start with lower
  relaxation, and the mesh quality logged before the solve.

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

### Wave 2 (2026-12-26, 13:10 to 23:35 UTC; 10.4 h, estimated 10 to 12 h)

| Case | Result | C_T measured | C_T in `thrust.csv` | Error (limit 15 %) | Wall time (estimate) | MLflow run |
|---|---|---|---|---|---|---|
| `plunging_airfoil_hg2007` (St 0.4) | **fail** | 0.950 | 0.30 | 216.8 % | 9.8 h (7.3 to 9.7) | `6e5dcc9269d2439cb46bf1c4f5add310` |
| `plunging_airfoil_hg2007_st02` | **fail** | 0.130 | 0.20 | 35.2 % | 9.4 h (8.9) | `7ea68de31e2543b994ff1867410edabd` |
| `plunging_airfoil_hg2007_st02_lm` | **fail** | 0.144 | 0.20 | 27.8 % | 10.4 h (9.9) | `e1110e1ef311424994ff22aafddb3be0` |
| `plunging_airfoil_hg2007_st03` | **fail** | 0.348 | 0.22 | 58.2 % | 7.3 h (7.1) | `9ae3ddf055ed43e094e4d20f59bbaab7` |
| `plunging_airfoil_hg2007_st03_lm` | **fail** | 0.365 | 0.22 | 66.1 % | 8.5 h (7.9) | `c2d5cd975e534bde8a8eb4547b14c4df` |

### The five plunging foils: the reference is misread, so these errors measure nothing

- **Cause, shown from the source:** `thrust.csv` was read from Fig 2.9 of the Heathcote thesis (p. 56) as
  thrust against Strouhal number. That figure plots thrust against **reduced frequency k_G**, and §2.2.3
  says its series are at **one constant St of 0.19**. The St values in `reference.md` are what k_G gives at a
  fixed h = 0.175 (St = 2 k_G h/π: k_G 1.5, 2.4 and 3 become St 0.17, 0.27 and 0.33), so Stage 12
  probably converted the axis that way. All three reference values are affected; 0.30 at St 0.4 was an
  estimate from the start.
- **The file already contradicted itself:** it gives C_T = 0.20 at St 0.2, yet quotes the change from drag
  to thrust at St 0.17. That crossover belongs to the teardrop foil of chapter 5, not to the NACA 0012.
- **The right figure is Fig 6.7** (p. 154): the rigid NACA 0012 at Re 10 000, h = 0.175, against St, "with end
  plates at both ends", so nominally 2-D. That is exactly this case. It is read by
  `scripts/stage24_digitize_hg_fig67.py` into `fig67_digitization.csv`.

| St | Ours, laminar / transition model | `thrust.csv` | Fig 6.7, interpolated | Deviation from Fig 6.7 |
|---|---|---|---|---|
| 0.2 | 0.130 / 0.144 | 0.20 | 0.168 ± 0.018 (markers partly hidden) | -23 % / -14 % |
| 0.3 | 0.348 / 0.365 | 0.22 | 0.424 ± 0.025 (one marker partly hidden) | -18 % / -14 % |
| 0.4 | 0.950 | 0.30 | 0.856 ± 0.044 | +11 % |

- **That table is a comparison, not a result.** The uncertainties include the figure reading and the 5 % of
  the strain gauge. All five cases stay `fail` until the reference is replaced and they run again. A first
  reading by eye gave 0.14 at St 0.2 (commit `caf0a78`); the script corrected it.
- **What is left after the correction:**
  - St 0.2 and 0.3 are settled: thrust per cycle is constant to 1e-4 over the last 8 cycles. All four runs
    are 14 to 23 % low, so the gap is systematic, not a sampling error.
  - St 0.4 never becomes periodic: thrust per cycle runs from 0.73 to 1.36 and the mean lift stays negative
    (deflected wake). The mean over cycles 4 to 22 is known to about ± 9 % only (95 %), so +11 % is
    not a safe pass. More cycles are needed.
  - Efficiency (recomputed here, not a logged metric) is 0.17, 0.14 and 0.17 for the laminar runs at St 0.2,
    0.3 and 0.4. Fig 2.10 shows about 0.19, 0.14 and 0.11 (read by eye). At St 0.4 our power input is about
    a quarter too low, so the thrust there may be close for the wrong reason.
- **Correction to ADR-022:** its root cause ("2-D against 3-D", a slope "far too steep" against a "nearly
  flat" experiment) has no support. The measured 2-D curve is as steep as ours, and the rig was 2-D.
  ADR-022 also dropped the grid study because the case was "a NO-GO regardless of discretization".
  That reason is gone too. The only mesh evidence is Stage 11's pair at St 0.4 (0.91 against 0.96).
- **What repeats the error:** `reference.md` and `thrust.csv`, the case docstring, ADR-021 and ADR-022, the
  CHANGELOG (Stages 12 and 13), the Stage 11 to 13 handoffs, the July 2026 external review, and the four
  records `data/vv/stage13_reportable_plunging_*`. ADR-039 quotes ADR-022's -28 %/+58 % as a reason for its
  25 % bands. Its own reference comes from chapter 5 and is not affected, and Stage 20 stays closed. No
  committed crate contains these cases.
- **For the fix (needs the operator, Stage 26 or earlier):**
  1. **ADR-054 (accepted 2026-12-29)** replaces the three values with Fig 6.7. The tolerance stays 15 %. It says
     openly that our numbers were known first and that the change favours us;
  2. dated errata on the documents above: done 2026-12-29. The case docstring changes with the values, and
     the recorded results are never edited;
  3. a grid and time-step study, more cycles at St 0.4, and efficiency as a second quantity;
  4. a check of every other digitized reference against its figure, axis labels first.

### Wave 3 (2026-12-26, 23:35 UTC to 2026-12-30, 19:20 UTC)

| Case | Result | Measured | Wall time (estimate) | MLflow run |
|---|---|---|---|---|
| `turek_hron_fsi3` | **pass** | all five quantities, errors 0.9 to 4.7 % | 32.0 h (20.3) | `477b2cc559ac4bdfa5778fe956535269` |
| `flapping_wing_wbd2004` | **fail** | not converged; no value logged | 23.1 h (25.6) | `540cd8fd1576421a8870bdb4119fc593` |
| `flapping_wing_wbd2004_advanced` | **fail** | not converged; no value logged | 22.6 h (25.0) | `fe1eb4c5ba994aeeab1d3df5f2bd0950` |
| `flapping_wing_wbd2004_delayed` | **fail** | not converged; no value logged | 27.3 h (30.7) | `07fbf2ab4d64410aab518167f42f49de` |

- **FSI3's slowdown** is not explained yet.
- **The wings started 32 h late.** The load beside FSI3 was 10.7 of 16 CPUs, so the queue held them
  back as planned. Nothing started them when FSI3 ended on 2026-12-28 07:40 UTC, because the watcher
  had died with its session. They were started by hand on 2026-12-29 at 16:02 UTC. A hold needs a waiter
  that does not depend on a session.

### The three flapping wings: force spikes from t = 100 on, and a reference on another scale

- **Measured:** the convergence rule rejects all three because the lift peaks change from cycle to cycle. The runs repeat
  July's cycle by cycle.
- **Likely cause, supported by this run's output: the motion table is rounded.** `flapping_motion_table` writes time
  with 8 significant digits, so from t = 100 on its steps are only exact to 1e-5 instead of 1e-6. The standard and
  the advanced wing have no force spike above 0.1 between the ramp and t = 100. The first ones come at t = 100.01 and
  101.79, and 2908 and 2207 follow. Table rows with a spike carry about 13 times the rounding error
  (in acceleration) of the other rows. That would explain why two different
  motions jumped in the same cycle. A run with an exact table has not been made.
- **Without the spikes the first two are periodic:** the platform's own rule accepts their record up to t = 100
  (7 and 5 settled cycles of 11). The delayed wing is not: its lift per cycle still
  runs from -0.01 to 0.30 after cycle 8, and it had small spikes before t = 100.
- **The July miss, shown from the source: the reference is on twice our scale.** Wang, Birch and
  Dickinson divide forces by the largest quasi-steady force, and so do we. Their plotted curves (Figs 2 to 4)
  follow that. The averages printed in their text do not: all six experimental ones are 1.99 to 2.00 times the
  mean of the plotted curve, read from the vector graphics of the PDF. Their quasi-steady averages show the same
  without any figure: Eq 14 gives 0.374, 0.469 and 0.374, and the paper prints 0.75, 0.95 and 0.75.
  `mean_coefficients.csv` holds the printed values. The paper does not say where the factor comes from.
- **An independent simulation confirms our scale.** Bos et al. (2008, J Fluid Mech 594:341) computed the symmetrical
  wing with the same definition. Their printed averages (0.84 and 1.47) are twice their plotted ones too. Our drag
  curve follows theirs with a correlation of 0.99, and a best factor of 0.98.

| Timing | C_L, ours | Experiment, plotted | Their 2-D, plotted | `mean_coefficients.csv` | Ours against half of it | C_D, ours | Experiment, plotted | Their 2-D, plotted |
|---|---|---|---|---|---|---|---|---|
| symmetrical | 0.467 | 0.43 | 0.41 | 0.86 | +9 % | 0.712 | 0.67 | 0.71 |
| advanced | 0.573 | 0.47 | 0.50 | 0.93 | +23 % | 0.730 | 0.64 | 0.65 |
| delayed | 0.106 | 0.19 | 0.11 | 0.38 | -44 % | 0.875 | 0.55 | 0.62 |

- **That table is a comparison, not a result.** Our values are time means from cycle 9 on, theirs come from
  the first four cycles (2-D: the last two of them). All three cases stay `fail`. The limit is 25 %, and only the
  symmetrical timing was pre-registered as a gate. The authors also warn that 2-D and 3-D coefficients
  should "strictly speaking" not be compared with each other.
- **The advanced wing is close in the mean only.** Its lift curve does not follow the paper (correlation 0.65 with
  the experiment, 0.22 with their 2-D), so a pass there could be right for the wrong reason.
- **Correction to Stage 14:** its root cause ("overset wake-capture dissipation") has no support left. Drag was
  half of the reference too, and a finer mesh changed the lift by less than 1 %.
- **A third defect, hidden so far:** `_load_flapping` takes the plain mean of the samples, but the time step
  varies. It would report 0.54 instead of 0.47 for the standard wing. July's 0.467 came from a script
  that weights by time. The thrust of the plunging foils is weighted by time too and is not affected. The mean
  Cd and Cl of `_load_moving` and `_load_transient` have the same flaw. The only scored one is the mean drag of
  `turek_hron_cfd3`, where the time step hardly varies and the difference is 0.003 %. The unscored Cd of the
  lock-in cylinder is 1.3 % too high.
- **What repeats the error:** `reference.md` and `mean_coefficients.csv`, the case docstring, the pre-registration,
  the Stage 14 handoff and CHANGELOG entry, `data/vv/stage14_flapping_nogo.json`, and ADR-026, which gives this
  NO-GO as a reason to demonstrate the optimizer on an airfoil. The committed crate
  `stage14-rigid-flapping-wbd2004` contains it as well. Crates are immutable, so its correction goes beside it.
- **The fix has a pull request of its own,** from branch `stage-24-wbd-reference`. The operator accepted ADR-055 and
  approved that merge on 2026-12-30. It brings the new reference values, a motion table with 12 digits, the
  time-weighted mean in `_load_flapping` and the dated errata. The ADR says openly that our numbers were known first and
  that the change favours us. The 25 % limit stays.
- **Then, under a compute plan of its own:** a short run across t = 100 to test the cause, all three wings again, and a mesh
  and time-step study before anything is called validated.

## 7. Open items for the next stage (and beyond)

- **The flapping wings:** three separate defects (§6a). ADR-055 is accepted and merged (#96). The new runs
  follow `docs/operator/flapping-wing-compute-plan.md`, **approved by the operator on 2026-12-31 as written**, and
  start by themselves once at most one foil run is left.
- **ADR-054 is accepted (2026-12-29) and merged (#94):** the new plunging-foil values and the check of clause D5.
  The new runs, the grid study and the longer run at St 0.4 are in
  `docs/operator/plunging-foil-compute-plan.md`, **approved by the operator on 2026-12-29 as written**. Block
  A (the grid study) runs since 2026-12-31, 02:15 UTC. Its results go into the Stage-25 handoff.
- **Operator:**
  - ~~replace the Zenodo webhook token~~ done on 2026-12-31: the operator disconnected GitHub in Zenodo, reconnected it and
    switched the repository back on. `v0.1.3` was archived over the new connection;
  - the Vault stays sealed until it is needed (signing a new SIF). Back up `/etc/aero/minio.env` and
    `/etc/aero/mlflow.env` on LXC 212 first, because the Vault Agent rewrites both.
- **Storage keys:** the Vault copy `aero/minio/dvc-sa` is outdated; MLflow's MinIO account still
  inherits the root user's rights, and limiting it to `aero-mlflow` does not need the Vault; the
  disabled old account can be deleted once nothing has missed it.
- **orjson and pillow** each carry an advisory with no fixed release. The diskcache waiver is due for
  review by 2027-01-31, and a unit test fails after that date.
- **The surrogate certificate lapses on 2027-01-20** (D6). The `dataset_hash` ADR comes before any renewal.
- **Next stage's prompt:** `docs/handoff-bundle/STAGE-25-foundation-turbulent-canonical-cases.md`. It also says how to look after the
  two studies that are still running.

## 8. Pointers for the next session

- **Read first:** this file, then the Stage-25 prompt, then ADR-051 rows 25 and 26.
- **Do not re-read:** the wave-by-wave history. §6a holds every result and diagnosis.
- **Run first:** `aero vv report --latest`; `systemctl list-units 'aero-*'` on the Proxmox host, and
  `scripts/run_long.sh list root@aero-dev`, to see which study runs are still going.

## 9. Artifacts produced

- `docs/operator/stage-24-compute-plan.md`.
- `docs/operator/plunging-foil-compute-plan.md` (approved 2026-12-29).
- `docs/operator/flapping-wing-compute-plan.md` (approved 2026-12-31).
- `docs/adrs/ADR-054-plunging-foil-reference-from-fig-6-7.md` (accepted), with
  `scripts/stage24_digitize_hg_fig67.py` and
  `data/references/unsteady/plunging_airfoil_hg2007/fig67_digitization.csv`.
- `docs/adrs/ADR-055-flapping-wing-reference-on-the-plotted-scale.md` (accepted), with `scripts/stage24_digitize_wbd_figs.py`,
  `data/references/flapping/wbd2004_2d_ellipse/plotted_means.csv` and `crates/ERRATA.md`.
- `scripts/foil_grid_study.py` and `scripts/wing_grid_study.py`, the two study drivers.
- `docs/release/RELEASE-NOTES-v0.1.3.md`, CHANGELOG `[0.1.3]`, the version bump, and the Stage-25 prompt.

## 10. Confidence / risk note

- **Sure:** the 19 recorded results (each read back; two independent reads of MLflow agree); the cause at the flat plate; both
  misread references, shown from the sources.
- **Likely, not shown by a run:** the rounded motion table as the cause of the wings' force spikes. The first wing-study runs
  test it. The solid floor as the cause at the bump.
- **Open:** why the NACA 0012 solve diverges; why FSI3 took 32.0 h instead of 20.3 h; whether the present foil and wing meshes are
  good enough.
- **Risks:** the two narrow passes (T3A at 18.4 of 20 % and 24.4 of 25 %, the cylinder at 4.0 of 5 %) could turn with a small
  change. A host restart ends the running studies.
