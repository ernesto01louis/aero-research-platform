# Compute plan for the plunging-foil runs (APPROVED 2026-12-29)

**Approved by the operator on 2026-12-29 as written, with every recommendation (D1 to D5),** before any run
("yes, I approve the foil compute plan as written"). Each merge keeps its own approval. The plan covers the "new runs and the grid study"
that [ADR-054](../adrs/ADR-054-plunging-foil-reference-from-fig-6-7.md) asks for. Results will go into the
stage handoff, not into this file.

## Summary

- **Two blocks, about 52 to 70 hours of machine time in total.** Block A is a grid and time-step study
  (about 19 to 25 h). Block B holds the five registered cases (33 to 44 h).
- **About 155 to 165 core-hours, cluster CPU only, no cloud cost,** about 1 GB of new files.
- **Block B starts only if block A shows that the present mesh is good enough** (rule below, fixed now).
- **Expected result: two passes, two fails, one open.** Both expected passes would clear the 15 % limit by
  about one point, so neither would count as validated.
- **Three merges must come first,** each with its own approval.

## What the existing runs show

Read on 2026-12-29 from the recorded run directories. Nothing was launched.

1. **Repeating a case gives the same number, to the last digit.** All 52 complete runs of the St 0.4 case
   with the present settings are identical. So do the July and December runs of the other
   four. Repeats at St 0.2 and 0.3 therefore add a valid record, but no new knowledge.
2. **Only the grid study can explain the gap.** The four runs at St 0.2 and 0.3 are 14 to 23 % low and
   perfectly settled. Whether the mesh causes that has never been tested.
3. **Settled cases need 12 cycles, not 23.** The mean over cycles 9 to 12 is within 0.2 % of the mean over the
   last 8. This halves the cost of the study.
4. **62 cycles are too few at St 0.4.** ADR-054 estimated that number. Counting the uncertainty of the scatter
   itself, 62 cycles meet the 5 % rule with a chance of only about 44 %. With 100 cycles it is about 87 %.
5. **The existing `--mesh-sweep` option does not test what matters.** It changes the number of cells but keeps
   the cells at the wall, the leading edge and the trailing edge at their size.
6. **The present mesh is already in hand.** The four wave-2 runs serve as the middle mesh of the study.

## Before the first run

| Merge | Content |
|---|---|
| 1 | `stage-24-wave-results`: wave results, ADR-054, this plan (documents only) |
| 2 | `stage-24-foil-reference`: the new reference values and the 5 % rule for the mean (FULL CI run) |
| 3 | A new pull request for this plan (FULL CI run), described below |

The third pull request contains:

- **True refinement:** all cell sizes scale together, including those at the wall and the two edges. A test
  shows that the files of the present mesh do not change. The spec gains entries, so `config_hash` moves
  for all five cases.
- **A small script for single study runs.** They are logged with full provenance under the tag
  `<case>-sweep`, which the gate ignores. No study run can become a verdict.
- **The St 0.4 case runs 103 cycles instead of 23** (100 counted, end time 90.125 instead of 20).

## Block A: grid and time-step study, about 19 to 25 h

On `aero-dev`, five single-core solves side by side, 12 cycles each. Limit per run: 48 h (36 h until
2026-12-31, see "Changed on 2026-12-31" below).

| Mesh | Cells | Wall cell (chords) | Cost per run |
|---|---|---|---|
| coarse | 18 800 | 0.0030 | 1.1 to 1.6 h |
| present | 42 000 | 0.0020 | none: wave 2 |
| fine | 94 500 | 0.0013 | 13.0 to 18.5 h |

| Lane | Runs, in this order | Time |
|---|---|---|
| 1 | St 0.2 transition model, fine | 18.5 h |
| 2 | St 0.2 laminar, coarse then fine | 18.2 h |
| 3 | transition model: St 0.2 coarse, St 0.3 coarse, St 0.3 fine | 17.9 h |
| 4 | St 0.3 laminar, coarse then fine | 14.1 h |
| 5 | half the time step on the present mesh, laminar: St 0.3, then St 0.2 | 17.6 h |

- The time step follows the cell size, so the three meshes refine space and time together. Lane 5 shows how
  much of the difference comes from the time step alone.
- **Known risk:** in Stage 13 a much finer wall mesh (0.0005) crashed at the start. The fine mesh here is far
  from that. All first runs are checked after one hour.

### Changed on 2026-12-31, while block A runs: 48 h per run instead of 36 h

The operator raised the limit, first for one run ("yes, let that foil run go up to 48 hours"), then for the others
("I'm fine with them having a higher limit"). The limit only stops a solve that hangs. It enters no result, so the
meshes, the 12 cycles and the rule for block B stay as approved.

**Why the fine runs take longer than planned:** the plan assumed 1.5 times the steps of the present mesh. The time step
shrinks with the square of the cell size here, so it is about 2.3 times.

| Fine run | Planned | Projected on 2026-12-31, 09:33 UTC | Limit in force |
|---|---|---|---|
| St 0.2, transition model | 18.5 h | 37.4 h | 48 h, since 09:27 UTC |
| St 0.2, laminar | 16.7 h | 33.7 h | 48 h, since 09:34 UTC |
| St 0.3, transition model | 15.1 h | 29.9 h | 36 h, enough |
| St 0.3, laminar | 13.0 h | 27.1 h | 36 h, enough |

- **No solve was interrupted or restarted.** For the two St 0.2 runs, only the local process that waits for the solve was
  replaced. The new one first checked that the case files, the launch command and the container check at launch are
  those of the study point.
- **Both records and both MLflow runs carry a note** about the changed limit (`foil_study_time_limit_note`).
- **Block A therefore takes about 38 h, not 19 to 25 h.** That is over 30 h, so block B waits for the operator in any
  case.

### The rule for block B, fixed before any run

The **numerical uncertainty** of the present mesh is computed for each of the four cases from its three
meshes, with the grid convergence index (ASME V&V 20, safety factor 1.25). If the three values do not
converge steadily, or the observed order is outside 1 to 2, it is three times the largest difference between
two meshes.

- **At most 5 % of C_T in all four cases:** the present mesh stays, and block B starts.
- **More than 5 % in any case:** block B does not start. The operator gets the results and a new estimate.
  On the fine mesh the four cases need about 120 core-hours (35 h side by side), and St 0.4 needs 5 to 6 days.

The rule uses only our own results, never the distance to the experiment. A mesh cannot be chosen because it
fits better.

## Block B: the registered cases, 33 to 44 h

Through `aero vv run --case <name>`, all five side by side on `aero-dev`, each followed by
`scripts/provenance_readback.py --mirror`.

| Case | Time | Limit | Expected result (limit 15 %) |
|---|---|---|---|
| `plunging_airfoil_hg2007_st02` | 9.4 h | 16 h | fail, 22.8 % low |
| `plunging_airfoil_hg2007_st02_lm` | 10.4 h | 16 h | pass, 14.1 % low |
| `plunging_airfoil_hg2007_st03` | 7.3 h | 16 h | fail, 17.9 % low |
| `plunging_airfoil_hg2007_st03_lm` | 8.5 h | 16 h | pass, 13.8 % low |
| `plunging_airfoil_hg2007` (St 0.4) | 33 to 44 h | 72 h | open |

- **St 0.4 is open.** The mean so far is 0.950, known to ± 0.087. The reference is 0.856, so the band ends at
  0.984. There is also a chance of about 13 % that 100 cycles still miss the 5 % rule.
- **The number of cycles is fixed at 100.** The run is not stopped early and not extended after a look at the
  result. If it misses the 5 % rule, it is logged as not converged and goes back to the operator.
- **What a pass means:** the 15 % contract is met, and the gate counts it. It is reported together with the
  numerical uncertainty and the 5 to 11 % uncertainty of the reference. If these could carry the case across
  the limit, the record says "pass, not validated".

## Rules during the runs

- **The runs use their own checkout, fixed at one commit of `main`.** Until now they used the main working
  copy, so no pull request could be merged during a wave. The provenance terms were computed from a
  separate checkout as a test, without a run, and that works.
- No host restart while a block runs.
- A run lost to a restart or a network fault is repeated once. A run that fails on its own is not repeated: it
  gets its diagnosis.
- If block A takes more than 30 h, block B waits for the operator.

## Decisions

| # | Question | Recommendation |
|---|---|---|
| D1 | Grid study before the registered runs? | **Yes.** The registered runs alone would repeat known numbers and produce two narrow passes on an untested mesh |
| D2 | Limit for the numerical uncertainty | **5 % of C_T**, a third of the tolerance |
| D3 | Cycles at St 0.4 | **100**, not the 62 estimated in ADR-054. Its 5 % rule does not change |
| D4 | Merges into `main` during these runs? | **Yes**, because of the separate checkout |
| D5 | When? | **After the wings and the three merges, without holding up v0.1.3.** The results go into the Stage-25 handoff |

## What this plan does not answer

- **The mesh at St 0.4.** That flow never repeats itself, so every extra mesh needs its own 100 cycles. A pass at
  St 0.4 therefore cannot count as validated.
- **Other causes of the gap:** distance to the outer boundary, second-order time stepping and
  three-dimensional flow. They come next if the mesh does not explain it.
- **Efficiency.** It is computed in every run and reported, but it has no digitized reference and is not
  scored.

## How sure the times are

- They use the pace of wave 2, with five solves side by side. St 0.4 alone runs about a quarter faster, hence the
  range.
- The fine mesh is estimated at 3.4 times the cost (2.25 times the cells, 1.5 times the steps). Only one old
  pair of runs supports the assumption that time per step grows with the cell count. **Wrong on the steps:** they grow
  2.3 times, not 1.5 times (see "Changed on 2026-12-31").
- Solving one case on several cores is possible since Stage 19, but the single-solver path does not
  support it. Stage 20 measured only 2.2 times the speed on 6 cores, so side-by-side runs use the machine
  better.
