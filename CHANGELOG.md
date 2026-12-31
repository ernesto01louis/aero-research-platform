# Changelog

All notable changes to this project are documented here. Format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); this project adheres
to [Semantic Versioning](https://semver.org/spec/v2.0.0.html). Stage tags
`v0.0.NN` are pre-alpha; v0.1.0 ships after the release stage (21 since the Stage-16 insertion).

## [Unreleased]

## [0.1.3] - 2026-12-31

Stage 24, the third foundation stage of ADR-051 (run the registry). All 19 cases of the active stack that can run have run
once under the provenance of v0.1.2: 7 pass, 12 fail, each failure with a first diagnosis. No tolerance moved and no
case became `pass` without a passing run. Release notes: `docs/release/RELEASE-NOTES-v0.1.3.md`.

### Changed — what counts as evidence (Stage 24)

- **`aero vv report --latest` counts a run only under both Stage-23 provenance schemes** (operator decision D1). The option
  `--require-v1` is now on by default, as it is in `scripts/vv_report_crosscheck.py`. `--no-require-v1` also counts older runs.
  No row changed on the day of the switch, because every case had been re-run.

### Fixed — a wrong reference, found while diagnosing the plunging foils (Stage 24)

- **The plunging-foil thrust reference was read from the wrong axis.** `thrust.csv` took thesis Fig 2.9 as
  thrust against Strouhal number; it is thrust against reduced frequency at one constant St. ADR-054
  (accepted 2026-12-29) replaces the values with Fig 6.7, digitized by
  `scripts/stage24_digitize_hg_fig67.py`. Dated errata mark the statements that
  relied on it (ADR-021, ADR-022, the 0.0.12 and 0.0.13 entries below, the Stage 11 to 13 handoffs, the
  July 2026 external review). No tolerance moved, no recorded run changed. The five cases keep their
  `fail` until new runs replace them.
- **A plunging foil gets no verdict from an average that is too short** (ADR-054 D5). The loader's
  convergence check watches the lift only, and at St 0.4 the thrust keeps changing from cycle to cycle.
  `evaluate` now raises `NotConvergedError` unless the mean thrust is known to 5 % (95 % confidence).

### Added — the plunging-foil grid study (Stage 24, runs since 2026-12-31)

- `scripts/foil_grid_study.py` runs one point of the approved grid and time-step study
  (`docs/operator/plunging-foil-compute-plan.md`) and applies its rule: the registered runs start only if
  the numerical uncertainty of the present mesh is at most 5 % in all four cases.
- Its default limit per run is 48 h instead of 36 h (operator, 2026-12-31): the fine runs need about twice as many
  steps as planned. The limit only stops a solve that hangs.

### Added — the flapping-wing grid study (Stage 24, starts after the foil study)

- `scripts/wing_grid_study.py` runs one point of the approved grid and time-step study
  (`docs/operator/flapping-wing-compute-plan.md`) and applies its rule: no registered wing starts while the
  force spikes after t = 100 are still there, and a wing whose numerical uncertainty is over 8 % waits for the operator.
- **`refined()` of the flapping wing scales every cell,** including the first cell at the wall and the outer mesh. The
  registered cases are unchanged, byte for byte, and so is their `config_hash`.
- **A failed study run is logged** as `vv_status=fail` under `<case>-sweep`, which the gate ignores.
  `measure_scalar` logged nothing for it.

### Changed — plunging foils (Stage 24)

- **`refined()` scales every cell.** It changed only the cell counts, so a mesh study left the cells at the
  wall and at both edges as they were. The present mesh is unchanged, byte for byte. The spec gains
  `first_cell_front` and `first_cell_wake`, so the `config_hash` of all five cases moves.
- **The St 0.4 case runs 103 plunge cycles instead of 23**, so that its mean thrust can be known to 5 %.

- **The flapping-wing reference was on twice our scale.** `mean_coefficients.csv` held averages that Wang, Birch and Dickinson
  (2004) print in their text. They are 2.0 times the means of the paper's own plotted curves, which use our
  normalization. ADR-055 (accepted 2026-12-30) replaces them with the plotted means, read by
  `scripts/stage24_digitize_wbd_figs.py`. Stage 14's root cause, "overset wake-capture dissipation", is withdrawn.
  Dated errata mark the statements that relied on it: ADR-024, ADR-026, ADR-051, the 0.0.14 entry below, the
  Stage 14 handoff, the pre-registration and its crate (in files beside them), the draft paper and the
  rigid-flapping prompt. The release notes of v0.1.0 to v0.1.2 also state the 45.7 % miss. The 25 % limit stays and no
  recorded run changed. The three wings keep their `fail` until new runs replace them.
- **The flapping wing's motion table carries 12 significant digits instead of 8** (ADR-055 D5). The time column lost a decimal
  at t = 100, the likely cause of the force spikes from there on. A short run across t = 100 has to confirm it.
- **The flapping loader averages over time, not over samples** (ADR-055 D5). The time step varies within a stroke:
  the old mean would have reported 0.54 instead of 0.47 for the symmetrical wing.

## [0.1.2] - 2026-12-24

Stage 23, the second foundation stage of ADR-051 (provenance you can trust). It changes what a
recorded run proves about its inputs and its container: no tolerance moved, no case became `pass`
without a passing run, and nothing recorded was relabelled. Release notes:
`docs/release/RELEASE-NOTES-v0.1.2.md`.

### Changed — provenance you can trust (Stage 23, ADR-052, ADR-053)

- **CONSTITUTION Invariant 3 item 2 is amended** (ADR-052; approved by the operator
  39 h into the 72 h window and re-affirmed after it): `dvc_input_hash` is the content address of
  the `.dvc` pointers a case declares (scheme `declared-dvc-pointers-md5/v1`), recomputable from git alone; the old value
  was the digest of the repository-wide `dvc status -c` (`repo-sync-state/v0`), shared by every
  case run at the same moment. The roster sentence of item 3 and the Enforcement paragraph name
  `ProvenanceTupleV2`, the scheme tags, the mirror columns and the launch guard. Recorded runs
  are never relabelled: a run without scheme tags carries the ADR-004 meanings.
- **Every SIF is re-hashed on the solve host before it is launched** (ADR-053): a SIF that does
  not hash to the digest the run records, or that the run does not name, never reaches apptainer
  (exit 86, `ProvenanceError`). The container term is `sif-sha256-verified-at-launch/v1`.
- **Every tuple names its semantics** (ADR-052 D4): `ProvenanceTupleV2`, the
  `dvc_input_hash_scheme` / `container_sif_sha256_scheme` / `container_sif_name` / `dvc_inputs`
  tags, and migration `006_provenance_schemes` (nullable mirror columns, no backfill).

### Added — a CFD number anyone can re-run (Stage 23, ADR-050)

- **`hosted-repro.yml`** runs the laminar flat plate on a clean GitHub-hosted runner, with the
  cluster's own container and no secret. It gates the mid-plate skin friction within 1 % of a
  committed cluster reference (`ci/hosted-repro/reference.json`), and proves that a container with
  one changed byte is refused. `scripts/hosted_repro.py` is the driver.
- **`scripts/provenance_readback.py`** recomputes a run's provenance from git alone, without
  importing `aero`.

### Changed — an expiring certificate must be stated, not hidden (Stage 23, ADR-049 R2)

- **The release check accepts a surrogate certificate with 30 days or less left, or an expired one,
  only if the crate and the release notes both state its expiry.** The date comes from an immutable
  crate, so the old rule refused every release from 2026-12-21 on. The JOSS check still needs more
  than 30 days, and the platform still refuses to use an expired certificate.

### Security (Stage 23)

- **The DVC storage keys reach only the one CI step that pulls.** Eleven steps in six workflows no
  longer receive them.
- **The lock is refreshed twice** (2026-10-21 and 2026-12-24) for published advisories. orjson and
  pillow each keep an advisory that has no fixed release; diskcache's is waived with a review date.
- SECURITY.md states the integrity limits per provenance scheme and corrects an unsupported
  sentence about pre-Stage-23 runs.

## [0.1.1] - 2026-10-16

Stage 22, the first foundation stage of ADR-051 (an honest V&V report). It changes what the
production gate shows, never what a case is: no tolerance moved and no case became `pass` without
a passing run. Release notes: `docs/release/RELEASE-NOTES-v0.1.1.md`.

### Fixed — the V&V report shows the truth (Stage 22, ADR-051)

- **`aero vv report --latest` no longer reads a window.** It read the newest 500 of 2388 runs, and
  `vv-smoke`'s four smoke cases filled that window, so three failures and three passes showed as
  `missing` (5 pass / 1 fail / 20 missing; the truth was 7 pass / 4 fail / 14 no run). It now asks
  MLflow, per registered case and stack, for that case's newest run (`aero/vv/report.py`). A full
  pagination by `scripts/vv_report_crosscheck.py` agrees with it case for case.
- **The history listing (no `--latest`) pages the whole experiment** and states its bound
  (`--limit`) and every run it left out. `--html` now needs `--latest`.
- **The status is typed** (`pass | fail | regress | missing | unknown | frozen | deferred`); an
  unknown string fails validation. A run without a recognised `vv_status` is `unknown`, never `pass`.
- **The verdict is per solver stack** (ADR-051 D2 (b)): `aero/vv/stacks.py` maps all 25 cases to
  openfoam (20, including the preCICE-coupled OpenFOAM cases), su2 or pyfr (frozen-optional,
  ADR-013); `hg2007_flexible_foil` is deferred (ADR-046 S4) and gates nothing. The report and the
  dashboard state one verdict per stack. CLAUDE.md, ADR-005 (a dated scope note) and
  `docs/vv/output-validity-bar.md` say a production run is gated by its own stack.
- **A solver failure now carries the tail of the solver log** in its `BenchmarkError`, so its cause
  reaches the CI log instead of a bare return code.

### Changed — no V&V workflow is green when it measured nothing (Stage 22, ADR-051)

- **Every `dvc pull` in CI is targeted and fails loudly.** All five V&V workflows ran
  `dvc pull --quiet || echo "dvc pull skipped (no remote configured)"`, which failed on every run
  (a bare pull also targets the DrivAerML dataset on the `aero-nfs` remote) and was relabelled a
  skip. Only `vv-transonic` pulls now: the ONERA M6 mesh, by path.
- **Only a measured tolerance miss may `xfail`** (`raises=AssertionError`; strict on single-grid
  gates), and no test skips on a solver error. The NACA 0012 verification, whose solve diverges at
  iteration 83 (ADR-017), is deselected with its reason (`unmeasurable`) instead of reading as
  `xfailed`.
- **The active-stack jobs** (`vv-required`, `vv-smoke`) run the OpenFOAM stack only; the five SU2
  tests are `su2`-marked and run in `vv-transonic`, which is **dispatch-only** (operator decision
  2026-10-16).
- **`AERO_VV_REQUIRE_CLUSTER=1`**: a cluster that is not ready fails the suite instead of skipping
  it green.
- **Every V&V workflow writes a step summary** (`scripts/vv_ci_summary.py`): each test's outcome
  and reason, and every deselected solve grouped by why it was not measured.
- A unit test for `scripts/regenerate_status.sh` (Stage-21 ledger item).

### Changed — the post-v0.1.0 plan

- **Foundation first (ADR-051, accepted 2026-10-16).** Stages 22–26 build an honest, validated base before any new
  optimization: an honest V&V report; provenance you can trust; the whole registry run; the
  turbulent canonical cases; forward-model validation for the optimization targets.
  Rigid-flapping optimization follows them (prompt draft
  `docs/handoff-bundle/LATER-rigid-flapping-optimization.md`). No band, tolerance or gate moves.
- **The JOSS submission is deferred** until the platform has evidence of research use (#69;
  `docs/release/joss.md`). The v0.1.0 release and its Zenodo DOI are unaffected.

## [0.1.0] - 2026-10-15

The first release, cut at the close of Stage 21 (Release: Portable Bundles + Hardening + v0.1.0;
ADR-046, release-first). **The optimizer has never been run on a flapping-wing case, and v0.1.0
makes no flapping-wing optimization claim.** The optimizer is demonstrated on the airfoil case only
(Stages 15/16/17): its best tier is `validated`, and it is gate-honest, including Stage 16's
one-gate NO-GO and Stage 17's degenerate speed-up NO-GO. The flagship flapping domain ships as
Stage 14's forward capability: its rotation-timing ordering is reproduced — a pre-registered,
non-gated diagnostic — and its gated mean lift is a documented NO-GO. Rigid-flapping optimization
is Stage 22; flexible-flapping optimization is deferred (ADR-046 S4/S5). The V&V report is not
ALL GREEN, so no result is tagged `production`. Release notes:
`docs/release/RELEASE-NOTES-v0.1.0.md`.

### CONSTITUTION

- **Invariant 13 — RESULTS-MUST-TRAVEL** added. It promotes CLAUDE.md Hard Rule 16 per ADR-047:
  every externally reported result is an `aero-result-crate` that verifies off-cluster. It is
  enforced by `aero/crate/` and the required `crate round-trip — Invariant 13`.
- **Invariant 5** reworded per ADR-048: GPL-3.0-compatible allowlist, scoped; base and supported
  extras proprietary-free; NVIDIA CUDA only in the frozen GPU extras. It is enforced by the
  required `dependency licence scan — Invariant 5`, which delivers the scan promised since Stage 16.
- **Text corrections** (ADR-049):
  - Invariant 1: the real extras, and no `pip install aero`; the crate read legs are named.
  - Invariant 3: the four-tuple is structurally required; `provenance-completeness` is a
    non-required self-hosted check.
  - Invariant 4: the licence scan's base closure.
  - Invariant 6: 21 stages.
  - Invariant 9: a note that the deferred agent layer is no longer the caller.
- **CLAUDE.md:**
  - Principle 5 matches Invariant 5;
  - Hard Rule 10 covers `vX.Y.Z` release tags;
  - Hard Rule 16 is recorded as promoted.
- **ADR-047, ADR-048 and ADR-049 accepted.** They were ratified by the merge of #57 on
  2026-10-15, after the ≥72 h window (proposed 2026-10-12) and the operator's sign-off on
  2026-10-14.

### Added — Stage 21 (Release: Portable Bundles + Hardening + v0.1.0) — released; no flapping optimization claim

- **Result crates, `aero-result-crate` format v1** (`aero/crate/`, ADR-047; Invariant 13).
  - RO-Crate 1.3 + Process Run Crate 0.6 + a PROV-JSON sidecar.
  - Content-addressed config preimages: `sha256(configs/<hash>.json)` is the recorded
    `config_hash`.
  - The reader hashes every member before it parses anything, parses strictly, recomputes every
    computed field bit for bit, and regenerates both projections byte for byte.
  - A sandboxed stdlib CLI, `python -I -B -m aero.crate {verify,show,numbers,pack}`, plus
    `aero crate …`.
- **Five committed crates** under `crates/` (Stages 12, 14, 15, 16, 17), cited by crate digest
  (the sha256 of `SHA256SUMS`; table in `crates/README.md`). Stage 14 is evidence-only and carries
  no claim. An independent stdlib oracle (`scripts/crate_oracle.py`) pins the digests and every
  number the crates carry.
- **Required CI `crate round-trip — Invariant 13`** (`crate-roundtrip.yml`). Crates are written on
  one runner and verified on clean Linux (Python 3.12 and 3.13), macOS and Windows runners holding
  only the wheel, numpy and pydantic, on a dependency-floor leg, and from a Windows
  `core.autocrlf=true` checkout.
- **Required CI `dependency licence scan — Invariant 5`** (`dependency-licences.yml`, ADR-048). A
  scoped GPL-3.0-compatible allowlist over `uv.lock`, with an offline metadata snapshot and 11
  reviewed exact-version exceptions (9 identify, 2 admit), approved by the operator on 2026-10-14.
- **Release governance** (ADR-049):
  - `scripts/check_release_tag.sh`, run by `tag-handoff-gate.yml` on every `v*.*.*` tag;
  - `scripts/release_readiness.py` and the dispatch-only `release-readiness.yml`, which verify
    "all required CI green" instead of assuming it;
  - `.github/required-checks.json` (the 12 required contexts) and a workflow-hygiene test.
- **JOSS and Zenodo:** the paper draft (`paper/`), `.zenodo.json`, a refreshed `CITATION.cff`,
  the v0.1.0 release notes, a claims ledger tying their numbers to the crates
  (`docs/release/claims-ledger.toml`), and an AI-usage disclosure generated from the record
  (`scripts/ai_usage_inventory.py`).
- **Community files:** `CODE_OF_CONDUCT.md`, issue templates, and a README "Support and
  governance" section.
- **Evidence tags** `stage-12/15/16/17-evidence-*`, which make every crate's provenance SHA
  publicly resolvable. They are not release tags.
- **ADR-050, proposed:** a hosted, CPU-only end-to-end case that emits one CFD number, its
  four-tuple and a crate. It is built after v0.1.0.

### Changed — Stage 21

- **The version has one source.** `pyproject.toml` 0.1.0 equals `aero.__version__`, the `uv.lock`
  root and `CITATION.cff`, and a required test pins all four. The version string is static and
  bumped only in a release PR (ADR-049 R3). Development Status is 3 - Alpha, and `pydantic>=2.12`.
- **CI supply chain.** Every action is SHA-pinned, hosted jobs run on `ubuntu-24.04`, installs are
  locked, secrets are step-scoped, and checkouts do not persist credentials. Also new: gitleaks,
  and Dependabot for github-actions (with `dorny/paths-filter` majors ignored).
- **Docs match reality:** SECURITY, CONTRIBUTING (the 12 required contexts), the deferred-work
  ledger, and the install text. Install from a clone with `uv sync`, or from the wheel attached to
  the Release; the PyPI name `aero` belongs to an unrelated project.

### Fixed — Stage 21

- **`ReportableResult` and its parts refuse non-finite numbers.** `ImprovementClaim(baseline=nan)`
  used to compose into a thesis-grade record; the small-signal guard is now NaN-safe.
- **IEEE-exact RSS** (`x*x`, summed left to right): every committed U95 reproduces
  bit-identically on every platform.
- **The core import path no longer needs loguru** (lazy imports in two modules), so the crate
  reader runs with stdlib, numpy and pydantic only.
- **Repository-root lookups fail loudly** outside a source checkout (`aero/_repo.py`).
- **`license-audit.yml` scanned zero files.** It now finds all 12 certificates and fails on zero.
- **Workflow defects:** shell injection through the commit-lint PR title and the moving-vv
  dispatch input; `vv-transonic` without REAP or a concurrency group; `vv-scale-resolving`
  reporting a no-op green on a schedule.
- **The handoff template's inline comments broke the Stop hook's frontmatter parser.**

### Known issues

Listed in the release notes, §6. In short:
- the turbulent NASA TMR flat plate has failed its Cf check since Stage 5 (12.6 % against a 5 %
  tolerance, not relaxed);
- the two documented provenance weaknesses (`dvc_input_hash` is a sync-state digest;
  `container_sif_sha256` is a basename lookup);
- the Stage-17 surrogate certificate expires 2027-01-20.

## [0.0.20] - 2026-09-20

> **Correction (2026-10-12, Stage 21).** The entry below is kept as written. Two of its
> statements were overtaken after it was published:
> - The Stage-20 handoff went `status: complete`, with the NO-GO on infrastructure as its
>   verdict, and `v0.0.20` was tagged on 2026-10-10 at `bc1384a` (#44). So "the `v0.0.20` tag"
>   under *Not delivered* and "Stage status stays `partial`" no longer hold.
> - The *Open for the operator* question was settled by ADR-046 (accepted 2026-10-10): Stage 21
>   is **release-first** (result crates, hardening, licence scan, JOSS/Zenodo, v0.1.0), and
>   flexible-flapping optimization is deferred past v0.1.0 (S4/S5).
>
> `data/vv/stage20_nogo_infrastructure.json` is unchanged.

### CONSTITUTION (backfilled at Stage 21)

- **Invariant 3's container roster** (ADR-038, accepted 2026-08-06). A run that spans more than
  one container (a partitioned FSI coupling) records the container of record in
  `container_sif_sha256` and the full roster in `ProvenanceTuple.containers`, logged as the extra
  `container_sif_set` tag. The four tags stay always present and in the same shape. The amendment
  landed in this stage, but its CHANGELOG line was missing.

### Added — Stage 20 (Flexible Flapping Wing FSI, Heathcote-Gursul) — NO-GO on infrastructure; no gated campaign verdict

> **Verdict:** the gated flexible-arm campaign **cannot be run on this stack**, and that is the
> recorded outcome (ADR-041 **V7 FIRED**, 2026-09-20). On the adopted stack the flexible arm
> survives **≈37 900 windows per death** against **1 166 675 windows per wave** ⇒ ~31 expected
> deaths per wave (~17 at B4's floor). Both levers that could change that arithmetic are
> exhausted: **removing** the bug — the AddressSanitizer hunt returned `no-report-died` with no
> patchable line (NOT exoneration; SPOOLES/ARPACK/libprecice/MPI are uninstrumented) — and
> **surviving** it — ADR-045 checkpoint/restart, whose R3 gate was attempted twice
> (`hg2007_flexible_foil-20260916-152606`, `…-20260916-213116`) and whose coupled restart
> produced **zero** coupling windows past the restart in either attempt. **Scope: infrastructure
> only.** Not a finding about the Heathcote-Gursul physics, not that any solver is incorrect, not
> about chordwise flexibility — Q1 equivalence passed on both stacks and the rigid arm completed
> 76 090/76 090. Records: `data/vv/stage20_nogo_infrastructure.json`; handoff §6.88–§6.89.

- **Shipped and verified regardless of the NO-GO:** the two-container preCICE/OpenFOAM/CalculiX
  FSI harness (it is *not* what failed); a 16-mode campaign driver; ADR-039's 58-clause and
  ADR-040's 36-clause pre-registered gates, byte-duplicated and parity-tested; the ADR-041
  divergence detector (period-2 Nyquist mode, named across five real runs); the adopted
  **HHT α = -0.05** mitigation, which eliminated the divergence and raised mean-time-to-crash
  **~22x** without removing the crash; a pre-registered AddressSanitizer reader (38 tests, written
  before the report existed); the **ADR-045 solid-side checkpoint/restart**, verified
  byte-identical on a write→restore round trip; the R3 scorer, which refuted its own
  pre-registration before spending the hours it protected; and the first quantified **two-draw
  reproducibility floor** for this coupled stack.
- **Not delivered:** the gated campaign verdict; B1/B2/B3 (`<<B1-PENDING-N3>>`,
  `<<B2-PENDING-ADR040>>`, `<<B3-PENDING-CEILING>>` join `<<B2-PENDING-I4>>` as permanently
  unfilled); the flexibility increment and its U95 envelope; any thesis-grade number; the
  `v0.0.20` tag. Stage status stays **`partial`**.
- **ADRs:** ADR-037…ADR-045 accepted. ADR-045 carries **A19** (R3 was never *evaluable* — the
  treatment could not be produced, so R3 has no verdict; not `fail`) and an **R6 — EXECUTED**
  outcome record; ADR-041 carries **V7 — FIRED**.
- **Open for the operator:** Stage 21 is defined as optimization over flexible-flapping FSI plus
  the RESULTS-MUST-TRAVEL bundle, with v0.1.0 after it. That capability now has no validated
  verdict, so Stage 21 as written would optimize over an unvalidated capability (Hard Rules 14/15).

## [0.0.19] - 2026-07-28

### Added — Stage 19 (preCICE FSI Core — Turek-Hron FSI3) — GO, all pre-registered bands passed

> **Verdict:** partitioned fluid-structure coupling is verified. A real OpenFOAM↔Nutils
> Turek-Hron **FSI3** simulation — the highest-added-mass case in the benchmark — ran through
> the platform's own plumbing for **8000 coupled time windows in 20.30 h**, and the flag-tip
> displacement matched the published Turek & Hron (2006) / featflow level-4 reference inside
> every band pre-registered in ADR-036 **before any campaign run**:
> **transverse amplitude +2.49 %** (band 15 %), **fundamental frequency +0.90 %** (5 %),
> **streamwise amplitude +4.73 %** (25 %), **streamwise mean +4.53 %** (25 %),
> **streamwise frequency +1.13 %** (5 %). Coupling convergence (gate K1) was total:
> **8000/8000 windows converged**, mean 5.40 iterations against a cap of 100, zero
> non-converged. Four-fold provenance from a clean tree. No band was relaxed.
>
> This establishes **coupling correctness**, which ADR-016 explicitly keeps distinct from
> application fidelity for a flexible wing — that is Stage 20's separate claim, with a
> different solid solver and a different reference.

- `aero/adapters/precice/` — the preCICE coupling adapter (stdlib + numpy + pydantic only):
  a typed `precice-config.xml` reader/validator built on raw `expat` (ElementTree and
  minidom both reject preCICE's undeclared XML prefixes), a `TXTTableWriter` reader for
  watchpoint and iteration logs, a pure supervisor-script launcher that runs both
  participants concurrently without amending the `Executor` protocol, and
  `PreciceCoupledSolver(Solver)` — the sixth concrete solver. The `Solver` ABC is unchanged.
- `aero/vv/fsi/` + `TurekHronFSI3` V&V case, registry and CLI wiring
  (`aero vv run --case turek_hron_fsi3 --solver precice`); new exit code 6 (`PreciceError`).
- `aero/postprocess/limit_cycle.py` — limit-cycle statistics over a **derived** analysis
  window: every signal segmented at one fundamental period, an unconditional start-up
  discard, and a settled tail found by rule. Not-converged raises rather than returning a
  number.
- `aero[precice]` extra pinned to `pyprecice==3.4.0`; `containers/precice-fsi.sif` and
  `containers/calculix-precice.sif` built, signed and digest-recorded.
- ADR-035 (coupling contract, pins from upstream's attested `reference_versions.yaml`,
  container strategy, CalculiX GPL-2+ Invariant-5 disposition) and ADR-036 (the
  pre-registered gate block). **ADR-016 moves `proposed` → `accepted`** with a validation
  record — the condition it had carried since Stage 09.
- FSI3 displacement reference DVC-tracked and **recomputed** with the platform's own
  estimators; `reference.md` extended *and corrected* — the upstream `reference-results/`
  tarballs are a 1-to-3-window CI artifact, **not** a displacement reference.

### Fixed

- **`aero/postprocess/cycle_detection.py` — a hole in the periodic-steady-state check.**
  It compared only *adjacent* cycles, so a record growing 1.2 % per cycle satisfied a 2 %
  tolerance while the amplitude grew 30 % across the window — it would have certified a
  diverging solve as a converged limit cycle. A shared cumulative **least-squares
  linear-trend** bound now backs both the Stage-19 gate and Stage 11 (opt-in there, so no
  historical verdict changes; verified against 107 historical moving-mesh runs — zero
  flips). Found by adversarial review of already-green code, alongside 12 other defects.
- **AppArmor, not the LXC, was blocking MPI.** Ubuntu 24.04's stub `apptainer` profile
  declares no `network` rules, so AF_INET socket creation was denied inside *every*
  Apptainer container since Stage 10. Narrow local rules + runbook
  (`docs/operator/apptainer-inet-sockets.md`).

### Known gaps

- The CalculiX **SIF is built and signed**, but its non-gated perpendicular-flap coupled
  smoke is deferred to Stage 20, where the two-container provenance question is decided.
- The refined-mesh (38 k) grid-sensitivity run was pre-registered as **non-gated** and was
  not executed; it bears no verdict.

## [0.0.18] - 2026-07-26

### Added — Stage 18 (Arbitrary-Geometry Ingestion + Robust Meshing) — GO, all pre-registered gates passed

> **Verdict:** an **external** geometry the platform did not analytically generate — the
> Turek-Hron cylinder+flag surface, extracted from the pinned third-party preCICE tutorial
> mesh — was ingested through a fail-loud quality gate (**zero repairs needed**), meshed by
> snappyHexMesh behind a pre-registered `checkMesh` gate (rung R0 won: 40 800 cells,
> max non-orthogonality 28.0 ≤ 65, max skewness 2.24 ≤ 4, `Mesh OK`), and evaluated by
> ground-truth CFD against the published benchmark: **CFD2 cd err 1.03 %** (tol 5 %),
> **cl err 5.21 %** (tol 10 %); the CFD3 stretch also passed — **mean cd 0.33 %**,
> **shedding frequency 2.60 %** (tol 5 %), **lift amplitude 0.38 %** (tol 15 %). Every gate
> (ingestion Q, repair bounds R, mesh M, ladder F, validation V) was committed in ADR-034
> **before any campaign mesh or solve** and none was relaxed. Four-fold provenance on a clean
> tree for both solves; the STL's SHA-256 rides in `config_hash` and the file is DVC-tracked.

- **`aero/geometry/` (NEW core package** — stdlib + numpy + pydantic only, ADR-033): binary/ASCII
  **STL** + single-mesh **3MF** loaders with exact-weld normalization (bitwise dedup only —
  tolerance merging is a *declared repair*, never a silent loader convenience); typed
  `QualityReport` (watertightness, edge-manifoldness, winding consistency, duplicate/degenerate
  faces, non-adjacent self-intersection via sweep-and-prune AABB + vectorized Möller with a
  coplanar SAT path); **bounded, declared repair** (`RepairAction` ledger: vertex merge, dedup,
  BFS re-winding + outward flip, planar ear-clip hole filling) where anything outside the
  pre-registered bounds is left broken for the gate to refuse; `ingest()` raising fail-loud
  **`GeometryError`** that names every failed check and every repair applied.
- **`aero geometry ingest` CLI** (exit code 5 on `GeometryError`) — quality report, repair ledger,
  and JSON record output.
- **`aero[cad]` extra (NEW):** STEP ingestion via `build123d==0.11.1` (Apache-2.0 atop OCP/OCCT
  LGPL-2.1-with-exception; license disposition in ADR-033), lazy-imported so the core stays clean;
  OCCT's per-face tessellation is exact-welded through the same path as STL.
- **Robust meshing (ADR-034):** `mesh_quality.py` is the platform's first *typed, enforced*
  `checkMesh` gate (the Stage-16 campaign scripts' closures parsed metrics but gated nothing);
  `external_geometry.py` writes quasi-2D snappyHexMesh cases (one-cell background slab at target
  resolution, castellate + snap with **no volumetric refinement**, `flattenMesh`, `empty`
  front/back; `exprFixedValue` parabolic inlet with a discretized `timeVaryingMappedFixedValue`
  fallback); `robust_mesh.py` walks the declared fallback ladder (R0 layers → R1 no layers →
  R2 1.5× coarser) that degrades **cost, never thresholds** — the gate object is built once, and
  an exhausted ladder raises with the full `MeshLadderReport` instead of shipping a bad mesh.
  `OpenFOAMSolver.mesh()` runs external-geometry meshes **detached** (snappy exceeds the legacy
  900 s synchronous cap).
- **External geometry acquired with full provenance:** extracted from `precice/tutorials`
  @ `98a78fe2` (LGPL-3.0) by running the *upstream* blockMeshDict and pulling the cylinder+flag
  wall patches, then closing the prismatic band with a declared two-cap ear-clip transform (the
  x-y profile stays 100 % upstream-authored); the shipped STL passes the strict gate with zero
  repairs and its extents match the published spec to ~10 µm. DVC-tracked + git-tracked SHA-256
  sidecar; published CFD1/2/3 values tabulated in `data/references/fsi/turek_hron_fsi3/`.
- **V&V:** `aero/vv/external_geometry/` — `turek_hron_cfd2` (gated) and `turek_hron_cfd3`
  (stretch) wired into `aero vv list` / `aero vv run`.
- **Findings:** OpenFOAM-ESI v2412 spells the layer control `minMedialAxisAngle` (a writer typo
  killed the first R0 attempt — the ladder correctly refused the half-written mesh rather than
  meshing on); OCCT duplicates face-boundary vertices, so STEP needs the same exact weld as an
  STL triangle soup; `pre-commit`'s ruff-format hook can roll back a commit silently, so every
  commit must be verified with `git log`.

### Fixed — post-implementation adversarial review (9 confirmed defects, 14 findings refuted)

- **Self-intersection false negative in gate Q3's own machinery** — Möller's odd-vertex
  selection dropped its two zero-distance branches, so a vertex lying exactly on the other
  triangle's plane collapsed the overlap interval and a real intersection went undetected;
  a self-intersecting surface could pass Q3. Fixed, with a corner-order-invariance property
  test that structurally forbids the class of bug. The acquired geometry was re-verified
  under the corrected gate (still 0 intersections, 0 repairs) and the fix differential-tested
  against a brute-force reference over 3000 randomized pairs with zero real mismatches.
- **Intersection epsilon had the wrong units** — plane distances were not normalized by
  `|n|` (= 2·area), so the perpendicular tolerance scaled as 1/area and finely tessellated
  non-touching sheets were reported as intersecting. Fixed; covered by tessellation-density
  and coordinate-scale invariance tests.
- **`n_elements` published blockMesh's pre-snap background count** (41 000) for
  external-geometry cases while the gate's own checkMesh reported 40 800 — the wrong number
  was in the provenance-bearing field. Now parses the final snappy stage line.
- **checkMesh D1 diagnostics vanished exactly when a mesh was bad** — the regexes matched
  only v2412's pass-branch wording, so a loud NO-GO lost the numbers explaining it.
- **The mapped-inlet contingency was dead on arrival** — collinear boundaryData points,
  which v2412's planar interpolation rejects outright. Now spans two z rows.
- **The Q attestation was not bound to the meshed surface** — `--repair` (never written
  back) or a `--stl` override could attest one surface while meshing another; the driver
  now refuses unless the gated digest equals the meshed digest.
- **The verdict stamped a V1-V4 rule while never evaluating V2** (solve converged). V2 is
  now enforced fail-loud in the case evaluation and every clause is recorded in the bundle.
  (The Stage-18 solve did converge at 265 iterations — the gate, not the result, was wrong.)

The campaign was re-run end to end under the fixed code; all five gated quantities
reproduced identically.

### CI

- **`tag-handoff-gate.yml` (NEW)** — a `v0.0.*` tag push now actually validates that the stage's
  handoff exists with valid frontmatter, making CLAUDE.md Hard Rule 10's long-standing claim true
  (it had been documented but never implemented).
- `import-platform-only` imports `aero.geometry` and bans the CAD kernels; `vv-required`'s
  paths-filter covers `aero/geometry/**`; `stage_18` pytest marker; `cad_extra_installed` fixture.

## [0.0.17] - 2026-07-24

### Added — Stage 17 (Surrogate-Accelerated Optimization, own-data) — deliverables 1-3 GO; speed-up an HONEST NO-GO

> **Verdict:** a `gp_bootstrap` ensemble trained on a **42-solve own-CFD corpus** was PROMOTED
> to a **`validated`** certificate (held-out ±2·std coverage 0.90 ∈ [0.85, 1.0]; ld_mae p95 1.31;
> mean_abs_z 0.77 / std_z 1.15) and wired into a propose/dispose loop that CFD-verifies every
> candidate. An exploratory run exercised the loop with **16 real-CFD evals** and found L/D 46.372
> **> the best of the entire corpus (46.337)** — a surrogate-proposed, CFD-verified improvement.
> The **pre-registered speed-up comparison is a documented DEGENERATE NO-GO**: the corpus already
> contains 5 designs past the +22.2 bar, so all three surrogate arms do 0 marginal search while
> direct-CFD BO reaches the bar from scratch in 4/7/5 evals; the honest total-cost accounting
> (42 corpus solves vs ~5 direct) shows no single-run acceleration. Surrogate acceleration's
> payoff is in higher-dimensional / more expensive regimes and amortized across many runs — not
> this cheap 2-D problem. The gates held three times un-relaxed: the degenerate NO-GO, the
> corpus_v2 cert refusal, and the thesis-grade→validated tier cap.

- **Reconciled the ADR-025 anti-surrogate-exploitation stack to main** (PR #33, ADR-031):
  `EnsembleSurrogate` / calibration / trust-region / uncertainty-routed infill; DRAFT prompt
  ratified-with-amendments (calibration band [0.85, 0.99] → [0.85, 1.0]; GO-bar registered reading).
- **`gp_bootstrap` ensemble member** (`aero/surrogates/gp_bootstrap.py`): seeded bootstrap-GP
  members (torch-free) + additive `gp_bootstrap` basis Literal + `EnsembleSurrogate.promote_to_validated`
  (fail-loud `PromotionRefused`).
- **Surrogate-accelerated loop** (`aero/optimize/accelerated.py`, ADR-032): surrogate proposes via
  uncertainty-routed infill inside a trust region, CFD disposes, incumbent from CFD values only
  (Invariant 12). Own-CFD corpus (`aero/optimize/corpus.py`, `data/datasets/stage17_naca4_ld/`,
  DVC) and the pre-registered speed-up protocol (`aero/optimize/speedup.py`).
- **Pre-registered gate block** (C1-C4 / L1-L5 / S1-S8 / V1-V3) committed before any campaign solve
  (`scripts/stage17_speedup_arm.py` docstring, ADR-032); never relaxed.
- **Findings:** naive exploit-heavy flywheel growth degrades calibration (corpus_v2 cert REFUSED,
  p95 2.62 > 2.5); a 2-grid fallback GCI can spuriously reach thesis-grade (capped to `validated`
  by the Stage-16 3-grid sub-first-order finding); the marginal-evals-to-bar metric is degenerate
  when the own-data corpus already contains past-bar designs.
- MLflow campaign logging turned ON (Stage-15 ledger item closed).

## [0.0.16] - 2026-07-15

### CONSTITUTION (backfilled at Stage 21)

- **Invariant 12 — CFD-VERIFIED-OPTIMUM-ONLY ratified** (ADR-027: proposed 2026-07-10, ≥72 h
  window elapsed 2026-07-13, ratified 2026-07-15, operator-delegated). It promotes CLAUDE.md Hard
  Rule 14. Its proposal is under `[0.0.15]`; the ratification line was missing here.

### Added — Stage 16 (Grid-Converged Certification) — HONEST NO-GO by one gate; certification machinery hardened

> **Verdict:** on the 4-grid graded family (claim triplet {231², 136², 80²}, finest
> included, all eight solves converged inside pre-registered gates at 1.6×–46× margin) the
> matched L/D delta is **monotone** (25.74 → 23.48 → 21.72) and clears the bar under the
> Fs=3, assumed-first-order fallback GCI (21.72 vs required 15.11) — but its **observed
> order is 0.465 vs the pre-registered 0.5 asymptotic-range floor** (at which measured order
> the delta would NOT clear the bar) → NO-GO, `validation_tag=validated`. The floor was
> committed before any campaign ran and was not adjusted after the fact. The certification
> gap is one order estimate wide (the 393² rung is costed + ledgered).

- **Graded (fixed-mapping) mesh families** (`aero/optimize/mesh_family.py`, ADR-028): pinned
  end-to-end expansion so first cells scale ~1/ratio and grids NEST — the geometry an
  observed-order GCI is valid on; `refined(ratio, graded=True)`; front/wake first cells as
  `CaseSpec` fields; fail-loud wall-BC-branch guard. **Corrected mechanism recorded:**
  refinement at fixed first cell makes near-wall grading GENTLER (the Stage-15 "steepening"
  diagnosis was directionally wrong); the old 136² SIGFPE was resolved unsteadiness.
- **Hard-gated verdicts** (`certification_gates`): GO requires significance AND all claim
  solves converged AND monotone delta AND bounded observed order — significance alone is
  never a GO (closes a Stage-15 driver gap).
- **The spurious-attractor finding** (ADR-030, `data/vv/stage16_urans_pathology.json`):
  impulsive/large-Co URANS of the loaded optimum locks onto a stable non-physical
  high-circulation state (cl≈+3.9, cd≈−0.65 at 80²) at maxCo 8, even initialized from the
  converged steady field; at maxCo 2–4 the physical solution is stable. Threshold measured in
  (4, 8]. Certification therefore runs as **time-accurate relaxation** (steady-RANS init,
  Co 4, flat-tail values, pre-registered drift/steadiness/physicality gates) — the URANS
  path's degenerate steady case.
- **`IndependentDeltaU95`** (ADR-029): measured, no-cancellation RSS composition for matched
  time-averaged deltas with no common cycle basis; thesis-grade admissible (both sampling
  estimates must be `reliable`); hand-entered totals stay structurally barred.
- URANS substrate: `TransientAirfoilSpec` (mesh/fields byte-identical to the steady case;
  pimpleFoam controls), `OpenFOAMSolver.load_force_series`, time-weighted window means
  (`aero/postprocess/window_means.py`), `wallDist` for transient SST. Drivers:
  `stage16_grid_cert.py`, `stage16_urans_cert.py` (probe/extend/concurrent),
  `stage16_relaxed_cert.py` (steady-init relaxation, row reuse, mapFields continuation).
  33 new tests (suite 502); nine committed evidence bundles under `data/vv/`.

## [0.0.15] - 2026-07-12

### Added — Stage 15 (CFD-in-the-Loop Airfoil Shape Optimization) — OPTIMIZER BUILT; certification deferred

> **Retraction:** an earlier draft of this entry claimed a "+47% thesis-grade CFD-verified
> improvement". That claim was **withdrawn** — a pre-merge adversarial audit + a rigorous 3-grid
> observed-order, convergence-gated V&V refuted it (under-converged fine solve + assumed GCI order).
> The honest outcome: the optimizer is built and finds real, large improvements, but a *thesis-grade*
> (grid-converged, delta > 2·U95) certification was **not** achieved this stage. See the Stage-15
> handoff §3 for the full account.

- **The CFD-in-the-loop shape optimizer — the product — is built and works.** A direct-CFD Bayesian
  optimizer (`aero/optimize/`) optimizes a 2-D airfoil's shape (NACA-4 camber, every candidate
  CFD-evaluated) to maximize L/D. It reliably finds real, large improvements: **+113%** in the
  turbulent regime (k-ω SST Re=5×10⁵, L/D 21.67 → 46.34), robustly positive at every grid resolution.
  Reported honestly as **`validation_tag=validated`** (not thesis-grade) because the matched-delta is
  not grid-converged on tractable meshes. Bundle: `data/vv/stage15_optimization.json` +
  `data/vv/stage15_grid_convergence.json` (the auditable 3-grid derivation).
- **`aero/optimize/`** (core stdlib+numpy+pydantic, PLATFORM-NOT-HUB): `design_space`, `gp` (numpy
  Matérn-5/2 + Cholesky), `acquisition` (Gaussian EI via erf), `bo` (ask/tell, discrete-pool EI,
  best-of-N), `objective`, `airfoil_case` (laminar) + **`turbulent_airfoil`** (k-ω SST wall-function),
  `report` (3-grid observed-order GCI-on-the-delta + iterative-U95 + GO/NO-GO). 31 host tests. ADR-026.
- **Airfoil shape parametrization** — `geometry.py::naca4_coordinates` (camber as y-only perturbations
  on fixed x-stations → mesh topology invariant → honest matched deltas; recovers NACA 0012 exactly at
  zero); `CaseSpec` gains bounded shape fields + optional solver-robustness overrides
  (`pressure_solver`/`u_relax`/`kw_relax`, default None); `case_writer` threads the shape + a
  resolution-matched `nut` wall BC (`nutLowReWallFunction` y+<1 / all-y+ `nutUSpaldingWallFunction`).
- **Tail-averaging + adversarial-verification harness** — `solver.load_time_averaged` (tail-mean force
  for a limit-cycling loaded airfoil); multi-lens skeptic panels that retracted the +47% and BLOCKed a
  later +17% as coarsen-until-it-passes. **`aero[bo]`** extra reserved (ADR-026).

### Proposed — Constitution amendment (ADR-027)

- Hard Rule 14 (CFD-VERIFIED-OPTIMUM-ONLY) promoted to **Invariant 12** (≥72 h window; the schedule
  in ADR-013). `OptimizationResult` is the enforcing schema.

## [0.0.14] - 2026-07-10

### Added — Stage 14 (Rigid Flapping-Wing Validation)

- **Rigid 2-D flapping-wing hover forward capability** on the mission geometry: `FlappingMotionSpec`
  + `FlappingKinematics` (Wang-Birch-Dickinson 2004 Eqs 10-11, translation + pitch with C¹ startup
  ramp), a numpy-generated `tabulated6DoFMotion` writer, the ellipse-O-grid case writer
  (`aero/adapters/openfoam/flapping_wing.py`), WBD hover force normalisation
  (`aero/postprocess/flapping_forces.py`), the `_load_flapping` loader, and the `FLAPPING_CASES`
  V&V tier (`aero/vv/flapping/`, symmetric gated + advanced/delayed diagnostics) + CLI wiring.
- **Overset moving-mesh motion path** (`overPimpleDyMFoam` + `dynamicOversetFvMesh` +
  `multiSolidBodyMotionSolver`): a rigid component O-grid moves over a fixed Cartesian background
  (`mesh()` runs the blockMesh×2 → `mergeMeshes` → `topoSet` → `setFields` assembly). ADR-024 (morph
  fails at the ±1.4c stroke; whole-mesh solid-body is physically inappropriate; overset is the
  validated tier of record — with the honest self-correction recorded).
- **LEV capture pipeline** `scripts/stage14_lev_snapshots.py` (foamToVTK + numpy legacy-VTK reader +
  matplotlib phase-locked spanwise-vorticity panels).
- WBD 2004 reference data (`data/references/flapping/wbd2004_2d_ellipse/`, text-sourced).

### Changed / Findings — documented NO-GO + validated trend

> **Erratum (2026-12-30, ADR-055).** The 46 % miss compares with averages printed at twice the scale of the paper's own
> curves. On equal scale the same lift is 8 % high. The root cause given here is withdrawn. The NO-GO record stands.

- The symmetrical-rotation stroke-averaged mean lift **misses the WBD experiment anchor by ~46%**
  (C̄_L 0.467 vs 0.86), outside the pre-registered ±25% band (band **not relaxed**, Hard Rule 15) —
  a documented NO-GO, **robust to numerics** (reduced dissipation gave 0.463), **root-caused to
  overset wake-capture dissipation**. The **rotation-timing trend is validated** (advanced 0.577 >
  symmetrical 0.467 > delayed 0.137, the Dickinson signature) and LEV capture is textbook.
  Records: `data/vv/stage14_flapping_nogo.json`, `data/vv/stage14_lev_flapping_wing_wbd2004.png`.
- **Mission pivot (operator):** Stage 15 re-targets from flapping to a CFD-in-the-loop **airfoil
  shape optimizer** (the product; validates cleanly, cheap steady solves).

### Fixed — external-review hardening (P1b + P1d)

- `ReportableResult` thesis-grade gate rejects a `-dirty` provenance SHA (P1b); `ReportableQuantity`
  gains `u95_input_basis` so "input-UQ found negligible" is distinguishable from "skipped" (P1d).

## [0.0.13] - 2026-07-06

### Added — Stage 13 (Transition + Unsteady-Airfoil Validation)

- **`kOmegaSSTLM` (gamma-Re_theta Langtry-Menter) transition path** in the OpenFOAM adapter:
  `gammaInt`/`ReThetat` field writers (steady airfoil + moving plunging), gated transport
  schemes/solvers (laminar output byte-identical), and the Langtry-Menter `rethetat_freestream(Tu)`
  correlation. `CaseSpec`/`PlungingAirfoilSpec` gain `"kOmegaSSTLM"`. ADR-021.
- **ERCOFTAC T3A transition-onset V&V case** (`aero/vv/ercoftac/`, `ERCOFTAC_CASES`) — a faithful
  port of the ESI v2412 `simpleFoam/T3A` tutorial (`aero/adapters/openfoam/t3a.py`). Cluster
  **PASS**: transition-onset Re_x 18.4% (< 20%), Cf(x) 24.4% (< 25%) vs the Savill/ERCOFTAC data.
  `wall_distribution` gains an optional `u_inf` (dimensional case). ADR-021.
- **Plunging-foil re-anchor** (`PlungingAirfoilHG2007` parametrized by Strouhal + turbulence model):
  variants at pre-bifurcation St 0.2/0.3 x {laminar, kOmegaSSTLM}; `refined_dt()` for a space+time
  GCI. `scripts/stage13_{gci,reportable}.py` (generalized U95 drivers; thrust C_T = -mean(Cd)).

### Changed / Findings — the plunging over-prediction resolved (documented NO-GO)

- The Stage-11/12 plunging CONCERN is **resolved as a documented, root-caused NO-GO** (ADR-022):
  the 2-D solve's C_T(St) slope is too steep vs the flat HG experiment (C_T 0.13/0.35 vs ref
  0.20/0.22; crosses near St~0.23, misses both measured points); transition barely moves it (~5-11%,
  near-laminar at Re=1e4/Tu=1%). **No rung clears the 15% contract — tolerance NOT relaxed.** Still a
  massive improvement over Stage-12 (anchor error 320% -> 28-58%) with a validated trend. The
  transition MODEL is verified (T3A) — the piece Stage 14 builds on — so the foil NO-GO does not
  block the flagship.
  *Erratum, 2026-12-29 (Stage 24): the reference values were read from the wrong axis, so the "flat"
  experiment, the "too steep" slope and the root cause are wrong. See ADR-054.*
- Recorded the Stage-12 Invariant-10/11 required-check promotions in the deferred-work ledger.

### Deferred (operator scope — tight GO path)

- Pitching-airfoil dynamic stall (McCroskey) + the NACA-0012 transient-mean debt — ledgered
  follow-ups; neither on the GO path.

### Added — paired-difference u95_delta (review finding F1; ADR-023)

- **External review committed** at `docs/review/2026-07-external-review.md` (reviewed at
  v0.0.12); finding **F1** — `ImprovementClaim.u95_delta` was a free input; Invariant 10's
  matched-condition cancellation asserted, never measured — remediated in this release.
- **`aero/vv/paired_difference.py`** — paired-difference estimator: the existing NOBM + tau_int
  machinery runs on the per-cycle DIFFERENCE series over the common converged window
  (`[max(converged_from), min(n_cycles))`); the empirical baseline<->candidate correlation and
  `variance_reduction` vs the independent RSS are recorded — failed cancellation surfaces
  (>= 1), never hides. Fail-loud: period mismatch, unconverged sides, short windows (< 8 pairs;
  practical reliability bar ~16-20), self-comparison, diffs dead at signal scale, degenerate
  batch means.
- **`DeltaU95 = HandEnteredDeltaU95 | ComposedDeltaU95`** discriminated union replaces the free
  float on `ImprovementClaim`; the RSS is a computed field; `kind` is required (no default); the
  thesis-grade gate refuses hand-entered u95_delta / zero paired-numerical / unreliable diff
  estimates — also through `OptimizationResult.improvement`. **BREAKING:**
  `ImprovementClaim(u95_delta=...)` removed (all construction sites were test-only; updated).
- **`compose_improvement()`** alongside `compose_reportable()` (same caller-supplies-absolute-GCI
  seam; input fraction of |baseline|, anti-circular); known-answer tests (independent -> RSS;
  correlated -> well below RSS — the Invariant-10 prose, measured; AR(1)-diff ESS) + the F1
  tripwire on a committed paired fixture in the required `small-signal-gate`.
- **CI:** `data-origin-fence` now runs on every PR (a path-filtered *required* check never
  reports outside its paths and permanently blocks those merges).
- **Constitution:** Invariant 10's Enforcement-paragraph amendment is PR #25 (ADR-023; 72 h
  window from 2026-07-06T17:50Z — ratification pending).

## [0.0.12] - 2026-07-05

### Added — Stage 12 (Verification & UQ Core — the `u95` machinery)

- `aero/vv/statistical_uncertainty.py` — batch-means `u95_statistical` (NOBM primary + Sokal
  integrated-autocorrelation-time cross-check → N_eff; Student-t committed table; relative
  dead-signal guard; soft `reliable` flag). Consumes the Stage-11 `CycleSamples.per_cycle_mean`
  converged-tail seam. Validated on the real cylinder run (Cd u95_stat=0.0131, reliable).
- `aero/vv/reportable_compose.py` + `scripts/stage12_reportable.py` — full
  `U95 = RSS(numerical, statistical, input)` composition into a live `ReportableResult`,
  MLflow-logged; conservative tag policy (thesis-grade only with a positive + reliable
  statistical U95 and a passing anchor).
- `scripts/stage12_cylinder_gci.py` + `OscillatingCylinderLockin.refined_dt` — combined
  space+time GCI (`u95_numerical`) for the oscillating cylinder (the thesis-grade GO vehicle).
- **Required CI gates:** `small-signal-gate` (Invariant 10) + `data-origin-fence` (Invariant 11),
  both ubuntu-latest (runner-independent). ADR-020.

### Changed — CONSTITUTION (ADR-015 ratified)

- **Invariants 10 (IMPROVEMENT-EXCEEDS-UNCERTAINTY) + 11 (NO-SURROGATE-ON-FOREIGN-DATA)
  ratified** (ADR-015 → accepted; ≥72 h review elapsed + operator approval + CI green);
  enforcement landed this stage (ADR-020). Invariant 11 adds `data_origin` to the Sample/cert
  with a schema validator making a foreign + validated/production cert unconstructible.
- **Invariant 8 doc-drift fixed:** descriptive `default 50.0` → `default 150.0` (ADR-014) — the
  deferred constitution-touch from [0.0.10].

### Fixed — Stage 12 (V&V debt)

- HG rigid-foil reference corrected to primary-source values (Heathcote thesis: C_T ≈ 0.20–0.22
  over St 0.2–0.3, not the digitized 0.04/0.11/0.21). Re-attributes the Stage-11 CONCERN: our
  2-D laminar foil **over-predicts** (~2–4×), not the reference; root-cause → Stage 13.
  *Erratum, 2026-12-29 (Stage 24): these values are wrong too. They were read from the wrong axis of
  Fig 2.9. See ADR-054.*
- `vv-required` selector excludes the multi-hour moving-mesh cases (`moving` marker) — they
  exceed the 60-min CI budget and run via the driver.

## [0.0.11] - 2026-07-01

### Added — Stage 11 (Moving-Mesh + Unsteady Post-Processing Toolkit)

- Moving-mesh (`dynamicMotionSolverFvMesh`, ADR-018) + `aero/postprocess/` unsteady toolkit
  (ADR-019). Oscillating-cylinder lock-in GO (St 0.63 %, 35 converged cycles); plunging-foil
  CONCERN. See `docs/handoffs/STAGE-11-moving-mesh-and-unsteady-DONE-2026-07-01.md`.

## [0.0.10] - 2026-06-15

Optimizer-mission refocus continued + the Stage-10 output-validity bar.

### Added — Stage 10 (output-validity bar)

- `aero/vv/reportable.py` — the thesis-grade output contract for Invariant 10:
  `ReportableResult` / `ReportableQuantity` / `ImprovementClaim` / `OptimizationResult`.
  `U95 = RSS(numerical, statistical, input)`; a `kind` field (steady / time_averaged /
  phase_averaged) makes the **statistical-U95 requirement enforceable** (closes the
  GCI-only hole — a non-steady quantity can no longer be thesis-grade with zero sampling
  uncertainty); `delta > k·U95` (k≥1, default 2; `u95_delta` strictly > 0); matched-
  condition deltas; CFD-VERIFIED-OPTIMUM-ONLY + best-of-N selection-bias guard;
  improvement/optimization mutual-exclusion.
- `docs/vv/output-validity-bar.md` — the operational definition of "thesis-grade output."
- `tests/stage_10/` — 22 tests pinning the contract.

### Changed — budget (ADR-014)

- `aero/orchestration/cost_cap.py` default cap **$50 → $150** (baseline tier; raised by
  ADR-014, superseding ADR-007's value). Sustained ($200–600) and burst ($1–2k) tiers are
  per-campaign env-var overrides. Test now asserts the concrete default.
  - *Known doc-drift:* `CONSTITUTION.md` Invariant 8's descriptive parenthetical still
    reads `default 50.0`; syncing it touches the constitution, so it is deferred to a
    constitution-touch PR rather than edited outside the amendment process.

### Added — provenance / docs

- `docs/architecture/BRIEFING-architecture-review-for-independent-challenge.md` filed
  (non-normative reference, partially adopted per ADR-013). The pre-refocus planning
  bundle (original brief, two-flagship mission draft, 16-stage roadmap prompts) and both
  architecture reviews archived under `docs/handoff-bundle/archive/`.
- `docs/handoff-bundle/PROMPT-CONTEXT-RESTORE.md` — the single "start here" pointer at
  current scope, with a scope-drift guard steering sessions away from `archive/`.

## [0.0.9] - 2026-06-01

### Added — Stage 09 (DoMINO Baseline Surrogate; PhysicsNeMo)

- `aero/surrogates/domino/` — the platform's first production surrogate.
  `DominoSurrogate(Surrogate)` (`model.py`) wraps NVIDIA PhysicsNeMo's DoMINO
  behind the Stage-08 protocol with a swappable `DominoEngine`
  (`PhysicsNeMoDominoEngine` lazy-imports PhysicsNeMo; cluster-gated; host-side
  tests inject a fake engine). `training.py`'s `train_domino` runs the no-PC
  baseline + the Predictor-Corrector recipe and returns a certified
  `DominoTrainingResult`; `certificate.py` owns the smoke→validated gate
  (held-out Cd MAE p95 < 5%, strict `<`) — the only path to `"validated"`.
- `aero/vv/surrogate/compare_surrogate_cfd.py` — the surrogate-vs-CFD cross-check
  producing a `SurrogateVVReport` (per-target RMSE, Cd-within-5% verdict,
  applicability-envelope check). New CLI `aero vv surrogate`.
- `aero/cli.py` — `aero surrogate train --baseline domino --executor
  {runpod,local-ssh}` routes to the on-pod entrypoint
  `scripts/stage09_domino_train.py` (dvc pull → baseline + PC → cert → eight
  MLflow tags → checkpoint → surrogate_vv); cost-cap gated (Invariant 8).
- `containers/physicsnemo.{def,run.sh}` + `scripts/build_physicsnemo_sif.sh` —
  the PhysicsNeMo SIF wraps the NGC container
  `nvcr.io/nvidia/physicsnemo/physicsnemo:25.08` (pinned); the
  `aero[physicsnemo-cu12]` extra is populated (PyG + warp-lang).
- `scripts/_apptainer_sign.sh` — non-interactive Vault-fed SIF signer (ADR-012),
  fixing the over-SSH signing failure; the Stage-07/08 build scripts route through it.
- Pluggable DVC-remote storage backend (ADR-011): `conf/storage/{cloud,nas,minio}.yaml`
  + `aero-cloud`/`aero-nas` remotes in `.dvc/config` + the `- storage: cloud`
  default in `conf/config.yaml` — cloud-now → on-prem-NAS-later by config only.
- `docs/runbooks/stage-09-nas-parallel-cutover.md` — the TrueNAS-VM → dedicated-NAS
  parallel-cutover→re-IP runbook (preserves 192.168.2.100; ZFS-replicates the
  signing-key escrow).
- `ansible/roles/aero-buildah-storage/` + the `aero-apptainer` signing extension.
- `tests/stage_09/` — host-side tests: DoMINO seams, cert gate (both ways),
  taint propagation, PC speedup, surrogate-vs-CFD compare, storage switch.
- ADR-010 (DoMINO baseline surrogate), ADR-011 (pluggable storage backend),
  ADR-012 (non-interactive signing + Stage-09 cleanup).
- `aero/adapters/openfoam/{schemas,geometry,case_writer}.py` — NACA 0012
  **blunt-TE C-grid** (ADR-012 V&V hardening): `trailing_edge_thickness`/`n_te`
  split the singular sharp-TE vertex into a finite base + a base-wake wedge,
  targeting the +21% pressure-drag error (the NACA 0012 TMR xfail). Sharp TE
  stays the default for all other cases; the xfail flips on the Phase-3 cluster
  mesh-sweep. The `aero-cloud` DVC remote is now a RunPod network volume.

### Changed

- `aero/surrogates/_common/loaders/non_commercial/drivaernet_plus_plus.py` —
  `body_length_m` (`gt=0.0`) → `body_length_param` (sign-neutral; ADR-012
  option 3), unblocking the lite-mode schema. `dvc.yaml` drops the
  not-yet-buildable DrivAerNet++ `manifest.json` out.
- `containers/SHA256SUMS` + `SECURITY.md` — corrected the "all SIFs are signed" /
  "Vault not yet stood up" doc drift.
- The 7 xfail V&V tests now carry `[resolution-milestone: ...]` tags.
- Stages 01–09 cleanup pass: the JAX-Fluids `solver_version` provenance string now
  reflects the pinned commit (`v0.2.1+ac7c090f`, was the broken `v0.2.1` tag);
  CLAUDE.md footer + the SHA256SUMS physicsnemo placeholder + the handoff-template
  `model` field clarified; new `docs/operator/deferred-work-ledger.md` consolidates
  the hardware-gated backlog (the audit found zero design debt).

### CI

- `vv-scale-resolving.yml` — new weekly `surrogate-inference-smoke` job (DoMINO
  checkpoint degradation check; GPU-gated, non-required).

### Changed — Stage-09 close-out: optimizer-mission refocus (2026-06-10)

- **Mission refocus (ADR-013):** the platform is now a **hypothesis-driven aerodynamic
  shape/topology optimizer** (flapping-wing flagship; CFD as ground truth). The
  optimization loop is the mission (Stage 15 = thesis checkpoint), not backlog. Cut: the
  automotive surrogate zoo (DoMINO-on-DrivAerML as designed, Transolver/FIGConvNet/X-MGN,
  MoE), DPW-7/HLPW-5 (NASA TMR kept), the NeMo agent layer + literature miner (deferred
  indefinitely), riblet/channel-DNS (riblets demote to an example). SU2/PyFR/NekRS/JAX-Fluids
  frozen-optional (SU2 = post-v0.1.0 adjoint seed). **Stage-09 Phase-3 DoMINO training
  CANCELLED** ($67–191 avoided); DoMINO code + SIF + 353 GiB DrivAerML frozen, not deleted.
- `docs/handoff-bundle/00-MISSION-AND-SCOPE.md` (governing scope, reworked) +
  `README-handoff.md` (Stage 10–20 map) + `STAGE-10-vv-debt-and-validity-bar.md` (committed
  stage prompt — the new convention) + `archive/` (superseded planning docs).
- `docs/architecture/BRIEFING-architecture-review-for-independent-challenge.md` — filed as a
  partially-adopted reference.
- ADR-013 (optimizer-mission refocus), ADR-014 (budget tiers: $150/mo baseline, supersedes
  ADR-007's cap value), ADR-016 (FSI structural-solver strategy: deal.II/Nutils for
  Turek-Hron verification, CalculiX for the flexible-wing application).
- CLAUDE.md — mission rewrite + Hard Rules 12–17 (IMPROVEMENT-EXCEEDS-UNCERTAINTY,
  NO-SURROGATE-ON-FOREIGN-DATA, CFD-VERIFIED-OPTIMUM-ONLY, VALIDATE-AGAINST-EXPERIMENT,
  RESULTS-MUST-TRAVEL, SCOPE-GATE) + Stage-09.5 refocus block. README intro, CITATION.cff
  abstract/keywords, and the `pyproject.toml` description re-pointed to the optimizer mission.
- New rules `.claude/rules/{flapping-validation-ladder,optimization-integrity}.md`.
- `docs/operator/deferred-work-ledger.md` rewritten around the refocus.

### Proposed (constitution PR, 72 h review)

- ADR-015 + **CONSTITUTION Invariants 10 (IMPROVEMENT-EXCEEDS-UNCERTAINTY) and 11
  (NO-SURROGATE-ON-FOREIGN-DATA)** — proposed here; **ratified post-`v0.0.9`** after the
  72 h review (see [Unreleased]).

## [0.0.8] - 2026-05-30

### Added — Stage 08 (JAX-Fluids 2.x Differentiable Solver; Surrogate Plumbing)

- `aero/adapters/jax_fluids/` — the platform's **fifth** concrete solver and
  the **first differentiable** one. `JaxFluidsSolver(Solver)` with
  `JaxFluidsShockTubeSpec` (Sod's 1-D Riemann problem) +
  `JaxFluidsMeshFileSpec` (JAX-Fluids' native JSON case-pair); the
  `case_writer.write_shock_tube_case_files` emitter for the canonical
  HLLC + WENO5 + RK3 numerical setup; an embedded `run_case.py` driver
  the SIF executes. The additive
  `JaxFluidsSolver.differentiable_run(case, jax_grad_target)` method runs
  in-process against `jaxfluids`, bypasses the executor + cost-cap by
  design, and returns a typed `JaxGradientResult`. The `Solver` ABC is
  NOT amended (ADR-008 §D3).
- `aero/surrogates/__init__.py` + `aero/surrogates/_common/` — the
  surrogate scaffolding the Stage-09+ production models build on:
  `Surrogate` ABC + structural `SurrogateProtocol`, `Sample` /
  `TaintedSample` Pydantic discriminated union, `CertificateOfValidity`
  (strict pydantic, frozen) with `MetricQuantiles` (p50/p95/p99
  monotonicity) and `ApplicabilityEnvelope`, dual
  `validate(current_dataset_hash, now)` time + data gates, 180-day
  default lifetime, and `SurrogateProvenanceTags` composing the
  four-fold tuple with five surrogate-specific fields →
  `as_mlflow_tags()` returns the 8-tag dict logged on every training run.
- `aero/surrogates/_common/loaders/` — `DatasetLoader` structural
  protocol + per-loader `dataset_hash` helper; loader modules for
  AhmedML, WindsorML, and DrivAerML each parse a `manifest.json`.
- `aero/surrogates/_common/loaders/non_commercial/` — the structural
  quarantine subpackage (ADR-008 §D4). `DrivAerNetPlusPlusDataset`
  enforces three layers: constructor guard raises
  `LicenseAcknowledgmentRequired` without
  `acknowledge_noncommercial=True`, `__getitem__` yields
  `TaintedSample`, and `log_acknowledgment(run_id)` writes the MLflow
  audit trail.
- `aero/surrogates/baselines/` — three smoke surrogates: `MLPBaseline`
  (4-feature → Cd MLP), `FNOSmoke` (1-D single-block Fourier Neural
  Operator), `MGNSmoke` (PyG `MessagePassing` on a fixed 8-node chain
  graph). All three lazy-import torch / torch-geometric, produce
  `cert_status="smoke"` certs (NOT for publication), and refuse
  `predict()` without the cert. `MGNSmoke` demonstrates the
  tainted-sample flow when fed `TaintedSample`s.
- `aero/surrogates/_common/_dataset_pick.py` — `build_loader` dispatch
  helper used by the CLI; the DrivAerNet++ branch carries the
  `# non-commercial: justified` pragma the CI fence accepts.
- `aero/cli.py` — `aero surrogate train --baseline {mlp_baseline,
  fno_smoke,mgn_smoke}` subcommand that computes the four-fold tuple,
  runs `fit()` + `set_certificate()`, composes
  `SurrogateProvenanceTags`, sets all eight MLflow tags, and logs the
  cert JSON as the `certificates/<baseline>.json` MLflow artifact. The
  `--solver` enum gains `jax-fluids`; the solver-version, SIF basename,
  required-modules, and extras-hint tables extend accordingly.
- `containers/jax-fluids.{Dockerfile,def}` + `scripts/build_jax_fluids_sif.sh`
  — two-step OCI→Apptainer build on
  `nvidia/cuda:12.4.1-devel-ubuntu24.04` + Python 3.12, installing JAX
  + `jaxfluids` from `git+https://github.com/tumaer/JAXFLUIDS.git@
  JAX-Fluids-v0.2.1` (no PyPI package exists for JAX-Fluids).
- `containers/surrogate-smoke.{Dockerfile,def}` +
  `scripts/build_surrogate_smoke_sif.sh` — second new SIF (Torch 2.5
  + PyG 2.6 + mlflow + einops + h5py + scipy). Torch and JAX are NEVER
  in the same SIF (ADR-008 guardrail).
- `data/datasets/{ahmedml,windsorml,drivaerml,drivaernet_plus_plus}/` —
  per-dataset `reference.md` (citation + licence + source URL + mirror
  procedure + capacity guidance); `.dvc` pointer files land at PR-merge
  after the operator runs the download scripts on aero-build.
- `scripts/download_{ahmedml,windsorml,drivaerml,drivaernet_plus_plus}.sh`
  — operator-side mirror scripts. The DrivAerNet++ script requires
  `AERO_ACKNOWLEDGE_NONCOMMERCIAL=1` and refuses to start if TrueNAS
  `aero/datasets/` has < 1 TB free.
- `dvc.yaml` — populated with `ingest-{ahmedml,windsorml,drivaerml,
  drivaernet-plus-plus}` stages.
- `conf/surrogate/baselines/{mlp_baseline,fno_smoke,mgn_smoke}.yaml` —
  three Hydra-shape configs.
- `.github/workflows/non-commercial-fence.yml` — CI gate asserting
  every import of `aero.surrogates._common.loaders.non_commercial`
  under `aero/` either produces `non_commercial=True` in the same file
  or carries the `# non-commercial: justified` pragma. Greppable, no
  import-hook machinery.
- `docs/adrs/ADR-008-jax-fluids-and-surrogate-protocol.md` — six
  decisions bundled: D1 JAX-Fluids version pin (`JAX-Fluids-v0.2.1`),
  D2 licence-posture correction (MIT, not GPL-3), D3 differentiability
  seam (additive on adapter only), D4 DrivAerNet++ quarantine
  (three-layer defence), D5 cert expiry (6 months OR hash change),
  D6 GNN library choice (PyG).
- `tests/stage_08/` — 24 host-side tests pinning the Surrogate
  protocol guards, the DrivAerNet++ three-layer quarantine, the
  JAX-Fluids adapter surface (incl. the ABC-vs-adapter
  `differentiable_run` placement test), and the three baseline
  end-to-end fit→cert→predict flows (`@pytest.mark.slow`; skip when
  `aero[surrogate-smoke]` not installed).
- `tests/conftest.py` — four new session-scoped fixtures
  (`jax_fluids_sif_present`, `jax_fluids_extra_installed`,
  `surrogate_smoke_sif_present`, `surrogate_smoke_extra_installed`).

### Changed

- `pyproject.toml` — `aero[jax-fluids]` populated with `h5py>=3.10`,
  `jax[cuda12]==0.4.34`, `jaxlib==0.4.34`, `jaxfluids @ git+url@JAX-
  Fluids-v0.2.1`. New `aero[surrogate-smoke]` extra carrying
  `torch>=2.5`, `torch-geometric>=2.6`, `einops>=0.8`, `mlflow>=2.20`,
  `numpy>=1.26`. Base `pip install aero` (no extras) still imports
  cleanly without torch / jax / jaxfluids / pyg in `sys.modules` —
  PLATFORM-NOT-HUB invariant preserved (verified end-to-end in-session).
- `containers/SHA256SUMS` — comment header extended with
  `surrogate-smoke.sif` (alongside the pre-listed `jax-fluids.sif`).
  Actual SHAs land at PR-merge after the operator runs the build
  scripts (Stage-07 NekRS precedent).
- `.aero-stage` — `07` → `08`.
- `CLAUDE.md` — Stage 08 section appended; the certificate-of-validity
  pointer updates from "TBD in Stage 08" to the concrete
  `aero.surrogates._common.certificate:CertificateOfValidity.assert_current`
  reference.

### CONSTITUTION

- **Invariant 9 added** — `CERTIFICATE-OF-VALIDITY-REQUIRED-FOR-
  SURROGATE-INVOCATION`. Every `Surrogate.predict()` call (especially
  from the Stage-14 agent layer) is gated on a current
  `CertificateOfValidity.assert_current(current_dataset_hash, now)`. Both
  the time gate (`now < expires_at`, default 180 days) and the data
  gate (`current_dataset_hash == training_dataset_dvc_hash`) must hold.
  `CertExpired` on failure; agents fall back to a validated solver.

## [0.0.7] - 2026-05-20

### Added — Stage 07 (PyFR + NekRS GPU Adapters; First Cloud GPU Run)

- `aero/adapters/pyfr/` — the platform's third concrete solver: `PyFRSolver`
  with `PyFRTaylorGreenSpec` + `PyFRMeshFileSpec`, a host-side gmsh-MSH2 mesh
  emitter for the triply-periodic Taylor-Green cube, and a `solver.ini`
  writer that bakes in the Brachet 1983 analytic IC + the `[soln-plugin-
  integrate]` monitor that powers the dissipation-rate `TimeHistory`.
- `aero/adapters/nekrs/` — the platform's fourth concrete solver:
  `NekRSSolver` with `NekRSTaylorGreenSpec` + `NekRSCaseDirSpec`, host-side
  emitters for the Nek5000 `.box` / `.par` / `.udf` triplet, and a log-grep
  loader that parses `gradKE:` lines (rank-0-only) into the same typed
  `TimeHistory(monitor_name="dissipation_rate")` PyFR produces.
- `aero/adapters/_meshing/` — solver-agnostic host-side mesh emitters:
  `write_taylor_green_msh2` (numpy hex-cube, six periodic face physical
  groups, no gmsh host dep) and `write_taylor_green_box` (Nek5000 `.box`,
  all-periodic BCs).
- `aero/orchestration/cost_cap.py` — `CostCap` / `Ledger` / `LedgerEntry`
  with append-only persistence at `/etc/aero/runpod-ledger.json`,
  `check_budget(estimated_usd)` pre-launch gate, `record_launch` /
  `record_termination` with explicit `orphaned` state when terminate
  polling fails. Default cap: `$50/month` (env var
  `AERO_RUNPOD_MONTHLY_CAP_USD`).
- `aero/orchestration/runpod/` — `RunPodExecutor` satisfying the existing
  `Executor` protocol. Lifecycle: estimate cost → `cost_cap.check_budget`
  → `cost_cap.record_launch` → GraphQL `podFindAndDeployOnDemand` → SSH
  poll → `_ssh_exec` → `podTerminate` (in `finally:`) → poll for
  `desiredStatus=TERMINATED` → `cost_cap.record_termination`. GraphQL via
  `requests` (no vendor SDK); container image is a GHCR-mirror of the
  SIF.
- `aero/vv/scale_resolving/` — `TaylorGreenVortex` (Brachet 1983 Re=1600
  dissipation-rate reference, 10 % tolerance, peak_dissipation as the
  GCI metric) and `PeriodicHillLES` (Breuer 2009 re-attachment-length
  scalar; full pointwise profile compare deferred to Stage 12 with a
  fail-loud stub).
- `containers/pyfr.{Dockerfile,def}` + `scripts/build_pyfr_sif.sh` —
  two-step OCI-then-SIF build on `nvidia/cuda:12.4.1-devel-ubuntu22.04`,
  PyFR 1.15.0 from PyPI with `setuptools<70` (pkg_resources requirement).
- `containers/nekrs.{Dockerfile,def}` + `scripts/build_nekrs_sif.sh` —
  source build of NekRS v23.0 with OCCA + libParanumal kernels for
  CUDA sm_80/sm_89/sm_90; Make + serial-HYPRE-fallback handles the
  HYPRE ExternalProject ordering.
- `data/references/scale_resolving/{taylor_green,periodic_hill}/reference.md`
  — citation + digitisation runbook for the two reference datasets.
- `aero[pyfr]` extra (`h5py>=3.10`, `mako>=1.3`); `aero[nekrs]` extra
  (`meshio>=5.3`); new `aero[gpu-rental]` extra (`requests>=2.32`).
- `aero/cli.py`: `aero run/vv run --executor {local-ssh,runpod}` +
  `--solver {openfoam,su2,pyfr,nekrs}` + `--pod-type` + `--container-image`
  + `--projected-hours`; new `aero cost {show,clear-orphan}` subcommand.
- `tests/stage_07/` — 58 unit tests covering the protocol refactor, the
  cost-cap module (mocked tmpdir ledger), the RunPod executor lifecycle
  (mocked GraphQL), both new adapters' host-side surface, and the
  meshing helpers.
- `.github/workflows/vv-scale-resolving.yml` — new nightly workflow,
  gated on a `[self-hosted, gpu]` runner (Stage-13-provisioned; skips
  with a message until then).
- `docs/adrs/ADR-007-gpu-solver-adapters-and-cost-cap.md` — the four
  decisions: protocol refactor, PyFR + NekRS as third + fourth, minimal
  RunPod executor, local-ledger cost cap.

### Changed

- **Breaking:** `MeshHandle.n_cells` → **`n_elements`** (rename); new
  sibling `n_dof: int | None` for FR/SEM solvers. Catch-up edits in
  `aero/adapters/openfoam/solver.py`, `aero/adapters/su2/solver.py`,
  `aero/vv/_base.py` (the `BenchmarkResult` field is also renamed), and
  every test that asserts on the field. `aero/vv/mesh_sweep.py`'s
  `GridPoint.n_cells` keeps its GCI-domain naming and reads from
  `obs.n_elements`.
- **Breaking:** `SolveResult.cd` / `.cl` are now `float | None` (previously
  required). Airfoil V&V cases now `assert result.cd is not None` at the
  top of `evaluate()` — FAIL-LOUD per Invariant 2. Non-airfoil cases
  (Taylor-Green, periodic hill, future internal-flow / heat-transfer
  cases) leave them `None` and write their measurements to
  `SolveResult.scalars: dict[str, float]` (new field).
- **Breaking:** `SolveResult.history` is now a Pydantic discriminated union
  `ConvergenceHistory | TimeHistory` keyed on `kind`. Existing
  `ConvergenceHistory(iteration=..., residual=...)` constructors keep
  working (Pydantic defaults `kind="convergence"`). The new `TimeHistory`
  branch carries `(t, monitor, monitor_name)` for time-accurate solvers.
- `build_apptainer_exec` gains `gpu: bool = False` (appends `--nv` for
  GPU pass-through) and `mpi_n: int | None = None` (wraps the inner
  command in `mpirun -n N`). Defaults preserve every existing
  OpenFOAM/SU2 command string byte-for-byte.
- `aero/cli.py:aero run` no longer requires `cd`/`cl` to be present;
  it logs whichever scalar metrics are non-None plus everything in
  `solve.scalars`.

### CONSTITUTION

- **Invariant 7 amended** — TYPED-CONVERGENCE-HISTORY → **TYPED-SOLVE-HISTORY**.
  The discriminated union now covers both branches; case-specific scalars
  ride on `SolveResult.scalars`, not on `.attrs`.
- **Invariant 8 added** — **COST-CAP-ENFORCED-CLOUD-EXECUTION**. Every
  rented-GPU launch passes through `CostCap.check_budget()` *before* any
  spend; orphaned-termination ledger entries refuse further launches until
  an operator clears them via `aero cost clear-orphan`.

## [0.0.6] - 2026-05-19

### Added — Stage 06 (SU2 Adapter — Forcing the Abstraction)

- `aero/adapters/_base.py` — the generalised `Solver` ABC (template-method
  `prepare`, abstract `mesh`/`run`/`load`/`wall_distribution` seams) and the
  structural `SolverProtocol` the V&V harness types against; shared
  lifecycle handles `CaseDir` / `MeshHandle` / `ResultHandle`
  (`post_processing_host_path` → `output_host_path`); solver-neutral
  `SolveResult` + `ConvergenceHistory` + `WallDistribution`;
  `build_apptainer_exec` promoted from the OpenFOAM adapter.
- `aero/adapters/su2/` — the SU2 v8 adapter: `SU2CaseSpec` discriminated
  union (`SU2AirfoilSpec` + `SU2MeshFileSpec`), a native `.su2` structured
  quad mesh writer with geometric wall-normal clustering (airfoil O-grid,
  TMR flat plate, TMR bump), a compressible RANS `.cfg` writer (Roe for
  transonic / JST for subsonic), and `SU2Solver(Solver)`. The adapter
  consumes both the OpenFOAM TMR specs and the SU2-native specs so the
  Stage-05 TMR cases run through either solver unchanged.
- `aero[su2]` extra (`mpi4py>=4.0`, `meshio>=5.3`) — independent of
  `aero[openfoam]` (Stage-06 guardrail 3).
- `containers/su2-v8.{Dockerfile,def}` + `scripts/build_su2_sif.sh` —
  two-step OCI-then-SIF build (rootless buildah on `aero-build` source-
  compiles SU2 v8 with autodiff / Mutation++ / pysu2 / OpenBLAS; the SIF
  bootstraps from the OCI archive `%post`-filesystem-only).
- `aero/vv/transonic/` — the platform's first compressible V&V cases:
  `NACA0012Transonic` (M=0.7, AoA=1.49 deg, Cd vs AGARD-AR-138 /
  Schmitt-Charpin, 5% tolerance) and `OneraM6` (M=0.84, AoA=3.06 deg, Cp at
  η=0.44 vs Schmitt-Charpin / ONERA TR-1).
- `aero/vv/cross_solver_compare.py` — `compare_solvers` runs the same
  `BenchmarkCase` through both adapters; emits a `CrossSolverReport` (JSON
  + markdown) suitable for an MLflow artefact and the V&V dashboard.
- `aero run --solver {openfoam,su2}` and `aero vv run --solver ...`; per-
  solver required-modules check and `solver_version` MLflow tag.
- `tests/stage_06/` — protocol-satisfaction asserts for both adapters;
  mesh-writer, cfg-writer, SU2 CSV-parser unit tests; cross-solver compare
  shape tests. `tests/vv/test_tmr_*_su2.py` + `test_transonic_*.py` (cluster-
  bound).
- `.github/workflows/import-platform-only.yml` — Constitution
  Invariants 1/4 are now structurally enforced in CI.
- `.github/workflows/vv-transonic.yml` — nightly-only transonic suite.
- ADR-006 — the Solver-protocol-generalisation + SU2-adapter decisions.

### Changed — Stage 06

- **CONSTITUTION Invariant 7 — TYPED-CONVERGENCE-HISTORY** added (every
  solver's `load()` returns a typed `SolveResult` with a typed
  `ConvergenceHistory`; never a solver-native container or `.attrs` dict).
- `OpenFOAMSolver` refactored onto `Solver`; `load()` now returns
  `SolveResult` (was `xr.Dataset`). Numbers are bit-unchanged from Stage 05
  (no behaviour regression — Stage-06 guardrail 2).
- `vv-smoke.yml` installs `aero[openfoam,su2,provenance,vv,dev]` and runs
  the TMR suite through both solvers (per-solver readiness gated by the
  cluster fixtures).
- `aero/vv/_base.SolverLike` is now an alias of
  `aero.adapters._base.SolverProtocol` — one source of truth.
- `aero/vv/tmr/{flat_plate,bump_2d}.py` call `solver.wall_distribution(...)`
  instead of importing `extract_wall_distributions` directly (closes a
  PLATFORM-NOT-HUB leak).

### Status — Stage 06 (partial)

- The structural deliverables ship (protocol, adapter, container defs,
  V&V cases, cross-solver compare, CI).
- SU2 cluster validation against the TMR cases is the cluster follow-up
  (xfail-strict-false until the first cluster run lands); the SU2 SIF
  SHA256 lands in `containers/SHA256SUMS` after `build_su2_sif.sh` runs.
- ONERA M6 host-side 3D wing-slice extraction is flagged for a follow-up
  stage; the case fails loud until it lands.

## [0.0.5] - 2026-05-19

### Added — Stage 05 (V&V Harness Against NASA TMR)

- `aero/vv/` — the solver-agnostic V&V harness: `BenchmarkCase` / `SolverLike`
  protocols, the `BenchmarkResult` model family, and `BenchmarkRunner`
  (prepare → mesh → solve → evaluate → compare, logging the four-fold tuple
  with a `validation_tag`)
- `aero/vv/mesh_sweep.py` — `MeshSweep` and `grid_convergence_index`, an
  ASME V&V 20 / Celik (2008) Grid Convergence Index primitive
- `aero/vv/tmr/` — the NASA TMR cases (turbulent flat plate, 2D bump, NACA
  0012) and the `TMR_CASES` registry
- `aero/vv/dashboard.py` — the HTML V&V status dashboard (`docs/vv-dashboard.html`)
- `aero/adapters/openfoam/` — `tmr_specs.py`, `tmr_geometry.py`,
  `tmr_case_writer.py` (flat-plate / 2D-bump cases), `fields.py` (Cf/Cp wall
  extraction), `_foam_common.py` (shared FOAM helpers)
- `aero vv list / run / report` CLI; `aero vv run --mesh-sweep` for a GCI study
- `aero[vv]` extra (scipy); `data/references/tmr/` reference data
- `vv-required.yml` — the stage-gated, required V&V CI check; `vv-smoke.yml`
  promoted to the full NASA TMR suite with a PR-comment status post
- ADR-005 — the V&V harness decisions

### Changed — Stage 05

- The airfoil mesh is rebuilt as an eight-block multi-block C-grid (rectangular
  100-chord far field, explicit wake cut); the Stage-03 four-block O-grid is
  retired — `checkMesh` skewness drops ~17 → ~2.8 (ADR-005 supersedes ADR-003's
  O-grid decision)
- Resolved-wall turbulence treatment (`nutLowReWallFunction`); the four-fold
  MLflow run tag `stage` is now parametrised

### Known issues — Stage 05

- The three TMR case tests are `xfail`: NACA 0012 Cd is +21 % (trailing-edge
  pressure-drag resolution), the flat-plate Cf is ~7–15 % off the White
  correlation (the TMR CFD reference data could not be fetched — no network),
  and the 2D bump solve stalls on high-aspect-ratio cells. See the Stage-05
  handoff §6–§7. No tolerance was relaxed.

## [0.0.4] - 2026-05-19

### Added — Stage 04 (Provenance Backbone)

- `aero/provenance/four_fold.py` — the four-fold provenance contract:
  `compute_provenance` → `ProvenanceTuple` (`git_sha`, `dvc_input_hash`,
  `container_sif_sha256`, `config_hash`), fail-loud `ProvenanceError`
- `aero/provenance/mlflow.py` — `start_provenance_run`, logging the four-fold
  tuple as MLflow tags to the remote tracking server (supersedes
  `mlflow_basic.py`)
- `aero/provenance/db.py` — transactional Postgres mirror of the tuple into
  `mlflow_artifact_provenance`
- `conf/` — Hydra config tree; `aero run` composes a case and validates it
  through the strict `CaseSpec` boundary; `aero run --allow-dirty`
- `aero[provenance]` extra — mlflow, dvc[s3], boto3, hydra-core, omegaconf,
  psycopg2-binary, alembic; `uv.lock` committed
- `alembic` migration `004_provenance` — the `mlflow_artifact_provenance`
  mirror table; `db/provision/aero_databases.sql` (additive LXC 202 DDL)
- DVC initialized; `data/references/naca0012/naca0012.csv` moved to DVC
  tracking; `aero-minio` S3 remote on the MinIO sidecar
- Ansible roles `aero-vault` (LXC 217) and `aero-mlflow` (MinIO + MLflow +
  Vault Agent); `aero-vault` added to the inventory and the provisioner
- `tests/stage_04/` (48 hermetic + the slow `provenance-completeness` test);
  `.github/workflows/provenance-completeness.yml`
- `docs/adrs/ADR-004-four-fold-provenance-contract.md`,
  `docs/release/zenodo.md`, `docs/runbooks/stage-04-provenance-deploy.md`

### Deployed — Stage 04

- New LXC 217 `aero-vault` running HashiCorp Vault 1.20.4 (raft, TLS)
- MinIO + MLflow 3.12.0 + a Vault Agent on `aero-mlflow`, under systemd
- `aero_mlflow` + `aero_provenance` databases on the shared Postgres LXC 202
  (additive); the `004_provenance` migration applied
- Verified end-to-end: `aero run naca0012` logs all four provenance tags and
  the matching Postgres mirror row

### Changed — Stage 04

- `.pre-commit-config.yaml` — `check-added-large-files` exempts `uv.lock`
- `aero/provenance/mlflow_basic.py` removed (superseded by `mlflow.py`)

## [0.0.3] - 2026-05-19

### Added — Stage 03 (OpenFOAM Walking Skeleton)

- `containers/openfoam-esi.def` + `scripts/build_openfoam_sif.sh` — OpenFOAM-ESI
  v2412 solver SIF, bootstrapped from the digest-pinned
  `opencfd/openfoam-default:2412`, built/signed/recorded in `SHA256SUMS`
- `aero/orchestration/` — `Executor` Protocol + `ExecResult`; `LocalSSHExecutor`
  (short commands over SSH, long solves via `run_long.sh`)
- `aero/adapters/openfoam/` — analytic NACA 0012 geometry, strict pydantic
  schemas, a four-block O-grid `blockMesh` case writer, and `OpenFOAMSolver`
  (`prepare`/`mesh`/`run`/`load`)
- `aero/provenance/mlflow_basic.py` — interim MLflow logger (`git_sha`,
  `container_sif_sha256` tags; local `mlruns/`)
- `aero/cli.py` — `aero run naca0012 --executor local-ssh`, end-to-end
  (verified Cd ≈ 0.00875, within the ±25% walking-skeleton band of 0.0079)
- `aero[openfoam]` extra — pyfoam, ofpp, xarray, mlflow
- `data/references/naca0012/` — analytic geometry CSV + reference notes
- `tests/unit/test_openfoam_adapter.py`, `tests/stage_03/test_naca0012_smoke.py`,
  `tests/conftest.py` (the `--run-slow` gate)
- `docs/adrs/ADR-003-openfoam-walking-skeleton.md`

### Changed — Stage 03

- `scripts/run_long.sh` — accepts an optional `[user@]alias` target so jobs
  run as the LXC root (solver SIFs require it)
- `.github/workflows/vv-smoke.yml` — real NACA 0012 smoke test on a
  self-hosted `vv` runner (was a Stage 01 placeholder)

## [0.0.2] - 2026-05-19

### Added — Stage 02 (Proxmox Topology & Container Build Pipeline)

- `docs/architecture/proxmox-inventory-2026-05-16.md` — committed host inventory
- Seven `aero-*` LXCs provisioned (IDs 210-216, unprivileged Ubuntu 24.04,
  dual-NIC: LAN + private `10.10.10.0/24`) via `scripts/provision_aero_lxc.sh`
- `ansible/` — inventory, `site.yml`, three roles: `aero-base` (users, scoped
  sudo, ufw, baseline packages, node-exporter), `aero-apptainer` (pinned
  Apptainer 1.5.0), `aero-nfs-client` (NFS bind-mount symlinks)
- TrueNAS `aero/` NFS dataset — host-mounted at `/mnt/aero-nfs`, bind-mounted
  into build/dev/vv/mlflow at `/mnt/aero` (NFS subdirs: dvc-remote,
  mlflow-artifacts, datasets, containers)
- Apptainer SIF pipeline — `containers/_base.def`, `hello-world.def`,
  `scripts/build_base_sifs.sh`; `_base.sif` + `hello-world.sif` built, PGP-
  signed (key `682F6145…`), recorded in `containers/SHA256SUMS`
- `scripts/run_long.sh` — tmux-based long-running-job submit/poll helper
- `scripts/verify_stage_02.sh` — Stage 02 verification gate (30 checks)
- Interim `vzdump` backup job (aero LXCs only, daily 03:00, keep-7)
- `docs/adrs/ADR-002-proxmox-topology.md`; `docs/architecture/`
  `proxmox-topology.md`, `ssh-conventions.md`, `backup-interim.md`
- Hardened `.claude/hooks/block-dangerous-bash.sh` (pct/qm guard, protected
  host paths, shared-host SSH guard)

## [0.0.1] - 2026-05-17

### Added — Stage 01 (Scaffolding & Conventions)

- `LICENSE` — GPL-3.0 (canonical FSF copy)
- Governance: `CLAUDE.md`, `AGENTS.md`, `CONSTITUTION.md`, `CONTRIBUTING.md`,
  `SECURITY.md`, `CITATION.cff` (Zenodo DOI placeholder), `CHANGELOG.md`
- Repository layout per project brief: `aero/{adapters,surrogates,
  orchestration,vv,uq,provenance,agentic,literature}/` skeleton with
  per-subdir `.gitkeep`; `containers/`, `data/`, `ansible/`, `tests/`,
  `scripts/`, `docs/`
- `pyproject.toml` (uv-managed, PEP 621); base deps numpy/pydantic/typer/
  loguru/dvc; optional extras enumerated as placeholders (openfoam, su2,
  pyfr, nekrs, jax-fluids, physicsnemo-cu12, precice, gpu-rental, uq,
  agentic, literature, orchestration, dev, docs)
- `.pre-commit-config.yaml` with ruff, mypy (strict on `aero/`), gitleaks,
  validate-pyproject, large-file check, local pytest-unit hook, local
  docs-status-sync hook
- GitHub Actions: `lint`, `type`, `test`, `docs-sync`, `commit-lint`,
  `vv-smoke` (placeholder)
- `.github/CODEOWNERS`; `PULL_REQUEST_TEMPLATE.md`
- `.claude/` agent configuration: `settings.json` with hooks (PreToolUse
  guards, Stop handoff-existence check), `rules/`, `commands/`, `agents/`,
  `skills/`
- Templates: `docs/handoffs/_template.md`, `docs/adrs/_template.md`
- `docs/adrs/ADR-001-license-and-governance.md` — captures GPL-3.0 choice,
  branch protection ruleset, mypy strict-on-aero policy, commit conventions,
  solo-developer admin-bypass posture
- `scripts/check_handoff_exists.sh` (Stop-hook gate),
  `scripts/regenerate_status.sh` (README STATUS sync)
- `tests/unit/test_smoke.py` — first smoke test (import + version)
- Branch protection on `main`: PR required, status checks (lint/type/test/
  docs-sync/commit-lint), linear history, no force pushes, no direct pushes,
  CODEOWNERS 1-approval; `enforce_admins: false` for solo-admin self-merge
- Post-stage handoff: `docs/handoffs/STAGE-01-scaffolding-and-conventions-DONE-2026-05-17.md`

[Unreleased]: https://github.com/ernesto01louis/aero-research-platform/compare/v0.1.3...HEAD
[0.1.3]: https://github.com/ernesto01louis/aero-research-platform/compare/v0.1.2...v0.1.3
[0.1.2]: https://github.com/ernesto01louis/aero-research-platform/compare/v0.1.1...v0.1.2
[0.1.1]: https://github.com/ernesto01louis/aero-research-platform/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/ernesto01louis/aero-research-platform/compare/v0.0.20...v0.1.0
[0.0.20]: https://github.com/ernesto01louis/aero-research-platform/compare/v0.0.19...v0.0.20
[0.0.19]: https://github.com/ernesto01louis/aero-research-platform/compare/v0.0.18...v0.0.19
[0.0.18]: https://github.com/ernesto01louis/aero-research-platform/compare/v0.0.17...v0.0.18
[0.0.17]: https://github.com/ernesto01louis/aero-research-platform/compare/v0.0.16...v0.0.17
[0.0.16]: https://github.com/ernesto01louis/aero-research-platform/compare/v0.0.15...v0.0.16
[0.0.15]: https://github.com/ernesto01louis/aero-research-platform/compare/v0.0.14...v0.0.15
[0.0.14]: https://github.com/ernesto01louis/aero-research-platform/compare/v0.0.13...v0.0.14
[0.0.13]: https://github.com/ernesto01louis/aero-research-platform/compare/v0.0.12...v0.0.13
[0.0.12]: https://github.com/ernesto01louis/aero-research-platform/compare/v0.0.11...v0.0.12
[0.0.11]: https://github.com/ernesto01louis/aero-research-platform/compare/v0.0.10...v0.0.11
[0.0.10]: https://github.com/ernesto01louis/aero-research-platform/compare/v0.0.9...v0.0.10
[0.0.9]: https://github.com/ernesto01louis/aero-research-platform/compare/v0.0.8...v0.0.9
[0.0.8]: https://github.com/ernesto01louis/aero-research-platform/compare/v0.0.7...v0.0.8
[0.0.7]: https://github.com/ernesto01louis/aero-research-platform/compare/v0.0.6...v0.0.7
[0.0.6]: https://github.com/ernesto01louis/aero-research-platform/compare/v0.0.4...v0.0.6
[0.0.5]: https://github.com/ernesto01louis/aero-research-platform/compare/v0.0.4...v0.0.6 (no v0.0.5 tag was cut; this range covers it)
[0.0.4]: https://github.com/ernesto01louis/aero-research-platform/compare/v0.0.3...v0.0.4
[0.0.3]: https://github.com/ernesto01louis/aero-research-platform/releases/tag/v0.0.3
[0.0.2]: https://github.com/ernesto01louis/aero-research-platform/releases/tag/v0.0.2
[0.0.1]: https://github.com/ernesto01louis/aero-research-platform/releases/tag/v0.0.1
