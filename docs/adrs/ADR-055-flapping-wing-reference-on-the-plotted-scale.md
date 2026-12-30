# ADR-055 — The flapping-wing reference is on twice our scale: use the means of the plotted curves

- **Status:** **accepted** — drafted 2026-12-30 on the operator's request, and **accepted by the operator on
  2026-12-30** ("yes, I accept ADR-055 as written"), recorded by the commit that lands this line.
  - **In force on `main`** only once the pull request that changes `mean_coefficients.csv` is merged. Until
    then the gate scores against the old values.
  - **Where two of the notes are:** the crate check requires `docs/vv/stage14-preregistration.md` to stay equal
    to the copy in the crate, and `crates/README.md` is generated. So their notes are separate files:
    `docs/vv/stage14-preregistration-ERRATUM.md` and `crates/ERRATA.md`.
- **Date:** 2026-12-30
- **Deciders:** Operator (Louis Ernesto Schulte Moredo); Claude Code agent (Stage 24)
- **Stage:** 24 (found while diagnosing wave 3; Stage-24 handoff §6a)
- **Supersedes:** none
- **Amends:** the reference values ratified in `docs/vv/stage14-preregistration.md` (not its band,
  gated quantity or kinematics), and the reason that ADR-026 gives for its airfoil demonstration. Neither text
  is edited; a dated note points here.

## Context and problem statement

Three registered cases compare the mean lift of a hovering 2-D wing with the robotic-wing experiment of Wang,
Birch and Dickinson (2004), "WBD": `flapping_wing_wbd2004` (symmetrical rotation), `_advanced` and `_delayed`.
Their reference, `mean_coefficients.csv`, holds the averages printed in the paper's text: 0.86, 0.93 and 0.38.
Stage 14 missed them by 46, 38 and 64 % and closed as a NO-GO.

**Those averages are on another scale than our results.** WBD divide each force by the largest quasi-steady force of
the cycle ("We normalize the computational and experimental forces by the maxima of their corresponding
quasi-steady forces", p. 452). Our code does the same. The curves they plot follow that rule. The averages
they print are twice as large:

| Evidence | Plotted, or computed from the definition | Printed | Ratio |
|---|---|---|---|
| Experiment, Figs 2 to 4: mean lift, three timings | 0.466, 0.432, 0.190 | 0.93, 0.86, 0.38 | 2.00, 1.99, 2.00 |
| Experiment, Figs 2 to 4: mean drag, three timings | 0.639, 0.671, 0.549 | 1.28, 1.34, 1.10 | 2.00, 2.00, 2.00 |
| Quasi-steady lift, from Eq 14 alone (no figure needed) | 0.374, 0.469, 0.374 | 0.75, 0.95, 0.75 | 2.01, 2.02, 2.01 |
| Quasi-steady lift, Fig 7 (its curves peak at exactly 1.00) | 0.374, 0.470, 0.374 | 0.75, 0.95, 0.75 | 2.00, 2.02, 2.00 |
| Bos et al. (2008), own simulation of the symmetrical case, Fig 4: lift, drag | 0.422, 0.741 | 0.84, 1.47 | 1.99, 1.98 |

(Order: advanced, symmetrical, delayed.) WBD's own 2-D averages show it less exactly, 1.8 to 2.1, because their
first cycles differ from the later ones and the paper does not say which cycles it averaged.

**Neither paper explains the factor,** and we found no erratum. It may come from adding the two
half-strokes instead of averaging them. This record does not depend on the reason, only on the scale.

**Our reference file claimed the opposite.** `reference.md` calls the normalization "CONFIRMED — reproduced
exactly", and the module docstring says that it gives the paper's numbers "1:1". Nobody had checked that against
a curve. Drag was a visible warning: it also came out at half the printed value (0.71 against 1.34 and
1.44), although WBD say that 2-D drag follows the experiment closely.

## Decision drivers

- A result and its reference must use the same definition.
- A tolerance is a contract (ADR-005). It does not move here.
- **We already know our own results, and this change favours us.** Pre-registration exists to prevent exactly
  that. So the new values must follow from the publications alone, and this record must state what
  they do to the scores.
- A result counts only with a run behind it (Stage-24 rule).

## Considered options

1. **The means of the plotted experimental curves** (chosen).
2. **Half of the printed averages.**
3. **Keep the printed averages and double our coefficients.**
4. **A 2-D computation as the reference**, WBD's own or Bos et al.
5. **Keep the values, or defer the cases.**

## Decision outcome

Chose **option 1**, with seven clauses.

**D1 — Source.** The experimental curves of WBD Figs 2, 3 and 4 (pp. 453 and 454), averaged over the four plotted cycles.
They are vector graphics, so nothing is traced by eye. `scripts/stage24_digitize_wbd_figs.py` reads them into
`plotted_means.csv`.

**D2 — Values.** All four columns of `mean_coefficients.csv` change to the plotted scale. The scored one is lift,
experiment:

| Timing | old C_L | **new C_L** | half of the printed value |
|---|---|---|---|
| symmetrical | 0.86 | **0.432** | 0.430 |
| advanced | 0.93 | **0.466** | 0.465 |
| delayed | 0.38 | **0.190** | 0.190 |

`u95_input` stays at 5 %, for the scatter of the experiment. The reading adds less than 1 %.

**D3 — The band stays 25 %, and so does everything else that was pre-registered.** The band was derived from
WBD's own gap between 2-D and experiment (0.82 against 0.86). That is a ratio, so the scale does not affect it.

**D4 — Recorded runs keep their status.** The three wave-3 runs and `data/vv/stage14_flapping_nogo.json` stay
as they are, and nothing is re-scored. A new verdict needs a new run on `main`, under an approved
compute plan.

**D5 — No new run before two defects of ours are fixed**, each with a test:

1. `flapping_motion_table` writes time with 8 significant digits. From t = 100 on this is the likely cause of
   the force spikes that make all three runs "not converged". A short run across t = 100 must confirm it
   before any long run.
2. `_load_flapping` averages samples instead of time. For the symmetrical wing it would report 0.54
   instead of 0.47. That would score +26 % against the new value, a fail for the wrong reason.

**D6 — Stage 14's root cause is withdrawn.** "Overset wake-capture dissipation" explained a gap that is mostly
the factor of two. ADR-026 gives this NO-GO as its reason to demonstrate the optimizer on an airfoil. That
decision stands, and the deferred rigid-flapping optimization does not reopen by itself.

**D7 — A pass on the mean is not a validation.** Before any of these cases is called validated it needs a grid
and time-step study, and its lift and drag curves must be shown against the figures. The advanced
case shows why (below).

### What this does to the scores

Stated before acceptance, because it favours us. These are comparisons with July's recorded means, which this week's
runs repeat cycle by cycle. They are not results:

| Case | C_L, July | error, old reference | deviation, new reference | inside 25 %? |
|---|---|---|---|---|
| symmetrical | 0.467 | 45.7 % | +8 % | yes |
| advanced | 0.577 | 38.0 % | +24 % | just inside, but see below |
| delayed | 0.137 | 63.9 % | -28 % | no |

- **Symmetrical:** the curves agree too, with no fitted factor. Correlation is 0.94 with either 2-D simulation for lift,
  and 0.97 (WBD) and 0.99 (Bos) for drag. The factor that would best match our drag to that of Bos is 0.98. If our
  scale were wrong by two, it would be near 2 or 0.5.
- **Advanced:** the mean is close, but the curve is not. Our lift falls to zero where the experiment holds a plateau, and
  its peak is higher and later (correlation 0.65 with the experiment, 0.22 with WBD's 2-D). So a pass
  there could be right for the wrong reason.
- **Delayed:** our lift has not settled. July's window gives -28 %, later cycles lie further off. WBD's own 2-D
  computation misses this case by half as well.

### How the reading was checked

- **Repeatable:** the script rewrites the same file on every run (`--check`). The drawn tick marks fit a straight
  axis within 0.001.
- **Two readings of one curve:** Bos et al. redraw WBD's 2-D curve. Its mean there is 0.417 for lift and 0.708
  for drag. The last two cycles of WBD Fig 3 give 0.410 and 0.713.
- **One figure does not fit and is not used.** WBD Fig 5 is captioned "advanced rotation", but its experimental curves for
  A0/c = 2.8 have the means of the symmetrical case in Fig 3 (0.428 and 0.680, last two cycles). The caption
  or the panel is probably wrong.

### Consequences

- **Positive:** the cases are compared on one scale. A false physical conclusion leaves the record.
- **Negative:** the published release notes and Zenodo records of v0.1.0 to v0.1.2 state the 45.7 % miss, and the immutable
  crate `stage14-rigid-flapping-wbd2004` contains it. Both can only be corrected beside the original.
- **Neutral:**
  - The advanced > symmetrical > delayed ordering does not depend on the scale and stands.
  - The registry scores all three timings, but only the symmetrical one was pre-registered as a gate. This
    record does not change that. Taking the other two out would also favour us and needs its own decision.
  - WBD warn that 2-D and 3-D coefficients should, "strictly speaking", not be compared with each other. That limit
    of the case is unchanged.

### Work after acceptance

1. Dated notes in `reference.md`, the pre-registration, ADR-024, ADR-026, the Stage 14 handoff and the CHANGELOG, beside the
   crate, and in the next release notes.
2. One pull request (it touches `aero/**`, so it needs a FULL run): the values, the docstrings, the three
   numbers pinned in `tests/stage_14/test_flapping_registry.py`, a unit test that derives them from
   `plotted_means.csv`, and the two fixes of D5.
3. The short run across t = 100, then the three cases and the grid study, in a compute plan of their own.

## Pros and cons of considered options

### Option 1 — the means of the plotted curves (chosen)

- Good: the source uses the definition that the paper states and that we implement. No assumed factor.
- Bad: read from a figure, although from its vector data.

### Option 2 — half of the printed averages

- Good: simple, and within 1 % of option 1.
- Bad: it needs a factor that the paper does not explain. Used as a check.

### Option 3 — double our coefficients

- Good: `mean_coefficients.csv` stays as printed, and the scores are the same as with option 2.
- Bad: it puts an unexplained factor into our code, and our curves would no longer match the paper's figures.

### Option 4 — a 2-D computation as the reference

- Good: like with like, and Bos et al. confirm WBD's 2-D result.
- Bad: it drops the comparison with an experiment, which the pre-registration requires, and it picks a new anchor
  after seeing the results. Useful as a second, unscored comparison.

### Option 5 — keep the values, or defer the cases

- Good: no work.
- Bad: keeping them scores the solver against numbers on another scale. Deferring hides three cases that have a sound
  reference.

## Links

- Diagnosis: `docs/handoffs/STAGE-24-foundation-run-the-registry-DONE-2026-12-26.md` §6a (wave 3)
- Reference: `data/references/flapping/wbd2004_2d_ellipse/{reference.md,plotted_means.csv}`
- Related ADRs: ADR-005 (tolerances), ADR-024 (overset motion), ADR-026 (airfoil demonstration), ADR-054 (the same kind
  of error in the plunging-foil reference)
- External:
  - Z. J. Wang, J. M. Birch, M. H. Dickinson (2004), J Exp Biol 207:449-460, <https://doi.org/10.1242/jeb.00739>
  - F. M. Bos, D. Lentink, B. W. van Oudheusden, H. Bijl (2008), J Fluid Mech 594:341-368, §2.3 and Fig 4,
    <https://doi.org/10.1017/S0022112007009172>
