# Erratum to the Stage 14 pre-registration (2026-12-30, ADR-055)

`stage14-preregistration.md` is evidence in the immutable crate `stage14-rigid-flapping-wbd2004`, and a test requires the
two copies to be equal. So its text stays as it was ratified on 2026-07-09, and this note stands beside it.

**What is wrong there:** the reference value 0.86, the diagnostic values 0.93 and 0.38 (lift), 1.34 and 1.44 (drag), and the
statement that our normalization reproduces "the paper's reported numbers 1:1". It reproduces the paper's plotted curves. The
averages printed in the text are twice as large.

| Timing | printed C_L (experiment) | mean of the plotted curve, in force with ADR-055 |
|---|---|---|
| symmetrical (gated) | 0.86 | **0.432** |
| advanced | 0.93 | **0.466** |
| delayed | 0.38 | **0.190** |

**What does not change:** the 25 % band, the gated quantity, the kinematics and the diagnostics. The band was derived from the
ratio of the paper's own 2-D result to the experiment, which does not depend on the scale.

**Read this with it:** the values were corrected after our own results were known, and the correction favours us. ADR-055
states that and shows that the new values follow from the publications alone. Recorded runs keep their status.
