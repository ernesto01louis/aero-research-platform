# Stage 24 compute plan (APPROVED 2026-12-26)

Written 2026-12-25; **approved by the operator on 2026-12-26 as written, with every recommendation
(D1 to D7)**, before any run. It answers D1 to D6 of
[the Stage-24 prompt](../handoff-bundle/STAGE-24-foundation-run-the-registry.md) and adds D7. The
results, and any deviation from this plan, are recorded in the Stage-24 handoff, not here.

## Summary

- **19 of the 20 active cases can run.** `hg2007_rigid_foil` cannot (D7).
- **About 45 to 50 hours of machine time in three waves**, spread over about three days. One after
  another, the same runs would take about 150 hours.
- **Cluster CPU only, no cloud cost.** About 5 GB of new files; the share has 24 TB free.
- **Most long runs are expected to fail their tolerance.** The stage's value is a trustworthy record
  and a first diagnosis for each case, not new passes.
- **Two small code changes must land first.** Without them, 10 of the 19 cases hit the 30-minute
  limit of `aero vv run`, and at least 4 would leave no record at all.

## What the measurements changed

All of this was read on 2026-12-25 from the existing run directories. Nothing was launched.

1. **The flapping runs behind the "24.3 h" in the Stage-24 prompt never finished.** The Stage-14
   campaign was stopped early, at 95 %, 98 % and 80 % of the planned time. Extrapolated from their
   last measured rate, a full run takes 25.6 h (base), 25.0 h (advanced) and 30.7 h (delayed).
2. **A failed solve leaves no trace.** `BenchmarkRunner` raises before it logs when a solve crashes,
   times out or is judged not converged. This is why `plunging_airfoil_hg2007` reads `missing`,
   although more than 60 of its solves reached their end time.
3. **Today's loader rejects all three old flapping runs as not converged.** In the base and advanced
   runs the mean lift is flat, but the lift peaks jump near cycle 12 (0.57 to 0.89, and 0.87 to 1.15)
   and stay unsteady above the 2 % limit. Two different motions jump at the same cycle, which suggests
   a set-up cause. The delayed run's mean is still moving. A full rerun will probably be rejected too.
4. **All five plunging foils finish, converge and miss the 15 % band.** Scored with today's code, the
   old runs give the errors in the table below.
5. **Every single-solver case uses one core**, so they can run side by side. With several plunging
   solves at once a run took 8.5 to 9.2 h, against 7.3 h alone: about 20 % slower.
6. **`aero-build` and `aero-dev` are not separate machines.** Both are containers on one 16-core host,
   and all 8 CPUs of `aero-build` are also assigned to `aero-dev`. The plan therefore counts cores
   once and starts at most 5 single-core solves together.

## Before the first run: two pull requests

| PR | Content |
|---|---|
| 1. Open the stage | `.aero-stage` 24, the Dependabot prefix, the partial handoff with this plan |
| 2. Make long runs recordable | `aero vv run --timeout-hours`; failed solves are logged; the gate filter (D1, D5); the weekly job (below) |

**Logging failed solves:** a solve that crashes, times out or does not converge is logged as `fail`
with its four provenance terms and a reason tag. It gets no measured value. No tolerance and no
convergence limit moves, and nothing can become a pass this way.

**The weekly `moving-vv` job:** it keeps only the lock-in cylinder. The plunging foil needs 7 to 10 h,
has hit the job's 4 h limit almost every week, and wastes those 4 h each time. It stays available as a
manual run with a 16 h limit.

## The waves

Each run goes through `aero vv run --case <name>` from a clean `main`, detached, with cleanup of
stranded solves on. After each run, `scripts/provenance_readback.py --mirror` checks it before the
next wave starts.

### Wave 1: short cases, about 3 h, daytime

On `aero-build`, one after another (about 1 h). The last two run on `aero-dev` at the same time.

| Case | Expected time | Expected result | Basis |
|---|---|---|---|
| `blasius_flat_plate` | minutes | pass | nightly |
| `laminar_airfoil_naca0012` | 5 min | pass | nightly |
| `cylinder_strouhal_re100` | 25 min | pass | nightly |
| `t3a_flat_plate_transition` | minutes | pass | 2026-07 |
| `turek_hron_cfd2` | minutes | pass | 2026-10 |
| `flat_plate_te` | 2 min | fail | nightly |
| `bump_2d` | 3 min | unknown: only ever run as a grid sweep | nightly sweep |
| `naca0012_verification` | minutes | fail: diverges near iteration 83 | Stage 22 |
| `turek_hron_cfd3` | 0.8 to 2.5 h | pass | 2026-07 |
| `oscillating_cylinder_lockin` | 1.3 to 1.6 h | pass | weekly |

### Wave 2: plunging foils, 10 to 12 h, overnight

All five side by side on `aero-dev`. Limit per run: 16 h.

| Case | Expected time | Expected result (error, limit 15 %) |
|---|---|---|
| `plunging_airfoil_hg2007` | 7.3 to 9.7 h | fail, 217 % |
| `plunging_airfoil_hg2007_st02` | 8.9 h | fail, 35 % |
| `plunging_airfoil_hg2007_st02_lm` | 9.9 h | fail, 28 % |
| `plunging_airfoil_hg2007_st03` | 7.1 h | fail, 58 % |
| `plunging_airfoil_hg2007_st03_lm` | 7.9 h | fail, 66 % |

### Wave 3: coupled case and flapping wings, 31 to 34 h

On `aero-dev`, the only machine set up for coupled runs. Limit per run: 48 h.

| Case | Expected time | Expected result |
|---|---|---|
| `turek_hron_fsi3` | 20.3 h alone | pass (Stage 19: GO on all five bands) |
| `flapping_wing_wbd2004` | 25.6 h | fail: not converged |
| `flapping_wing_wbd2004_advanced` | 25.0 h | fail: not converged |
| `flapping_wing_wbd2004_delayed` | 30.7 h | fail: not converged |

`turek_hron_fsi3` starts first and alone for an hour, because its core use was never recorded. The
flapping runs follow only if the measured load leaves room. Otherwise they run afterwards, which adds
about a day.

## Rules during the runs

- No pull request into `main` is opened, updated or merged while a wave runs. The nightly check at
  05:00 UTC goes on as usual.
- Waves 2 and 3 stay clear of Sunday 02:00 UTC unless PR 2 has already shortened the weekly job.
- A run lost to a host restart or a network fault is repeated once. A run that fails on its own is
  not repeated: it gets its diagnosis.
- If a wave exceeds its estimate by half, the next one waits for the operator.

## Decisions

| # | Question | Recommendation |
|---|---|---|
| D1 | Count only runs with the new provenance? | **Yes**, switched on after wave 3. Until then, show the scheme beside each row |
| D2 | How do long and coupled cases run? | Through `aero vv run` with the new time limit. The Turek-Hron pair runs without the mesh ladder, as in October |
| D3 | The compute plan | The three waves above |
| D4 | What is a first diagnosis? | Measured value against reference, the log evidence and ranked causes, one section per case in the handoff |
| D5 | Do runs from pull requests count? | **No.** Today they do: three of the newest rows (commit `77919a2`) come from #89's test merge, which is not on `main`. The `ci_event` tag that the prompt names does not exist, so the filter checks that a run's commit is on `main` |
| D6 | The surrogate certificate, expiring 2027-01-20 | **Let it lapse.** It guards only surrogate-assisted optimization, which no stage before 27 uses. Write the `dataset_hash` ADR before the renewal |
| D7 | `hg2007_rigid_foil` | **Defer it**, like its flexible twin. Its time step and end time come from values that Stage 20 left empty for good, so `case_spec()` refuses to build. The report would show `deferred` and the ADR-046 reason, never a pass |

D7 changes a gate, so it needs a short ADR amendment. With it, 19 active cases remain.

## Expected end state

If the expectations hold: 8 pass, 10 fail with a diagnosis, `bump_2d` open until it runs, and
`hg2007_rigid_foil` deferred. The OpenFOAM stack stays RED. Stage 25 takes on the turbulent cases and
Stage 26 the plunging and flapping physics.

## Not verified

- `turek_hron_fsi3` brings its own 48 h limit, so the 30-minute limit does not apply to it (the
  Stage-24 prompt says it does). It has never run through `aero vv run`, only through the Stage-19 driver. Before
  wave 3, its loading and scoring are rehearsed on the Stage-19 output, without logging.
- The slowdown of `turek_hron_fsi3` beside other solves is unknown.
- The flapping times are extrapolated, and the runs had slowed down as they went.
