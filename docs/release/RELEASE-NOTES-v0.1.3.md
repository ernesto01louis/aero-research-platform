# aero-research-platform v0.1.3

The third foundation release of ADR-051 (Stage 24, "run the registry"). Every validation case the platform can run has now
run once under the provenance rules of v0.1.2: **7 pass, 12 fail.** Each failure carries a first diagnosis. No tolerance
moved, no case became `pass` without a passing run, and no recorded run was edited.

## 1. What this release is

Until now the validation table mixed old runs, missing runs and runs from unmerged branches. It is now one consistent
measurement: 19 cases, each started through `aero vv run`, each read back from git and the database afterwards.

| Result | Cases |
|---|---|
| **Pass (7)** | laminar flat plate (Blasius), laminar NACA 0012, cylinder shedding at Re 100, oscillating cylinder (lock-in), T3A transition, Turek-Hron CFD2, Turek-Hron FSI3 (fluid-structure coupling) |
| **Fail (12)** | the three turbulent NASA cases, Turek-Hron CFD3, five plunging foils, three flapping wings |

- **What counts as evidence is stricter.** `aero vv report --latest` counts a run only if its commit is on `main` and it carries
  both provenance schemes of v0.1.2. `--no-require-v1` shows older runs as well. An independent script agrees with the report for all 25
  registered cases.
- **A failed solve is now a record.** A solve that crashes, times out or does not settle is logged as `fail`, with its reason and
  without a value. Before, it left no trace.
- **Long cases** can run through `aero vv run` with `--timeout-hours`.

## 2. Corrections to earlier releases

**Two references were read wrongly, by us.** Our simulation results were known before the corrections, and both corrections
favour us. The decision records say so openly. The verdicts stay `fail` until new runs replace them.

- **Rigid flapping wing (ADR-055).** v0.1.0 to v0.1.2 report that the gated symmetrical mean lift misses the experiment by 45.7 %
  against a pre-registered ±25 % band, a documented NO-GO; the band was not relaxed, and it is not relaxed now. The
  averages we compared with are printed in the paper at twice the scale of its own plotted curves. On equal scale the same
  results are 8 % high (symmetrical), 24 % high (advanced) and 28 % low (delayed).
  - Those releases call overset wake-capture dissipation the leading hypothesis for the miss. **That hypothesis is withdrawn.**
  - The new comparison is not a new verdict. The runs of this release did not settle, so all three wings are `fail`
    without a value. The likely cause is a rounded motion table, which is fixed. New runs under an approved plan will show it.
- **Plunging foil (ADR-054).** The thrust reference was read from a figure with another horizontal axis. It is replaced by the
  right one, from the same thesis. Our thrust is 14 to 23 % below it at Strouhal numbers 0.2 and 0.3, and 11 % above it at 0.4.

**One case was set up wrongly.** Turbulent NACA 0012 (ADR-017): NASA's reference airfoil has a sharp trailing edge; our case has a blunt one. So the case could not have
  matched its reference. The stated reason for its divergence, a shedding wake, has no support.

The crates of v0.1.0 are immutable and keep their text. `crates/ERRATA.md` carries the wing's correction.

## 3. What v0.1.3 does and does not claim

**The optimizer has never been run on a flapping-wing case, and v0.1.0 makes no flapping-wing
optimization claim.** v0.1.3 makes none either.

- **Stage 14, rigid flapping wing.** The rotation-timing ordering is reproduced, as a pre-registered, non-gated diagnostic. The
  size of the miss is corrected in section 2.
- **Stages 15–17, airfoil optimization.** Unchanged. The best tier is *validated*. Stage 16 is a one-gate NO-GO; Stage 17's
  pre-registered speed-up is a degenerate NO-GO.
- **The mission's publication bar is not met.** The three turbulent NASA cases fail. The cause is shown for the flat plate, which ran at
  half the Reynolds number, and known in part for the other two. Stage 25 takes them on.
- **Some passes are narrow.** T3A transition passes with 18.4 % against 20 % and 24.4 % against 25 %.

## 4. Install

Install from a clone with [uv](https://docs.astral.sh/uv/): `uv sync`, plus `--extra <name>` per
extra. The PyPI name `aero` belongs to an unrelated project and is not this platform.

## 5. Known issues

- **The V&V gate for the OpenFOAM stack is RED:** 7 pass, 12 fail, 2 deferred.
- **Mesh studies of the plunging foils and the flapping wings are under way.** Their results are not part of this release.
- **The Stage-17 surrogate certificate expires 2027-01-20.** After that date the platform refuses to use that surrogate; the
  published result stays readable. A renewal is not planned before the optimizer stage.
- **A steady solve that stops at its iteration limit is scored like a converged one.** This affects the 2D bump.
- **New runs can't be exported as result crates yet.** Crate format v1 describes the old provenance; a second format version
  needs its own ADR.
- **Refused until ported:** RunPod solver runs, `aero surrogate train` and 19 historical stage drivers.
- **Two locked packages carry advisories with no fixed release:** orjson 3.13.0 and pillow 13.0.0. A third, diskcache, is waived
  until a review on 2027-01-31.

## 6. Citation

Zenodo concept DOI: [10.5281/zenodo.20292712](https://doi.org/10.5281/zenodo.20292712). A version
DOI is minted only if a GitHub Release is published for this tag, which is the operator's choice.
See `CITATION.cff`.
