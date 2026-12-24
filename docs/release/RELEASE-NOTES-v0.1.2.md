# aero-research-platform v0.1.2

The second foundation release of ADR-051 (Stage 23, "provenance you can trust"). It changes what a
recorded run **proves** about its inputs and its container. No tolerance moved, no case became `pass`
without a passing run, and no recorded run, record or crate was relabelled.

## 1. What this release is

Every number the platform records carries four identifiers: the code, the input data, the container
and the configuration. Two of them did not mean what they should. Since this release they do.

| Term | Before v0.1.2 | Since v0.1.2 |
|---|---|---|
| `dvc_input_hash` | a digest of the whole repository's sync state with its storage server | the content address of exactly the input files the case declares, recomputable from git alone (`declared-dvc-pointers-md5/v1`, ADR-052) |
| `container_sif_sha256` | looked up by file name; the container was never opened | the container is hashed on the solve host before **every** launch, and one that does not match never starts (`sif-sha256-verified-at-launch/v1`, ADR-053) |

- **Each run names the meaning of its own identifiers** in tags, so old and new runs can't be confused.
  A run without those tags was recorded before this release and keeps the old meanings.
- **CONSTITUTION Invariant 3 is amended** to the new input definition.
- **`scripts/provenance_readback.py`** recomputes a run's identifiers from git without importing the
  platform.

**Where the change starts on `main`:** the container term at `07937a4` (#80), the input term at
`3b02461` (#81). `6cfa401` (#79) introduced the tags with the old meanings.

## 2. The proof

- **On the cluster:** `turek_hron_cfd2` passed on `3b02461` (drag error 0.385 %, lift error 0.243 %)
  and was read back with every check passing. The laminar flat plate was run on `08b512c` as the
  reference for the hosted check: mid-plate skin friction 0.0030119608.
- **On a machine that is not ours** (ADR-050): `hosted-repro.yml` runs the same flat plate with the
  same container on a clean GitHub-hosted runner, and requires agreement within 1 %.
  **Result:** 0.0030119608, equal in all 8 significant digits the solver writes, on `main` at `6f0d30f`
  ([run 51611603650](https://github.com/ernesto01louis/aero-research-platform/actions/runs/51611603650); record sha256 `f2be9929f02490c4723feb4edddbc812f2014bfac36350d6e2646c5b862e4210`).
- **Anyone can repeat it.** The container is public:
  [`ernesto01louis/aero-containers`](https://github.com/ernesto01louis/aero-containers), release
  `sif-openfoam-esi-c9d7f329`.

The hosted run checks that the number reproduces. It is not a new validation result.

## 3. What v0.1.2 does and does not claim

**The optimizer has never been run on a flapping-wing case, and v0.1.0 makes no flapping-wing
optimization claim.** v0.1.2 makes none either. Everything v0.1.0 reported stands unchanged,
including its limits:

- **Stage 14, rigid flapping wing vs. Wang–Birch–Dickinson (2004).** The rotation-timing ordering
  is reproduced, as a pre-registered, non-gated diagnostic. The gated symmetrical mean lift misses
  the experiment by 45.7 % against a pre-registered ±25 % band, a documented NO-GO; the band was
  not relaxed. Overset wake-capture dissipation is the leading hypothesis, untested so far; Stage
  26 of ADR-051 tests it.
- **Stages 15–17, airfoil optimization.** The best tier is *validated*. Stage 16 is a one-gate
  NO-GO; Stage 17's pre-registered speed-up is a degenerate NO-GO.
- **The mission's publication bar is not met.** The turbulent NASA TMR cases still fail or have no
  run, and no CFD-verified optimization delta on a flapping case exists.

**Erratum.** Four of the five committed crates, `SECURITY.md` and ADR-004 said the old
`dvc_input_hash` "shows the inputs were in sync with the remote at run time". The record does not
support that: every committed value is the digest of a non-empty status. The crates are immutable and
keep their text; `SECURITY.md` and ADR-052 carry the correction.

## 4. Install

Install from a clone with [uv](https://docs.astral.sh/uv/): `uv sync`, plus `--extra <name>` per
extra. The PyPI name `aero` belongs to an unrelated project and is not this platform.

## 5. Known issues

- **The Stage-17 surrogate certificate expires 2027-01-20.** After that date the platform refuses to
  use that surrogate; the published result stays readable. The release check now accepts a stated
  expiry (ADR-049 R2, amended).
- **The V&V gate for the OpenFOAM stack is RED**, as at v0.1.1: 7 pass, 4 fail, 9 with no run through
  the registry path. Stage 24 runs all of them under the new provenance.
- **New runs can't be exported as result crates yet.** Crate format v1 describes the old meanings; a
  second format version needs its own ADR.
- **Refused until ported:** RunPod solver runs, `aero surrogate train` and 19 historical stage
  drivers. They stop with exit code 4 instead of recording a run under the wrong meaning.
- **Two locked packages carry advisories with no fixed release:** orjson 3.13.0 and pillow 13.0.0. A
  third, diskcache, is waived until a review on 2027-01-31.
- **The weekly `moving-vv` job fails** on `plunging_airfoil_hg2007`, which needs up to 9.7 hours
  against the job's 4-hour ceiling. Stage 24's compute plan decides.

## 6. Citation

Zenodo concept DOI: [10.5281/zenodo.20292712](https://doi.org/10.5281/zenodo.20292712). A version
DOI is minted only if a GitHub Release is published for this tag, which is the operator's choice.
See `CITATION.cff`.
