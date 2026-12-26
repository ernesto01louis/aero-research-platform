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

> **Stage 24 is open and `partial`. No registry run has started.** The compute plan is approved; two
> pull requests land before the first run (§1).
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
| 3 | Every active-stack case runs once through the registry path, and is read back | ❌ | not started: needs PR 2 (below) |
| 4 | The triage, one row per case | ❌ | not started |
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
- **`tests/stage_04/test_hydra_config.py::test_case_yaml_covers_every_casespec_field` fails on `main`**
  and in no CI job, because the `tests/stage_*` suites are not gated. `CaseSpec.section` (Stage 15)
  is missing from `conf/case/naca0012.yaml`, so an `aero run naca0012` `config_hash` does not name
  the section. V&V runs are not affected: they hash the whole spec. Not fixed in this stage so far.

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
