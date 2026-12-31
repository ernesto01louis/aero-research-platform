# STAGE 25 — Foundation IV: The Turbulent Canonical Cases (ADR-051)

> **Stage 24 ran the whole registry** (`v0.1.3`, ADR-051 row 24): 19 cases through `aero vv run`, 7 pass, 12 fail, each
> failure with a written first diagnosis. Read its handoff first, above all §6a:
> `docs/handoffs/STAGE-24-foundation-run-the-registry-DONE-2026-12-26.md`.
>
> **This stage takes three turbulent NASA cases to a pass or to a demonstrated root cause** that the operator accepts
> (ADR-051 row 25): `flat_plate_te`, `naca0012_verification` and `bump_2d`. They have never passed since Stage 5, and the
> mission's publication bar (`00-MISSION-AND-SCOPE.md` §5) needs them.
>
> **All three have a set-up error that is already known** (below). Stage 24 changed none of them, on purpose. So the first
> step is to run NASA's case instead of ours, and only then to look for solver problems.
>
> A tolerance is a contract. Cluster CPU only, no cloud cost. **The operator approves a compute plan before any run.**

## BEFORE YOU START — READ

1. `CLAUDE.md` and `.aero-stage`. Set it to `25` in the first commit, with the Dependabot prefix `ci(stage-25)`;
   `tests/unit/test_workflow_hygiene.py` requires the two to agree.
2. The Stage-24 handoff: §6a (diagnoses), §6 (gotchas), §7 (open items).
3. ADR-051 (rows 25 and 26), ADR-005 (the V&V harness), ADR-012 and ADR-017 (the blunt trailing edge and its erratum of
   2026-12-31).
4. The code:
   - `aero/vv/tmr/{flat_plate,naca0012,bump_2d}.py` (the cases);
   - `aero/adapters/openfoam/{tmr_specs,tmr_case_writer,case_writer,geometry}.py` (meshes and dictionaries);
   - `data/references/tmr/*/reference.md` and `tests/vv/test_tmr_*.py`.
5. **The runs of Stage 24 that may still be going:** see "Runs you inherit". Look at them before you start anything
   on `aero-dev`.

## What is known about the three cases

NASA's set-ups were read again on 2026-12-31 from the repository `TMBWG/turbmodels` (`flatplate.html`, `bump.html`,
`naca0012_val.html`, `naca0012numerics_val.html`, `naca0012numerics_grids.html`).

### `flat_plate_te`: half the Reynolds number

| | NASA | Ours |
|---|---|---|
| Reynolds number | 5e6 per unit length, so 1e7 over the 2-unit plate | 5e6 over the plate |

- Cf is 12.63 % off (limit 5 %). At equal Re_x the largest deviation is 0.41 %.
- **First step:** `reynolds=1.0e7` in `FlatPlateTE`. A run takes about 2.5 minutes. This is the most likely pass.
- **Correct with it:** `FlatPlateTE.reference()` and the module docstring name the "White correlation" as the source. The file
  holds NASA's CFL3D SST data (`reference.md` is right).
- `tests/vv/test_tmr_flat_plate.py` is `xfail(strict=True)`. It fails as soon as the case passes, so its marker goes in
  the same change.
- The SU2 path reads the same spec. SU2 is frozen (ADR-013), so only make sure its unit tests still hold.

### `bump_2d`: a solid floor where NASA has symmetry planes

| | NASA | Ours |
|---|---|---|
| Floor ahead of and behind the wall section (x = 0 to 1.5) | symmetry plane | no-slip wall (`_bump_blockmesh` puts all three floor blocks into `wall`) |
| Length ahead and behind | 25 units | 10 units |
| Reynolds number | 3e6 per unit length | the same |

- Cp is 23.6 % off (limit 3 %) and Cf 64.3 % (limit 5 %).
- **First step:** split the floor patch, as `Bump2DSpec`'s own docstring describes it, and re-run before touching anything
  else. A run takes about 3 minutes (47 520 cells, 3000 iterations).
- **Then:** the pressure residual has stalled between 1e-4 and 1e-3 since Stage 10. It may have the same cause: the long
  floor boundary layer and its very flat cells. If it stays, extend the domain to 25 units, then look at the numerics.
- The mesh sweep test (`test_bump_gci_mesh_sweep`) passed unexpectedly on 2026-10-15. Decide its marker after the fix, not before.

### `naca0012_verification`: another airfoil, on a coarse surface mesh, with an unstable start

| | NASA | Ours |
|---|---|---|
| Trailing edge | **sharp**: the 12 % formula up to x = 1.00893, scaled back to chord 1 (11.894 % thick) | **blunt**, 0.00252 chords (`trailing_edge_thickness=0.0025`) |
| Outer boundary | about 500 chords | 100 chords |
| Cell length along the surface at the nose | 0.0000125 chords (the grid families of the numerical study) | 0.0043 chords, the same everywhere |
| ... and at the trailing edge | 0.000125 down to 0.0000125 chords (the same families) | 0.0042 chords |

- Nothing is measured: `simpleFoam` dies after 85 iterations. It was never stable (residuals rise from iteration 5).
- **The registered case cannot reproduce its reference as it stands,** because NASA's airfoil has no blunt base. ADR-017 also
  estimated that a blunt base cannot come within 3 % even when converged.
- **The sharp version of Stage 5 converged, 20.9 % too high** (Cd 0.009813; friction 0.0067 is about right, pressure drag about
  twice too high). Stage 5 traced it to the trailing-edge cells. A second candidate, never tested, is the coarse nose:
  0.0043 chords is several hundred times NASA's cell.
- **Suggested route, to be confirmed in the compute plan:** NASA's scaled sharp airfoil, surface cells graded towards nose and
  trailing edge, 500 chords, then three meshes. If our mesh generator cannot do that well, NASA publishes its own grids.
- **The reference value** in `cd.csv` is 0.00812, which is FUN3D's value for the Spalart-Allmaras model. The case solves with
  k-omega SST, for which NASA lists 0.00809 (CFL3D) and 0.00808 (FUN3D). See D2.

## Decisions to put to the operator at stage open (not yet decided)

| # | Question | Notes |
|---|---|---|
| D1 | The compute plan | The runs are short (minutes each, the NACA mesh study perhaps longer). `aero-dev` is busy with the wing runs, so plan these on `aero-build`, one at a time and never beside a FULL CI run. Fix the mesh studies and the pass rule **before** the first run |
| D2 | `cd.csv`: 0.00812 (other turbulence model) or 0.00809 (the model we solve)? | 0.4 % apart, against a limit of 3 %. Decide **before** the first valid result is known. Precedents: ADR-054 and ADR-055 |
| D3 | The NACA 0012 geometry: replace the blunt case by NASA's sharp one? | An ADR that supersedes the blunt part of ADR-012 and ADR-017. Recommended: yes |
| D4 | `turek_hron_cfd3`: give the registered case the 2 wall layers of the July run? | The July pass was on another mesh, and 396 cells moved the amplitude by 30 %. So a mesh study comes before any pass counts. This stage or the next |
| D5 | What happens to a steady solve that stops at its iteration limit? | Today it is scored like a converged one, and nothing records it. At least record it; better: no verdict without convergence |
| D6 | `dataset_hash` and the surrogate certificate | It lapses on **2027-01-20**, as decided at Stage 24. The ADR is due before a renewal, and nothing before the optimizer stage needs one |

## Deliverables

1. **Bookkeeping (first commit):** `.aero-stage` → `25`, the Dependabot prefix, a `status: partial` handoff
   `docs/handoffs/STAGE-25-foundation-turbulent-canonical-cases-DONE-YYYY-MM-DD.md` with `stage_tag: v0.1.4`, `next_stage: 26`
   and `next_stage_name: "Stage 26 — Foundation V: Forward-Model Validation for the Optimization Targets"`; the README
   regenerated.
2. **The compute plan,** approved before the first run (D1).
3. **The corrected cases,** each change with a unit test that pins it against NASA's description: the Reynolds number per unit
   length, the floor patches, the airfoil shape.
4. **A run of each case** through `aero vv run` on `main`, read back with `scripts/provenance_readback.py --mirror`, and a
   mesh study wherever a pass is claimed.
5. **y+ measured, not estimated,** for these cases. The deferred-work ledger gives this stage that item, together with the wake
   cut that fails `checkMesh` on non-orthogonality.
6. **The results of the foil and wing studies** in this handoff (next section).
7. **A check of every other digitized or copied reference against its source,** axis labels and definitions first. Stage 24
   found two of them wrong (ADR-054, ADR-055), and D2 is a third inconsistency. Not yet checked:
   `cylinder_strouhal_re100`, `laminar_airfoil_naca0012`, `t3a`, the Turek-Hron tables and the frozen transonic cases.
8. **The close:** `v0.1.4` through a release pull request; the operator cuts the tag.

## GO / NO-GO

- **GO requires:**
  - each of the three cases passes, **or** carries a root cause shown by a run (not a hypothesis) that the operator accepts;
  - the compute plan was approved before the first run;
  - no tolerance moved, and no case became `pass` without a passing run;
  - all required CI green.
- **NO-GO** leaves the handoff `partial` and names what is missing. That is acceptable. A cause that is only likely is not a
  demonstrated one.

## Runs you inherit

Both studies run by themselves as systemd units on the Proxmox host. They do not need a session. Their state is under
`/root/.local/state/` there. **Never use `systemctl stop` on a lane:** it ends the solve on `aero-dev`. No host restart while they run.

| | Plunging foil | Flapping wing |
|---|---|---|
| Plan (approved) | `docs/operator/plunging-foil-compute-plan.md` | `docs/operator/flapping-wing-compute-plan.md` |
| State | `aero-foil/`: `a/*.progress`, `a/records/`, `gate.progress` | `aero-wings/`: `start.progress`, `gate.progress`, `a/assessment.txt` |
| Units | `aero-foil-*` | `aero-wing-*` |
| Block A | since 2026-12-31, 02:15 UTC; expected end 2027-01-01, about 16:30 UTC | starts by itself once at most one foil run is left |
| Block B | **waits for the operator.** The 5 % rule can no longer be met: coarse and present mesh already differ by 5 to 12 % of the thrust | starts by itself if the plan's rule allows it |

**For the foils:** give the operator the results and a new estimate for the registered runs (the plan asks for this).

**For the wings:**
- After about one hour: no crash, and the same number of steps per cycle on the present, coarse and fine mesh.
- After about 16 hours, the runs cross t = 100. That is the test of the rounding error as the cause of the force spikes.
- Exit code 5 means "finished, but not settled". It is a result, not a crash.

**The rules of both plans stay as approved.** They use only our own results, never the distance to the experiment. A run lost
to a restart or the network is repeated once. A run that fails on its own is not repeated: it gets its diagnosis.

**State of the foil runs on 2026-12-31, 17:08 UTC** (all five healthy; ends extrapolated from the share of simulated time):

| Run | Done | Expected end (UTC) | Time limit |
|---|---|---|---|
| St 0.2 laminar, half time step | 81 % | 12-31, 19:00 | 36 h |
| St 0.3 laminar, fine | 50 % | 01-01, 07:00 | 36 h |
| St 0.3 transition model, fine | 41 % | 01-01, 11:00 | 36 h |
| St 0.2 laminar, fine | 39 % | 01-01, 14:00 | 48 h |
| St 0.2 transition model, fine | 39 % | 01-01, 16:30 | 48 h |

- Finished and read back: all four coarse runs, and St 0.3 laminar with half the time step.
- The operator allows more than 36 h for every foil run. The two 48 h runs were handed to new watchers (`aero-foil-a-1b`, `-2b`).
  Their logs are `a/*.fine.adopted.log`; the older `a/*.fine.log` of these two simply stops.
- A fine foil run needs 2.3 times the steps of the present mesh, not 1.5 times as planned: the time step shrinks with the cell
  size squared. Use this in the estimate for block B.
- Progress: `python3 scripts/aero_progress.py --once`. Judge the pace over whole strokes only.
- The gates of both studies start block B through `aero-stage24/wave.sh`. Keep the folder `/root/.local/state/aero-stage24/` and the
  main checkout until both studies are finished.

## Working setup

- **Work in a git worktree of your own,** made from a fresh `origin/main`. The main checkout
  (`/root/projects/aero-research-platform`) is six or more commits behind. Leave it alone while the studies run: they use its `.venv`.
- **Never change that `.venv`** (no `uv sync`, no `pip install`) while a study runs. It still holds version 0.1.2, so
  `test_installed_version_is_the_pyproject_version` fails there. Make a second environment for tests and commits:
  `uv venv <dir>`, then `uv pip install --python <dir>/bin/python -e '<worktree>[dev]'`, and put `<dir>/bin` first on `PATH`.
- **Commands that need MLflow** (`aero vv report`, the read-back) can use the main `.venv` with `PYTHONPATH=<worktree>`.
- **Never bare `git stash`** in a worktree; the stash is shared.
- **Merging an approved pull request** without a session: `/root/.local/state/aero-stage24/close/land.sh` is the tested pattern. It is
  tied to one commit, waits for the 12 contexts and a quiet `main`, and stops at anything unexpected.
- **Releasing, in this order:** merge, wait for CI on `main`, `release_readiness.py --gate release --online`, dispatch
  `release-readiness` (it refuses once the tag exists), tag, wait for `tag-handoff-gate`, publish the Release with the built files,
  then record the DOI in a small pull request.

## Infra, conventions and inherited notes

- **Which runs count:** `aero vv report --latest` counts a run only if its commit is on `main` **and** it carries both v1
  schemes. The second part is the default since Stage 24. Cross-check with `scripts/vv_report_crosscheck.py`.
- **A failed solve is a record** (`vv_status=fail` with a `vv_failure` reason). A solve lost to infrastructure logs nothing.
- **Study runs** log under `<case>-sweep` and can never become a verdict.
- **A change of a case's spec moves its `config_hash`.** Say so in the CHANGELOG.
- **`refined()` may leave graded first cells at their size.** This was wrong for the foil and the wing, and all three
  cases here do it too: they scale only the cell counts. Fix that before trusting a mesh study.
- **`grid_convergence_index` calls a diverging series monotone** (ledger). Check the three values by eye.
- **Long solves** go through `scripts/run_long.sh` with `AERO_RUN_LONG_REAP=1`. A wait must not depend on a session: use a
  systemd unit.
- **One host:** `aero-build` and `aero-dev` share 16 cores. Never two FULL CI runs at once, and never push to a branch while
  a self-hosted job runs on it.
- **CI and merging:** 12 required contexts; headers of at most 100 characters; squash merges break stacked branches; before a
  merge, check that no scheduled run is in progress on `main` (the nightly really starts between 11:30 and 15:00 UTC).
- **Merging, tagging and publishing a Release are operator acts** (SECURITY.md). Every approval names its pull request and
  does not carry over.
- **GPU:** the OpenFOAM container has no GPU solver, and these cases are far too small to need one. The operator would like GPU
  support some day. The ledger holds that item ("GPU support").
- **Hard don'ts** (unchanged): never create the two ADR-045 records, never fill a B-sentinel, keep
  `stage-20-evidence-2026-09-20`, never write a crate under `data/vv/`, leave PR #21 alone unless the operator asks,
  never print `.dvc/config.local`, Vault output, the `AERO_*` secrets or the Zenodo webhook configuration.

## Waiting for the operator

- The Vault stays sealed until a new container has to be signed. Before unsealing it, back up `/etc/aero/minio.env` and
  `/etc/aero/mlflow.env` on LXC 212: the Vault Agent rewrites both.
- Limiting MLflow's storage account to its own bucket, and deleting the disabled old account.
- The foils' block B, once block A is assessed (see above).
- Any run beyond the two approved plans, and every merge, tag and Release. All approvals given for Stage 24 are used up.

## POST-STAGE HANDOFF (mandatory)

One file, kept from the first commit to the close. Emphasise:
- per case: what NASA specifies, what we ran before, what we run now, and the result with its mesh study;
- the results of the foil and wing studies, and what the operator decided about the foils' block B;
- the operator's answers to D1 to D6;
- what Stage 26 must know: which forward models are now trustworthy, and at which conditions.

Author the Stage-26 prompt in `docs/handoff-bundle/` before closing. ADR-051 row 26 still names the wake-capture hypothesis,
which ADR-055 withdrew, so the flapping half of that stage needs a new question.
