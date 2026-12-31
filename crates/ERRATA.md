# Errata to the committed crates

Crates are immutable (CONSTITUTION Invariant 13), so corrections stand here and never inside a crate.

## `stage14-rigid-flapping-wbd2004` (2026-12-30, ADR-055)

The crate records a NO-GO and claims nothing. Its verdict is what was recorded in July 2026 and stays. Two things in it are
wrong:

- **The size of the miss.** 45.7 % (symmetrical), 38 % (advanced) and 64 % (delayed) compare our lift with averages that
  Wang, Birch and Dickinson (2004) print at twice the scale of their own plotted curves. Our coefficients are on the
  plotted scale. Against the means of the plotted curves the same values are 8 % high, 24 % high and 28 % low. That is a
  comparison, not a new verdict: a verdict needs a new run.
- **The root cause.** `root_cause` names "overset wake-capture dissipation", and one limitation calls it the leading
  hypothesis. It is withdrawn: it explained a gap that is mostly the factor of two.

The same two statements are in the release notes and Zenodo records of v0.1.0, v0.1.1 and v0.1.2. The evidence is in
`docs/adrs/ADR-055-flapping-wing-reference-on-the-plotted-scale.md`.
