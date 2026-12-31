# Compute plan for the flapping-wing runs (APPROVED 2026-12-31)

**Approved by the operator on 2026-12-31 as written, with every recommendation (D1 to D6),** before any run
("Yes go ahead"). The merge of the pull request for this plan keeps its own approval. The plan covers what
[ADR-055](../adrs/ADR-055-flapping-wing-reference-on-the-plotted-scale.md) asks for: a short run across
t = 100, a grid and time-step study, and then the three registered cases again. Results will go into the
stage handoff, not into this file.

## Summary

- **Two blocks, about 57 to 74 hours of machine time in total.** Block A is the test across t = 100 together with
  the study (34 to 46 h). Block B holds the three registered cases (23 to 28 h).
- **About 245 to 265 core-hours, cluster CPU only, no cloud cost,** about 6 GB of new files.
- **Block B starts only if the force spikes are gone and the present mesh and time step are good enough**
  (rule below, fixed now).
- **Expected result: the symmetrical wing passes, the advanced one lands close to the limit, the delayed one fails.**
- **Two merges must come first.** One is done, the other needs its own approval.

## What the existing runs show

Read on 2026-12-30 from this week's runs and from July's, which are still on disk. Nothing was launched.

1. **Every run that crosses t = 100 starts to jump there,** including one on another mesh and one with another
   time step. All of them share the rounded motion table. That fits the suspected cause but does not prove it.
2. **The time step matters more than the wing mesh.** For the symmetrical wing, a doubled time step lowers the mean lift by 3.0 %.
   A wing mesh coarser by a factor of 1.5 raises it by 1.2 %. The two act in opposite directions, so a study that refines
   both together could hide them. This plan refines them separately.
3. **Eleven cycles are enough for the study.** Both differences are the same in cycles 9 to 11 as in cycles 13
   to 21 (3.0 and 3.0 %, 1.2 and 1.2 %). Such runs end at t = 99, just before the spikes. Nine cycles would be too few:
   the platform's convergence rule then rejects three of the four comparable records. At eleven it accepts all four.
4. **The outer mesh and the wall cells were never tested on their own.** The built-in mesh sweep leaves both
   at their size. The outer cells are 0.37 chords wide, more than twice the widest cells of the wing mesh.
5. **Refining is expensive here.** With 1.6 times the cells, a time step takes 2.1 times as long, because the
   pressure solver also needs more iterations.

## Before the first run

| Merge | Content | Approval |
|---|---|---|
| 1 | `stage-24-wbd-reference`: ADR-055, the new reference values, the exact motion table, the time mean | given on 2026-12-30, merged on 2026-12-31 (#96) |
| 2 | `stage-24-wing-study`, for this plan (FULL CI run) | open |

The second one contains:

- **True refinement:** wall cells, wing mesh and outer mesh scale together. A test shows that the files of the
  registered cases do not change. No spec entry is added, so their `config_hash` stays.
- **A study script like the one for the foils.** Its runs are logged with full provenance under the tag
  `<case>-sweep`, which the gate ignores. No study run can become a verdict.
- **The rule below as code,** tested on made-up series.

## Block A: the test across t = 100 and the study, 34 to 46 h

On `aero-dev`, six single-core lanes side by side. Limit per run: 72 h.

| Setting | Cells | Wall cell | Outer cell | Time step | Cycles | Time per run |
|---|---|---|---|---|---|---|
| **present** (also the test) | 42 600 | 0.0050 | 0.37 | present | 14.25 | 15.6 h |
| coarse | 23 800 | 0.0067 | 0.49 | present | 11.25 | 4.3 h |
| fine | 75 600 | 0.0038 | 0.28 | present | 11.25 | 34 to 46 h |
| double step | 42 600 | 0.0050 | 0.37 | doubled | 11.25 | 6.3 h |
| half step | 42 600 | 0.0050 | 0.37 | halved | 11.25 | 24.7 h |

(Cell sizes in chords. The Courant limit scales with the mesh: 1.5, 2 and 2.67, so that the time step stays
the same. The time-step runs use 4 and 1. July's run at 4 was stable.)

| Lane | Runs, in this order | Time |
|---|---|---|
| 1 and 2 | fine: symmetrical, advanced | 34 to 46 h |
| 3 and 4 | half step: symmetrical, advanced | 24.7 h |
| 5 and 6 | present, coarse, double step: symmetrical, advanced | 26.2 h |

- **The result of the test is there after about 16 h.** The study runs do not depend on it.
- **All first runs are checked after one hour:** crashes, the real pace, and whether the time step is the same on all
  three meshes.
- **The delayed wing is not in the study.** Its lift per cycle wandered between -0.02 and 0.30 this week and does not
  repeat, so a difference between two meshes would say nothing.

### The rule for block B, fixed before any run

1. **The test.** After t = 100, both present runs have fewer than 10 force jumps above 0.1 per cycle (0.17 to 0.18 in C_L),
   in each of cycles 13 and 14. This week it was 150 to 235, and none before t = 100. The platform's own
   convergence rule must accept both records, too.
2. **The numerical uncertainty.** For each wing, the mean lift over cycles 9 to 11 gives one uncertainty for the mesh and
   one for the time step: the grid convergence index (safety factor 1.25) of the present setting.
   The two are added, not combined by squares. **The limit is 8 % of C_L.**
   - The observed order counts if it lies between 0.5 and 2. Above 2, 2 is used.
   - Below 0.5, or if the three values do not converge steadily, the uncertainty is three times the largest
     difference.
   - The foils' range (1 to 2) does not suit the time step: its expected order is about 1, right at the edge.

What follows from it:

- **Test failed:** block B does not start at all. The cause is then another one and gets a diagnosis.
- **Test passed:** the delayed wing starts, and each of the other two starts if its own uncertainty is at most 8 %.
- **Over 8 %:** that wing waits for the operator. Half the time step would cost 45 to 47 h per run, the fine
  mesh about 73 to 97 h.

The rule uses only our own results, never the distance to the experiment.

### Added on 2026-12-31, before any run

Where the plan says nothing, `scripts/wing_grid_study.py` takes the careful side. The rule itself is unchanged.

- **A study run that finishes but does not settle, or that is missing,** holds its own wing back for the operator.
  Without both present runs there is no decision at all.
- **A present run that does not settle keeps its record,** because the force jumps are counted from it. A failed study
  run is now logged in MLflow, too, under `<case>-sweep`. Before, it left nothing.
- **The time step is measured, not assumed.** The rule uses the number of steps per cycle that each run really took.
- **Whether the time step stays the same on all three meshes was checked again,** because on the plunging foils it
  shrinks with the square of the cell size. The July fields say it will stay on the wings: the cell that sets it lies 0.05 to
  0.07 chords from the wall, both its sides scale with the mesh, and the flow speed there hardly changes. The check after
  one hour confirms it or not.

## Block B: the registered cases, 23 to 28 h

Through `aero vv run --case <name>`, side by side on `aero-dev`, 24 cycles as before, limit 48 h. Each is followed by
`scripts/provenance_readback.py --mirror`.

| Case | Time (this week) | Expected C_L | Against the new reference (limit 25 %) |
|---|---|---|---|
| `flapping_wing_wbd2004` | 23.1 h | 0.47 | pass, about 8 % high |
| `flapping_wing_wbd2004_advanced` | 22.6 h | 0.57 to 0.58 | open, 22 to 24 % high |
| `flapping_wing_wbd2004_delayed` | 27.3 h | none | fail: not converged |

- **A smaller time step would probably move us away from the experiment.** Extrapolated from July's two time
  steps, the symmetrical lift rises to about 0.48 (+11 %). If the advanced wing reacts the same way, it ends
  25 to 27 % high, at or beyond the limit. The present time step favours us, so this has to stand beside the result.
- **What a pass means:** the 25 % contract is met, and the gate counts it. If the numerical uncertainty could carry the
  case across the limit, the record says "pass, not validated". For the advanced wing that is likely.
- **Before the symmetrical wing is called validated,** its lift and drag curves are shown against the
  figures of the paper (ADR-055 D7).
- **Only the symmetrical wing was pre-registered as a gate.** The registry scores all three, and that stays so.

## Rules during the runs

- The runs use their own checkout, fixed at one commit of `main`, so merges can go on.
- No host restart while a block runs.
- A run lost to a restart or a network fault is repeated once. A run that fails on its own is not repeated: it
  gets its diagnosis.
- If block A takes more than 69 h, block B waits for the operator.
- The steps from block A to block B run as services of their own, not in a chat session.

## Decisions

| # | Question | Recommendation |
|---|---|---|
| D1 | Study before the registered runs? | **Yes.** Without it, a pass rests on a mesh and time step nobody has tested |
| D2 | Limit for the numerical uncertainty | **8 % of C_L**, a third of the tolerance, as with the foils (5 of 15 %). July's runs already suggest about 5 % for the symmetrical wing, so this is not a blind choice. A limit of 5 % would be a coin toss |
| D3 | The advanced wing in the study? | **Yes.** It costs no extra time side by side, but about half of block A's core-hours. It is the case closest to the limit |
| D4 | The delayed wing in block B? | **Yes, once.** It will probably fail again, but then all three records come from the corrected code. It adds about 4 h |
| D5 | Study runs beside the test? | **Yes.** ADR-055 wants the test "before any long run". The study runs end at t = 99 and never reach the spikes. Waiting for the test would add about 16 h |
| D6 | When? | **As soon as at most one foil run is left, without holding up v0.1.3.** The results go into the Stage-25 handoff |

## What this plan does not answer

- **Whether 2-D is good enough.** The reference is a 3-D robotic wing, and its authors warn against a strict
  comparison.
- **The lift curve of the advanced wing.** It does not follow the paper even where the mean is close. The study
  shows only whether mesh or time step explain that.
- **The mean of the delayed wing.** It would need a statistical rule like the one for the foil at St 0.4, and many
  more cycles.
- **The wing's thickness.** The paper does not give it. We use 12.5 % of the chord.

## How sure the times are

- **Present mesh:** measured, 1.10 h per cycle in July's side-by-side campaign, 0.96 h this week with three runs.
- **Fine mesh:** estimated at 2.8 to 3.7 times that. The range comes from how the solver's iterations grew
  over three July meshes. This is the least certain number here, and the check after one hour replaces it.
- **Beside a foil run:** at most 7 of the host's 16 cores are in use. That mix has not been tried.
