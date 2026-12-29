# ADR-054 — The plunging-foil thrust reference was read from the wrong axis: replace it with thesis Fig 6.7

- **Status:** **accepted** — drafted 2026-12-29 on the operator's request, and **accepted by the operator
  on 2026-12-29** ("yes, I accept ADR-054 as written"), recorded by the commit that lands this line.
  - **In force on `main`** only once the pull request that changes `thrust.csv` is merged. Until then
    the gate scores against the old values.
  - **Note 2026-12-29:** the cycle count in D5 ("about 62") was an estimate and is too low. The approved
    [compute plan](../operator/plunging-foil-compute-plan.md) uses 100 counted cycles. The 5 % rule is unchanged.
- **Date:** 2026-12-29
- **Deciders:** Operator (Louis Ernesto Schulte Moredo); Claude Code agent (Stage 24)
- **Stage:** 24 (found while diagnosing wave 2; Stage-24 handoff §6a)
- **Supersedes:** none
- **Amends:** ADR-022, its root cause and its cut of the grid study. ADR-022's text is
  not edited; a dated note under its Status line points here.

## Context and problem statement

Five registered cases compare the mean thrust of a rigid plunging NACA 0012 (Re 10 000, h = a/c = 0.175)
with Heathcote's experiment: `plunging_airfoil_hg2007` (St 0.4), `_st02`, `_st02_lm`, `_st03` and
`_st03_lm`. Their reference, `data/references/unsteady/plunging_airfoil_hg2007/thrust.csv`, gives
C_T = 0.20, 0.22 and 0.30 at St 0.2, 0.3 and 0.4. All five fail their 15 % band, by 28 to 217 %.

**The reference is wrong.** Stage 12 read it from Fig 2.9 of the thesis (p. 56) as thrust against
Strouhal number. The figure and its text say something else:

- The abscissa is labelled "Reduced Frequency, k_G".
- §2.2.3 describes the series as "constant Strouhal number data", with "the Strouhal number, St=0.19, and
  Reynolds number, Re=20,000, are the same in each case".
- The St values quoted in `reference.md` (0.17 to 0.33) are what k_G = 1.5 to 3 gives at a fixed
  h = 0.175 (St = 2 k_G h/π), so the axis was probably converted that way.

**The thesis itself rules the conversion out.** It would put the last measured point of Fig 2.9
(k_G 2.4, C_T 0.223) at St 0.267. Fig 6.7 shows C_T = 0.345 there, for the same airfoil at the same
Re 20 000. (§2.1.4 says that the plunge amplitude was fixed, which does not fit a constant St. The thesis
does not explain this for Fig 2.9. The conflict with Fig 6.7 holds either way.)

**The file also contradicted itself.** It gave C_T = 0.20 at St 0.2 and quoted the change from drag to thrust
at St 0.17. That crossover belongs to the teardrop foil of chapter 5.

This is the second wrong reading of this reference. Stage 11 had 0.04, 0.11 and 0.21, and suspected the
reference. Stage 12 replaced the values, and ADR-022 then explained the remaining gap with physics.

## Decision drivers

- A reference must describe the case: same airfoil, amplitude, Reynolds number and flow dimension.
- A tolerance is a contract (ADR-005). It does not move here, in either direction.
- **We already know our own results.** The new values must follow from the figure alone, and this record
  must say what they do to the scores (below).
- A result counts only with a run behind it (Stage-24 rule: no case becomes `pass` without a passing run).

## Considered options

1. **Fig 6.7, series "2D, Inflexible, Re=10,000"** (chosen).
2. **The one clean point of Fig 2.9:** at k_G = 1.71 both readings give St 0.19 at h = 0.175; C_T = 0.177,
   Re 20 000.
3. **Fig 5.6a**, already digitized for Stage 20.
4. **Fig 6.7, with the cases moved to measured Strouhal numbers**, so that nothing is interpolated.
5. **Keep the values, or defer the cases.**

## Decision outcome

Chose **option 1**, with six clauses.

**D1 — Source.** Fig 6.7 (p. 154), series "2D, Inflexible, Re=10,000". §6.3.7 describes the model: NACA 0012,
400 mm span, "with end plates at both ends". It matches the case in airfoil, amplitude (17.5 mm on a
100 mm chord), Reynolds number and flow dimension.

**D2 — Values.** Read by `scripts/stage24_digitize_hg_fig67.py` into `fig67_digitization.csv`. Interpolation is
linear in C_T, the rule that Stage 20 fixed for this thesis (`scripts/stage20_acquire_hg_reference.py`).

| St | old C_T | **new C_T** | `u95_input` | bracketing markers (St, C_T) |
|---|---|---|---|---|
| 0.2 | 0.20 | **0.168** | 11 % | (0.170, 0.102) and (0.247, 0.273), both partly hidden |
| 0.3 | 0.22 | **0.424** | 6 % | (0.286, 0.359), partly hidden, and (0.328, 0.551) |
| 0.4 | 0.30 | **0.856** | 5 % | (0.371, 0.720) and (0.420, 0.948) |

`u95_input` combines the reading, the axis, the Strouhal reading and the choice of interpolation with the 5 %
of the strain gauge (thesis §2.2.2). St 0.2 is the weak one: the thesis has a marker near St 0.21, but
other markers hide it.

**D3 — The tolerance stays 15 %.** `u95_input` is reported and never added to the band.

**D4 — Recorded runs keep their status.** The five wave-2 runs stay `fail`, with the errors they logged, and
the four `data/vv/stage13_reportable_plunging_*` records stay as they are. A verdict against the new
values needs a new run on `main`, under an approved compute plan.

**D5 — No verdict at St 0.4 from an average that is too short.** That run never becomes periodic: thrust per
cycle varies from 0.73 to 1.36, so its mean is known to about ± 9 % (95 %). The case must average until that
is at most 5 % of the mean. That takes about 62 cycles instead of 22, roughly 28 h on one core.

**D6 — ADR-022's root cause is withdrawn, and the grid study returns.** ADR-022 blamed "2-D against 3-D" for a
slope "far too steep" against a "nearly flat" experiment. The measured 2-D curve is as steep as ours, and the
experiment was 2-D. ADR-022 also cut the grid study because the case was a NO-GO "regardless of
discretization". A grid and time-step study is owed before any of these cases is called validated. So far
there is one two-mesh comparison, from Stage 11 (0.91 against 0.96 at St 0.4).

### What this does to the scores

Stated before acceptance, because it favours us. These are comparisons with the wave-2 runs, not results:

| Case | C_T | error, old reference | deviation, new reference | inside 15 %? |
|---|---|---|---|---|
| `_st02` | 0.130 | 35.2 % | -22.8 % | no |
| `_st02_lm` | 0.144 | 27.8 % | -14.1 % | just inside |
| `_st03` | 0.348 | 58.2 % | -17.9 % | no |
| `_st03_lm` | 0.365 | 66.1 % | -13.8 % | just inside |
| base (St 0.4) | 0.950 | 216.8 % | +11.0 % | inside, but see D5 |

- Interpolating C_T/St² instead moves these by 7 points at most and no case across the limit.
- The errors shrink but do not vanish. All four runs at St 0.2 and 0.3 are 14 to 23 % low, a systematic gap
  that needs its own explanation.
- Efficiency, recomputed from the same runs, agrees with Fig 2.10 at St 0.3 (0.14 and 0.14). It does not at
  St 0.4 (0.17 against about 0.11), so the thrust there may be close for the wrong reason.

### How the reading was checked

- **The right document:** the page images of the download match the digests that Stage 20 recorded for
  pages 143, 144, 147 and 152.
- **Repeatable:** the script rewrites the same file on every run (`--check`), and the three grey thresholds agree
  within 0.002 on every fully visible marker.
- **Test points:** the St of the Re 10 000 markers agree with those of Fig 2.10 within 0.002, wherever both
  are visible (St 0.247 to 0.42). Fig 2.10 shows no point at St 0.170; that marker is identified by its
  open fill.
- **Another figure:** at St 0.19, C_T/St² from the Re 20 000 markers of Fig 6.7 gives C_T ≈ 0.17. The clean point
  of Fig 2.9 is 0.177.

### Consequences

- **Positive:** the cases are compared with the experiment they simulate. A false physical conclusion
  leaves the record, and with it a reason not to study the grid.
- **Negative:** all five cases need new runs (45 core-hours, 10.4 h side by side, plus the longer St 0.4 run)
  before the gate can change.
- **Neutral:**
  - `config_hash` hashes the case, not its reference, and no tag names the reference. A run logged before
    the change looks the same as one after it, except for its date and commit.
  - ADR-039 cites ADR-022's -28 %/+58 % as one reason for its 25 % bands. Its own reference comes from
    chapter 5 and is not affected. Stage 20 stays closed and no band of it moves.
  - No committed crate contains these cases.

### Work after acceptance

1. One pull request (it touches `aero/**`, so it needs a FULL run): the new `thrust.csv`, the table in
   `reference.md`, the case docstring, the two values pinned in `tests/stage_13/test_plunging_reanchor.py`,
   and a unit test that derives `thrust.csv` from `fig67_digitization.csv`.
2. The new runs and the grid study, in the compute plan of Stage 25 or 26.
3. A check of every other digitized reference against its figure, axis labels first.

## Pros and cons of considered options

### Option 1 — Fig 6.7 (chosen)

- Good: the same airfoil, amplitude, Reynolds number and flow dimension as the case; against St; measured
  up to St 0.71, so St 0.4 is no longer an extrapolation.
- Bad: at St 0.2 and 0.3 some markers are partly hidden, and the values are interpolated.

### Option 2 — the clean point of Fig 2.9

- Good: nothing is hidden or converted.
- Bad: one point, at a Strouhal number that no case uses, and at twice the Reynolds number. Used as a check.

### Option 3 — Fig 5.6a

- Good: already digitized and cross-checked.
- Bad: another airfoil (teardrop with a steel plate) at another amplitude (h = 0.194).

### Option 4 — move the cases to measured Strouhal numbers

- Good: no interpolation, and the runs are needed anyway.
- Bad: it picks new operating points after seeing the results, and it breaks the comparison with every
  earlier run. The interpolation error it removes is at most 7 % (St 0.2) and changes no outcome.

### Option 5 — keep the values, or defer the cases

- Good: no work.
- Bad: keeping them scores the solver against numbers we know to be wrong. Deferring hides five cases that
  have a sound reference.

## Links

- Diagnosis: `docs/handoffs/STAGE-24-foundation-run-the-registry-DONE-2026-12-26.md` §6a
- Reference: `data/references/unsteady/plunging_airfoil_hg2007/{reference.md,fig67_digitization.csv}`
- Related ADRs: ADR-005 (tolerances), ADR-022 (amended), ADR-039 (Stage-20 bands, unchanged)
- External: S. Heathcote, PhD thesis, University of Bath, Figs 2.9, 2.10 and 6.7, §2.2.3 and §6.3.7:
  <https://purehost.bath.ac.uk/ws/files/188126105/Samuel_Francis_Heathcote_thesis.pdf>
