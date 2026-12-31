# Deferred-work ledger (as of Stage 09, 2026-06-01; refocused 2026-06-10; refreshed Stage 21, 2026-10-12)

> Single source of truth for everything not-yet-done across Stages 01–09,
> grouped by **what unblocks it**. Born from the Stage-09 cleanup audit: the
> build is clean (zero design debt, all 9 CONSTITUTION invariants enforced, PR #14
> green), but the GPU + dedicated-NAS hardware is missing, so the remaining work
> is paced by hardware/cluster availability. This ledger keeps it visible.
>
> Per-stage detail lives in `docs/handoffs/STAGE-*-DONE-*.md`; decisions in
> `docs/adrs/`. Nothing here is "debt" — it's sequenced work waiting on a gate.
>
> **⚠ Optimizer-mission refocus (ADR-013, 2026-06-10).** The platform is now an
> aerodynamic shape optimizer (flapping flagship). The automotive surrogate path is
> **cut**: §2 DoMINO training is CANCELLED (struck through below, kept for the record);
> §4's old Stage 10–16 list is replaced by the Stage 10–20 map in
> `docs/handoff-bundle/README-handoff.md`. Frozen artifacts (DoMINO code,
> `physicsnemo.sif`, the 353 GiB DrivAerML subset) stay in place — **disk reclaim is a
> NEW propose-first item (§5) requiring literal `approved`.**

## 0. Host-side — operator-authorized cleanups (RESOLVED 2026-06-01)

Three clean-ups the auto-mode classifier (correctly) gated until explicit operator
sign-off, because they self-modify the agent's own controls / repo settings.
Operator approved; all three done:

- [x] **`.claude/hooks/block-dangerous-bash.sh`** no longer fails open without
  `jq` — it parses `tool_input.command` with `python3` (always present). Tested:
  `--no-verify`, `pct destroy`, and `ssh <shared-host> rm` all block (exit 2);
  benign + malformed input allow (exit 0).
- [x] **`.claude/rules/handoff-discipline.md`** + `docs/handoffs/_template.md`
  `model` field is now a placeholder (was hard-coded `claude-opus-4-7`).
- [x] **`non-commercial-fence` (check `fence`) promoted to a required status check
  on `main`** (8 required contexts now; the original 7 preserved). Verified via
  `gh api`. `provenance-completeness` deliberately NOT promoted (self-hosted
  runner — see §"Optional").

## 0b. Stage-12 CI required-check promotions (RESOLVED 2026-07-06, recorded Stage 13)

Stage 12 (ADR-020) added the two CONSTITUTION-invariant gates and (per the Stage-12
handoff §5) they were to be promoted to required checks after the Stage-12 PR merged.
**Both are now required** — verified via `gh api .../branches/main/protection/required_status_checks/contexts`
at the Stage-13 start (10 required contexts):

- [x] **`small-signal-gate — Invariant 10`** (IMPROVEMENT-EXCEEDS-UNCERTAINTY) — required,
  `ubuntu-latest` (runner-independent → required-safe).
- [x] **`data-origin-fence — Invariant 11`** (NO-SURROGATE-ON-FOREIGN-DATA) — required,
  `ubuntu-latest`.

**Fixed Stage 13:** `data-origin-fence` was **path-filtered** to `aero/surrogates/**`, so as a
*required* check it left its context unreported on any PR not touching surrogate paths — blocking
the merge indefinitely (hit on the Stage-13 PR, the first non-surrogate PR after Invariant 11
became required). Removed the path filter so the fast pure-host fence runs on every PR (matching
the un-filtered `small-signal-gate`). A required constitutional invariant should verify on every
change regardless.

## 1. Phase 2 — build host / CPU cluster (aero-build, aero-vv; NO GPU/NAS)

Critical path: SIF builds unblock Phase 3.

**Phase 2 COMPLETE (2026-06-02/03)** — ran on aero-build + the DrivAerML pull:
- [x] `physicsnemo.sif` built (apptainer-direct from NGC 25.08) + **signed**; SHA
  recorded. (The other 5 SIFs already existed from Stages 06–08.) Pin confirmed +
  bumped to `nvidia-physicsnemo==1.2.0` (ADR-010 amendment); redundant `%post` pip dropped.
- [x] **All SIFs signed + verified** (`apptainer verify`, 2026-06-03): nekrs,
  physicsnemo, jax-fluids, surrogate-smoke, pyfr, su2-v8, openfoam-esi — chain
  complete. (jax-fluids + surrogate-smoke re-signed; the rest were already signed —
  the Stage-09 "nekrs unsigned" audit note was WRONG. The signer's
  `AERO_SIGNING_PASSPHRASE` bug was fixed.)
- [x] DrivAerML surface subset pulled: **484 runs, ~353 GiB (STL + boundary VTP)**,
  DVC-tracked on the new `aero-nfs` local remote (`/mnt/aero/dvc-remote`).
- [x] Build scratch via `APPTAINER_CACHEDIR/TMPDIR` on local disk (physicsnemo is
  apptainer-direct — no buildah; apply `aero-buildah-storage` before any future
  buildah two-step SIF).

Deferred from Phase 2 (not build-blocking):
- [ ] **Vault signing-key migration** — signing works via the Stage-02 interim
  `signing.env`; migrate to Vault when convenient (ADR-012).
- [ ] **GHCR mirror** — optional; physicsnemo:25.08 is a public NGC image (see the
  Phase-3 runbook Step 2 for the image/registry-auth choice).
- [ ] `dvc[s3]` on the venvs — only for Phase-3 *cloud* staging (the on-prem pull
  used a local remote).

Separate **V&V-hardening** track (CPU cluster; NOT a build task — was mis-bucketed here):
- [ ] SU2 + transonic cluster V&V → un-xfail `tests/vv/test_tmr_*_su2.py` +
  `test_transonic_naca0012.py` as cases pass (never relax tolerances).
- [ ] V&V reference-data digitization: Taylor-Green dissipation (Brachet 1983),
  ONERA M6 Cp (Schmitt-Charpin). Until present those cases raise `BenchmarkError`.

## 2. Phase 3 — GPU (RunPod) + data staging (operator-approved budget)

> **Turnkey procedure: `docs/runbooks/stage-09-phase-3-domino-training.md`** — the
> real PhysicsNeMo 1.2.0 DoMINO API + the `PhysicsNeMoDominoEngine` wiring spec +
> image/registry-auth + data staging + the training command + post-run un-xfail/tag.

**CANCELLED per ADR-013 (2026-06-10) — struck through, kept for the record:**
- ~~Stage the DrivAerML subset to the `aero-cloud` RunPod network volume.~~
- ~~Smoke baselines (MLP/FNO/MGN) on RunPod.~~
- ~~**DoMINO training** (multi-day H100 ≈ $67–191).~~ *(automotive path cut; no spend.)*
- ~~DrivAerNet++ lite manifest builder `_LAYOUT` population; full-mode (10.6 TB) pull.~~

**SURVIVES — moved to Stage 10 (V&V debt go/no-go):**
- [ ] **NACA 0012 blunt-TE cluster mesh-sweep** → confirm mesh VALID + Cd within 3% →
  un-xfail `tests/vv/test_tmr_naca0012.py` (the collapsed base-wake wedge may need
  iteration — see handoff §11). *(Was mis-coupled to the surrogate stage; it is
  V&V-hardening. Now a Stage-10 deliverable.)*

**Optional infra-validation (demoted; not on the optimizer path):**
- [ ] First paid H100 PyFR run (Taylor-Green; ~$0.62) — only as a cloud-path liveness
  check if/when a GPU run is needed; smoke runs are Invariant-11-exempt.

**Tag:** v0.0.9 is recommended at the Stage-09 close-out (handoff §14) on the operator's
literal `approved` — no longer gated on training evidence.

## 3. Phase 4 — dedicated NAS (hardware purchase)

- [ ] Execute `docs/runbooks/stage-09-nas-parallel-cutover.md` (parallel cutover →
  re-IP, preserving 192.168.2.100; ZFS-replicate incl. the `.keyring-escrow`).
- [ ] Flip `conf/config.yaml` default `storage: cloud → nas`; verify a DVC
  round-trip against the TrueNAS-SCALE S3 app.
- [ ] Full-mode DrivAerNet++ + DrivAerML on-prem once capacity allows.

## 4. Future stages (10–20) — see the re-aimed map

The original Stage 10–16 list (automotive zoo, DPW/HLPW, multi-cloud router, NeMo agent,
literature miner) is **superseded by ADR-013.** The current map is
`docs/handoff-bundle/README-handoff.md` (Stage 10–20): V&V debt go/no-go → moving-mesh +
unsteady → UQ core → transition → rigid flapping → **parametric optimization (thesis
checkpoint)** → surrogate-accelerated optimization → geometry ingestion → preCICE FSI →
flexible flapping → flexible-flapping optimization + v0.1.0. **Deferred indefinitely:** NeMo
agent layer, literature miner, MoE, DPW/HLPW, riblet DNS.

## 5. NEW — propose-first / acquisition items (post-refocus)

- [ ] **DrivAerML ~353 GiB disk reclaim** — propose-first, requires literal `approved`.
  The 484-run subset on the `aero-nfs` remote is frozen (ADR-013); ~369 GB free on TrueNAS,
  so there is real pressure, but removal touches `SHA256SUMS`/DVC and is not automatic.
- [ ] **Flapping reference-data acquisition** (DVC-tracked under `data/reference/`, per
  owning stage): McCroskey + Heathcote-Gursul → Stage 13; Dickinson + Wang-Birch-Dickinson
  → Stage 14; **Turek-Hron tabulated → CLOSED at Stage 18** (geometry + CFD1/2/3 values,
  `data/references/fsi/turek_hron_fsi3/`; the FSI3 *displacement* data is Stage 19's);
  Blasius / low-Re cylinder Strouhal → Stage 10.
- **Post-v0.1.0 named sequence (committed, further out):** adjoint shape/topology
  optimization (DAFoam v5 + SU2 adjoint — SU2 frozen-optional, re-activated here) →
  generative / true-topology proposers.

## 6. NEW — audit-ledgered items (2026-07-10, ADR-025)

From the 2026-07 external-audit reconciliation (`docs/review/2026-07-audit-reconciliation.md`);
the adopted-now items landed as the ADR-025 anti-surrogate-exploitation stack. These are the
explicitly-deferred remainders, each with its unblocking condition:

- [ ] **MC-dropout uncertainty basis** — the `basis` Literal in `SurrogatePrediction` /
  `UncertaintyCalibration` reserves `"mc_dropout"`; a producer needs member-internal dropout
  support (torch-side). Unblocked by: a Stage-16+ member architecture that wants it (deep
  ensembles are the default; ADR-025 option c).
- [ ] **Anisotropic (per-dimension) trust-region radii** — `TrustRegionState.radius` is a
  scalar L-infinity half-width. Unblocked by: Stage-16 evidence that design variables have
  wildly different objective sensitivities.
- [ ] **Std recalibration (temperature scaling)** — if a Stage-16 ensemble's held-out
  coverage drifts outside the promotion band, rescale stds on the calibration split rather
  than discarding the ensemble. Unblocked by: observed miscalibration in a real campaign.
- [ ] **Differentiable trilinear FFD (PyTorch)** — enables gradient-based optimization
  through a differentiable surrogate (audit item 10). Premature for Stage 15's ≈2–6-var BO;
  natural entry at Stage 16+ or with the post-v0.1.0 adjoint sequence (§5).
- [ ] **Generic external-aero autogen template** (arbitrary-STL domain sizing, BCs,
  snappyHexMesh/cfMesh, k-ω SST, y+ strategy, forceCoeffs) — the audit's "self-generated
  CFD factory" for arbitrary geometry families. Owned by **Stage 18 post-renumbering**.
  **Progress (Stage 18):** the STL→ingestion-gate→snappy→checkMesh-gate→forceCoeffs
  pipeline exists for quasi-2D channel cases (`ExternalGeometrySpec`, ADR-033/034).
  Open remainder: 3D domain auto-sizing, external-aero BC templates, turbulence/y+
  strategy selection (the Stage-18 anchor is laminar).
- [ ] **SU2 adjoint classical-ASO benchmark** — audit item 13; already the committed
  post-v0.1.0 sequence in §5 (DAFoam v5 + SU2 adjoint). Cross-referenced, not duplicated.

## Stage 17 (surrogate-accelerated optimization) — carried forward

- [ ] **Fair-test surrogate-speed-up experiment (reduced prior / higher-DV)** — the Stage-17
  pre-registered speed-up comparison was DEGENERATE: the 42-solve own-CFD corpus already
  contained designs past the +22.2 bar, so the surrogate arms did 0 marginal search while
  direct-CFD BO reached the bar from scratch in 4–7 evals. The meaningful test trains the
  surrogate on a prior that does NOT already solve the problem (exclude the past-bar region)
  and/or moves to a higher-DV space where direct BO is not already ~5-eval-efficient, giving
  the surrogate genuine acceleration headroom. Unblocked by: Stage 18 arbitrary-geometry /
  higher-DV shape spaces.
- [ ] **Balanced flywheel growth / corpus curation** — re-training on `corpus_v2` (base + 16
  exploit-clustered exploratory infill points) REFUSED promotion (held-out ld_mae p95 2.62 >
  2.5): exploit-heavy growth over-concentrates the training distribution and degrades global
  calibration. A curation policy (explore/exploit ratio, coverage-preserving subsampling, or
  down-weighting clustered near-optimum points) should govern how infill grows the certified
  corpus. Unblocked by: a stage that runs the loop long enough to accumulate real infill.
- [ ] **Content-addressed dataset hash** — `dataset_hash` is a DVC *sync-state* fingerprint
  (`dvc status -c`), so it detects out-of-sync tracked state, not corpus content, and the
  in-loop Invariant-9 data gate is near-tautological when the cert is re-issued every
  iteration against the same file. A content hash (sha256 of the corpus bytes) would make the
  data gate detect content tampering. Unblocked by: none — a small, self-contained change.
- [ ] **Direct-arm evals into the corpus** — `EvalRow` (speed-up traces) does not carry the
  four-fold provenance tuple, so only surrogate-loop evals flow into `corpus_v2`; the direct
  arms' 16 own-CFD solves are stranded in their bundles. Thread the four-tuple through
  `EvalRow` so every own-CFD eval can join the flywheel.

## Stage 18 (arbitrary-geometry ingestion) — carried forward

- [ ] **Promote the mesh fallback ladder into the V&V runner** — `aero vv run` executes
  external-geometry cases single-shot (`OpenFOAMSolver.mesh`, no ladder, no checkMesh
  gate); the ladder lives in the campaign driver (`mesh_with_ladder`). Promotion means
  `BenchmarkRunner._drive` (or a mesh-strategy seam) gates every V&V mesh. ADR-034
  Consequences. Unblocked by: none — a contained refactor.
- [ ] **Vertex-manifoldness (bowtie) check** in `aero/geometry/quality.py` — v1 checks
  edge-manifoldness + orientation + intersections (the mesher-relevant modes); a
  bowtie vertex (two fans sharing only a vertex) passes. ADR-033 Consequences.
- [ ] **3D (non-slab) external-geometry mode** — `ExternalGeometrySpec` is quasi-2D
  (one-cell slab); 3D needs volumetric refinement levels (breaking the slab trick),
  layer strategy, and a mesh-cost budget model. Needed by the flapping-wing geometry
  on-ramp.

## Optional / low-priority

- Promote `provenance-completeness` to a required check **only** once the
  self-hosted `vv` runner is reliably online (a required check on an offline
  runner blocks all PRs — why it's currently gated).
- Decide the non-root `apptainer exec` posture (run-as-root vs privileged LXC) —
  document in an ADR (Stage-02 §6; not blocking).

## Stage 19 (preCICE FSI core) — new items

- **Stage-11 moving-mesh PSS gate: enable the cumulative bound (needs discard-first).**
  The cumulative linear-trend bound now lives in the shared
  `aero/postprocess/cycle_detection.py` (ADR-019 amendment, Stage 19) and is COMPUTED and
  reported by `_load_moving` / `_load_flapping`, but those paths do NOT gate on it.
  Reason, measured: they segment from t=0 and let the adjacent-drift scan pick the tail,
  which can include transient cycles; re-analysing 107 surviving historical runs with the
  bound enabled flipped 56, and real drift could not be separated from that artifact.
  Enabling it safely requires adopting Stage-19's unconditional-discard-then-analyze
  discipline first (discard the start-up transient, THEN segment + gate), which changes
  tail selection and hence historical verdicts. Do it per-owning-stage (11/13/14) with
  re-runs of the affected cases; the surviving force histories are under
  `/mnt/aero-nfs/runs/{plunging_airfoil_hg2007,oscillating_cylinder_lockin}-*`.
- ~~**CalculiX SIF not built.**~~ **CLOSED in Stage 20 (`bc1384a`).** `calculix-precice.sif`
  was built, then rebuilt on calculix-adapter v2.20.2; `calculix-precice-adr045.sif` is the
  solid container of record. Both digests are in `containers/SHA256SUMS`.
- **The `aero[precice]` extra is exercised only inside the SIF** (by `solverdummy`). If a
  host-side in-process participant ever lands, revisit what the extra is for.
- **`_txt_table` treats any short final row as a partial write.** Correct for a live
  preCICE file; a file truncated by something else would read as one silently dropped row.
- ~~**The README STATUS generator cannot express "stage complete, not yet tagged"**~~
  **CLOSED in Stage 20 (`40503e6`).** The generator now writes "(not yet tagged)" when the
  handoff's `stage_tag` does not exist.

## Stage 20 (flexible flapping FSI) — NO-GO on infrastructure; carried by ADR-046

- **Flexible-flapping optimization is DEFERRED past v0.1.0** (ADR-046 S4). It re-enters only
  under S5: a NEW ADR that names the infrastructure fix, plus the operator's word. No Stage-20
  lever is retried, and the four B-sentinels stay permanently unfilled.
- **`moving-vv` is known-failing** (ADR-049 H-20). Its last five scheduled runs (2026-09-13 to
  2026-10-11) failed. The latest is `plunging_airfoil_hg2007` timing out at the 14 400 s
  `run_long.sh` ceiling (`pimpleFoam` rc=124). Raising the ceiling, or a compute fix, is the
  operator's decision (O-16). Only read-only triage of the run logs is in scope.
  **Stage 23 (2026-10-21):** from 2026-10-18 the job stopped measuring at all. The Stage-21 H-09
  dispatch-input guard (`f52c5b3`, #49) refused the empty input of every scheduled run in ~14 s
  (run 39105845993). Stage 23's first PR validates the input as one string; the job is expected
  to fail honestly again on `plunging_airfoil_hg2007`'s 14 400 s ceiling, with the cylinder
  measured (operator, 2026-10-21: keep both default cases).
  **CLOSED in Stage 24 (`ffc860f`, #92):** the weekly job keeps only the lock-in cylinder. The foils run under their own
  compute plan.
- **Stage 18–20 records are not crated at v0.1.0** (O-22). A later ADR can crate them additively.

## Stage 21 (release) — OUT list and findings

The closed hardening list is in ADR-049 R4. These are OUT, with their destinations:

| ID | Item | Why out / destination |
|---|---|---|
| O-01 | Stage-11 PSS S3/S5 backfill | needs re-runs |
| O-02 | Mesh fallback ladder / checkMesh gate in the V&V runner | behaviour change; needs cluster verification (Stage 18 item above) |
| O-03 | Bowtie vertex check | new quality gate (Stage 18 item above) |
| O-04 | 3-D external geometry | feature (Stage 18 item above) |
| O-05 | Fair-test speed-up | new campaign (Stage 17 item above) |
| O-06 | The 393² rung (Stage-17 thesis-grade) | 10–14 days of compute |
| O-07 | ~~Content-addressed `dvc_input_hash`~~ | **CLOSED in Stage 23 (`3b02461`, #81; ADR-052).** `declared-dvc-pointers-md5/v1`; CONSTITUTION Invariant 3 item 2 amended |
| O-08 | ~~Re-hash the SIF at launch~~ | **CLOSED in Stage 23 (`07937a4`, #80; ADR-053).** `sif-sha256-verified-at-launch/v1`; exit 86 → `ProvenanceError` |
| O-09 | RunPod `StrictHostKeyChecking=no` | frozen GPU path; documented in SECURITY.md |
| O-10 | Claude hook changes (Stop-hook path via `$CLAUDE_PROJECT_DIR`; fail-closed Bash hook) | operator-only |
| O-11 | PyPI (`aero` is taken; the jaxfluids git reference blocks upload) | distribution-name ADR |
| O-12 | A docs site | operator choice; SCOPE-GATE |
| O-13 | Backfilled Releases v0.0.8–v0.0.20, or a v0.0.5 tag | would mint stale-metadata DOIs |
| O-14 | Container-image licence scan / SBOM | outside the Python lock |
| O-15 | A full Python 3.13 test leg | only the crate reader runs on 3.13 |
| O-16 | A `moving-vv` compute fix | no compute this stage |
| O-17 | `enforce_admins` | deadlocks with a sole code owner; `release_readiness.py --online` substitutes |
| O-18 | Platform markers on the jax-fluids NVIDIA wheels | frozen GPU extra |
| O-19 | actionlint / zizmor | the workflow-hygiene test covers the key rules |
| O-20 | A coverage threshold | — |
| O-21 | Stage-13 crates | schema drift; refused by the legacy import, never "fixed" |
| O-22 | Crates for Stages 18–20 | additive ADR later |
| O-23 | Re-certifying the Stage-17 surrogate | compute. The certificate expires 2027-01-20 and every crate states it. |
| O-24 | Ephemeral runners, CodeQL, tag rulesets | operator settings |

New findings during Stage 21 (not release-blocking):

- [ ] **pip-audit reports known advisories in the locked versions.** On 2026-10-12: 161
  advisories across 20 packages, mostly transitive (aiohttp, anyio, asyncssh, cryptography,
  diskcache, dulwich, fsspec, gitpython, hydra-core, mlflow, multidict, pillow, pyasn1,
  pydantic-settings, setuptools, sqlparse, starlette, urllib3, virtualenv, werkzeug). A lock
  refresh is its own change: re-run the licence `refresh`, re-verify, and run a FULL vv-required.
  The job is informational (`dependency-licences.yml`).
- [ ] **The external RO-Crate validator's Process Run Crate profile is still 0.5** (RO-Crate 1.1),
  so the PRC 0.6 MUSTs are checked in-repo (`aero/crate/conformance.py`). Re-check when
  roc-validator ships PRC 0.6.
- [ ] **H-34: path-safe preCICE directory fields** (ADR-049 P2, not done at Stage 21).
  - Add a simple-name pattern (no `.`/`..`, only `[A-Za-z0-9._-]`) to the workdir / tutorial /
    participant-dir fields in `aero/adapters/precice/case.py`, and `shlex.quote` at the
    solver's shell line.
  - Every committed value is a simple name, so `config_hash` is unchanged.
  - It touches `aero/adapters/**`, so it needs a FULL vv-required run.
- [ ] **H-35: 3MF zip caps** (ADR-049 P2, not done at Stage 21). In `aero/geometry/threemf.py`:
  - at most 10 000 entries;
  - at most 512 MiB per part;
  - a compression ratio of at most 200;
  - refuse `..` and absolute member names.

  It touches `aero/geometry/**`, so it needs a FULL vv-required run.
- [x] **`scripts/regenerate_status.sh` has no unit test** for complete-untagged, complete-tagged or
  an empty `next_stage`. It is exercised only by the required docs-sync job. **Done in Stage 22**
  (ride-along): `tests/unit/test_regenerate_status.py` covers all three, plus partial/blocked,
  the lexicographic pick, `--check` drift and the bootstrap message.
- [x] ~~CONSTITUTION Invariant 8's `default 50.0` parenthetical~~ (noted at Stage 10). This was
  already fixed: Invariant 8 reads `default 150.0`, raised from 50.0 by ADR-014. Nothing to carry.

## Stage 22 (an honest V&V report) — findings carried forward

Found by the Stage-22 workflow audit (ADR-051 deliverable 4). Stage 22 makes each of them
visible; it fixes none of the physics or solver problems.

- [ ] **SU2_CFD dies at startup on `aero-build` for every case** ("solver failed (rc=1)"; the
  2D bump through SU2 uses an analytic mesh and fails the same way, so it is not the ONERA mesh).
  **Diagnosed by the Stage-22 dispatch (run 38891472030):** `MPI_Init` fails with
  `mca_bml_base_open() failed` / "Not found" for framework `btl`, component `sm`. The SU2 SIF ships
  Open MPI 4.1.6, whose shared-memory BTL is `vader` (`ompi_info` lists `ofi, openib, self, tcp,
  vader`), so the adapter's Stage-06 override `OMPI_MCA_btl=self,sm`
  (`aero/adapters/su2/solver.py`) names a component that does not exist. Likely fix:
  `self,vader`, verified by a `vv-transonic` dispatch before it is believed (a FULL `vv-required`
  run, since it touches `aero/adapters/**`). SU2 is frozen-optional (ADR-013), so this is fixed
  only if the operator invests in the SU2 stack.
- [ ] **`OneraM6.evaluate()` always raises**: the eta = 0.44 chordwise Cp slice on the 3D wing
  surface is unimplemented (`aero/vv/transonic/onera_m6.py`). The case cannot pass or fail on a
  real comparison until it exists. SU2 stack, frozen-optional.
- [x] **A failed solve logs nothing to MLflow.** `BenchmarkRunner._drive` raised before `_log`, so
  the report could not show a crash. **CLOSED in Stage 24 (`ffc860f`, #92):** it is logged as `fail` with a reason
  and no measured value.
- [x] **`bump_2d` has no gated run,** only 369 `-sweep` runs. **CLOSED in Stage 24:** it ran through `aero vv run`
  (`92b434e7…`, `fail`). It still has no single-grid V&V test in CI.
- [ ] **The bump GCI sweep XPASSed** on the 2026-10-15 nightly (`xfail(strict=False)`). Whether its
  documented convergence concern still holds is Stage 25's question; the marker was not touched.
- [ ] **`vv-scale-resolving` names two test files that never existed**
  (`tests/vv/test_taylor_green_{pyfr,nekrs}.py`), and no `gpu` runner exists. The job fails loudly
  on dispatch (H-19). PyFR stack, frozen-optional.
- [ ] **A bare `dvc pull` can never succeed in this repository**: it also targets the DrivAerML
  dataset, which lives on the `aero-nfs` remote (ADR-011), not the default `aero-minio`. Every pull
  in CI is now targeted. Stage 23's content-addressed `dvc_input_hash` (O-07) must define inputs
  per case, across remotes.
- [ ] **`vv-smoke` floods the V&V experiment** (four runs per push; 18 in one day). The report no
  longer has a window, but the history listing and the MLflow UI do. Consider a separate smoke
  experiment or tag. Not taken up in Stage 24.

## Stage 23 (provenance you can trust) — findings carried forward

- [ ] **MLflow's MinIO account on aero-mlflow inherits the root user's rights** (read 2026-12-24).
  Limit it to the bucket `aero-mlflow`; its key lives in Vault, so that waits for Vault to be
  unsealed. The DVC account had the same rights and is replaced: `scripts/rotate_dvc_key.py` ran on
  2026-12-25, and its successor may only use `aero-dvc`. Still open there: the Vault copy
  (`aero/minio/dvc-sa`), the `aero-nas` keys, and deleting the disabled account.
- [ ] **19 historical stage drivers refuse to run** (ADR-052/053; PR 5 of Stage 23). They predate the
  typed tuple and would record runs whose terms they cannot state, so each calls
  `aero.provenance.four_fold.refuse_unported_driver` before it records anything (exit 4):
  `stage09_domino_train`, `stage12_cylinder_gci`, `stage12_reportable`, `stage13_gci`,
  `stage13_reportable`, `stage14_gci`, `stage14_flapping_vv`, `stage14_reportable`,
  `stage15_airfoil_opt`, `stage15_grid_order`, `stage16_grid_cert`, `stage16_relaxed_cert`,
  `stage16_urans_cert`, `stage17_corpus`, `stage17_speedup_arm`, `stage17_speedup_report`,
  `stage19_turek_hron_fsi3`, `stage20_calculix_smoke` and `stage20_hg2007_flexible_foil` (the last
  refuses at its provenance call, so its pinned Stage-20 refusals still fire first). **Port on
  demand**: declare the inputs, take the tuple from `compute_provenance`, delete the refusal, and
  move the script into `PORTED_DRIVERS` in `tests/unit/test_provenance_v2.py`. Ported:
  `stage11_moving_vv` (weekly CI) and `stage18_turek_hron` (the end-to-end proof's fallback).
- [ ] **The paths that cannot guard a launch are refused** (ADR-053; PR 6 of Stage 23), exit 4:
  `aero run|vv run --executor runpod` (the pod runs the OCI image, so no SIF exists to hash; reviving
  it needs an OCI pull-by-digest scheme); `aero surrogate train` (the smoke baselines train in-process
  and would record `surrogate-smoke.sif` unlaunched, and the frozen DoMINO launch has no guarded
  path); `scripts/stage20_numerics_screen.py` (it launches with no run tuple); and the ADR-045
  restart of `stage20_hg2007_flexible_foil.py` (`_launch_tuple`: a Stage-20 run has only the legacy
  tuple, and pinning from it would relabel it). `JaxFluidsSolver.differentiable_run` records no tuple
  at all, so it claims no container (pinned by a test). **Port on demand**, as for the drivers above.
- [ ] **Staging reads only git-tracked files and declared DVC outputs** (ADR-052; PR 7 of Stage 23).
  Consequences, each refused loudly: the Stage-18 pre-flight (`stage18_turek_hron.py --preflight`)
  stages a box STL from a temp directory, outside the checkout; an arbitrary user STL must be
  committed to git or DVC and declared before it can be meshed; the frozen PyFR/NekRS mesh-file
  cases read assets in neither git nor DVC (absent from the checkout anyway). Trigger: the first
  external-geometry run on a user surface.
- [x] **The 30-min default executor ceiling sat on the cylinder case's runtime.**
  `cylinder_strouhal_re100` solves in about 29 min on an idle aero-build and timed out (rc 124)
  while another V&V job shared the host (PR #79's first FULL run, 2026-10-21). **Fixed in PR 6 of
  Stage 23:** the V&V conftest's executor has a 45-min ceiling (a ceiling, never a tolerance).
  Still open: both `vv` runners solve on the one aero-build, so two V&V jobs always share it.
- [ ] **The launch guard's residual gap** (ADR-053): it proves the SIF held the recorded bytes when it
  was hashed, not that apptainer then read the same bytes (a sub-second TOCTOU window). Complements:
  verify the SIF signature at launch, or an execution-control list. Trigger: a solve host shared with
  anything that could rewrite `/opt/aero/containers/` mid-launch.
- [ ] **`aero.vv.cross_solver_compare._drive_solver` solves each case twice**: `runner.run` logs it,
  then `runner._drive` re-solves it only to recover the raw measured values. Since Stage 23 both
  solves are guarded, but the second costs a full solve. Return the measured values from `run`.
- [ ] **No new-semantics payload exists yet.** `ReportableResult`, `OptimizationResult.cfd_verified`,
  `CorpusRow` and crate format v1 accept only the legacy `ProvenanceTuple`, so no run recorded under
  the Stage-23 schemes can become a reportable result, an optimization report, a corpus row or a
  crate until a **crate-format-v2 ADR** (which also amends Invariant 13's "format v1"). Trigger:
  before any new-semantics result is reported outside the repository.
- [ ] **The surrogate training paths and DoMINO stay sync-state.** `dataset_hash` and the certificate's
  `training_dataset_dvc_hash` (Invariant 9) keep the ADR-004 meaning; `.dir` and `dvc.lock` outputs
  are not declarable under `declared-dvc-pointers-md5/v1`. Both need their own ADR, the first before
  the Stage-17 certificate is renewed (expires 2027-01-20).
- [ ] **The Turek-Hron specs embed an absolute checkout path** (`surface_source`, `archive_path`), so
  their `config_hash` differs between checkouts of one commit. Fixing it moves `config_hash`.
- [ ] **`tests/stage_*` runs in no CI job.** `tests/stage_04/test_hydra_config.py` has been stale since
  `CaseSpec` gained `section`; Stage 23 ported its provenance contract into `tests/unit`.

- [ ] **orjson 3.13.0 (PYSEC-2026-4403 to 4406) and pillow 13.0.0 (CVE-2026-137940) have no fixed
  release** (2026-12-24). The informational `pip-audit` job stays red on them. Refresh with
  `uv lock -P` when a fix exists. No waiver: the waiver set is an operator decision.
- [ ] **ufw and nftables race at boot on every aero LXC.** `nftables.service` flushes the whole ruleset;
  when that lands inside ufw's start, the container drops all inbound traffic (aero-dev, 2026-12-17
  and 2026-12-20; Stage-23 handoff §6). Fix in the `aero-base` Ansible role: order `ufw.service`
  after `nftables.service` with a systemd drop-in, or disable nftables, whose ruleset is empty.

## Stage 24 (run the registry) — findings carried forward

- [ ] **GPU support** (the operator's wish, 2026-12-31: "in the future someday"). No stage owns it yet.
  - **Today:** the OpenFOAM container has no GPU solver, so no case of the active stack can use one. PyFR, NekRS and
    JAX-Fluids can, but they are frozen (ADR-013), and so is the surrogate training that would gain from it.
  - **When it pays:** on 3-D cases with millions of cells. The present cases have fewer than 100 000 cells and run on one
    core each; copying the matrices to a card would eat the gain.
  - **Two routes:** (a) a second OpenFOAM container with a GPU solver for the pressure equation (PETSc or AmgX); (b) thaw the
    PyFR stack, which runs on the GPU throughout.
  - **Before either:** an ADR; one of our own cases timed on card and CPU; a check that single precision is good enough if the card is a
    consumer one, because those are slow in double precision. A new container is a new digest, so every case that uses it is
    validated again.
  - **Trigger:** the operator's own card is back and runs reliably, and the first 3-D case is planned.
- [ ] **The registered NACA 0012 case is not NASA's airfoil** (2026-12-31). NASA closes the section to a sharp trailing edge
  (the 12 % formula up to x = 1.00893, scaled back) and puts the boundary at about 500 chords. Ours has a blunt edge of
  0.00252 chords and 100 chords. Owner: **Stage 25**, which also decides `cd.csv` (0.00812 is NASA's value for another
  turbulence model; ours has 0.00809).
- [ ] **A steady solve that stops at its iteration limit is scored like a converged one,** and nothing records it (`bump_2d`,
  2026-12-26). Owner: **Stage 25**.
- [ ] **`turek_hron_cfd3` runs without the 2 wall layers of its July pass** (2026-12-26). 396 cells move the lift amplitude by
  30 %, so it needs a mesh study before a pass counts. Stage 25 or 26.
- [ ] **A cancelled CI job leaves its solver running** on aero-build, although `AERO_RUN_LONG_REAP=1` is set (2026-12-26). The cause is
  not investigated.
- [ ] **`turek_hron_fsi3` took 32.0 h instead of 20.3 h** (2026-12-28), with the same result. Not explained.
- [ ] **The plunging-foil reference** (ADR-054, accepted 2026-12-29): wrong axis. **Merged in #94.** Still to do: finish the grid
  and time-step study (running since 2026-12-31), then the registered runs of all five cases, which wait for the operator.
- [ ] **Check every other digitized reference against its figure**, axis labels first. Two wrong readings of
  one reference went unnoticed for almost six months.
- [ ] **A run does not record which reference it was scored against.** `config_hash` hashes the case only, and
  no tag names the reference values.
- [ ] **Stage 20's `pdf_content_sha256` no longer matches a fresh download of the thesis** (2026-12-29: one byte
  longer), so `scripts/stage20_digitize_hg_figures.py` refuses it. The page rasters are identical, and they
  are the check that works.
- [ ] **`grid_convergence_index` calls a diverging series monotone** (2026-12-29). For 0.12, 0.13, 0.15 from
  coarse to fine, where the steps grow, it reports `monotonic=True` and order 1.74, so `--mesh-sweep` prints
  no warning. The plunging-foil study checks this itself. Check the sweeps already on record when fixing it.
- [ ] **`refined()` of the other cases** may leave graded first cells at their size, as the plunging foil's did
  until `stage-24-foil-study`. Check each before trusting its mesh sweep.
- [ ] **The flapping-wing reference is on twice our scale** (2026-12-30): the averages printed by Wang, Birch and
  Dickinson (2004) are 2.0 times the means of their own plotted curves. ADR-055 is accepted and **merged in #96.** Still to do: the grid and
  time-step study and the new runs, both in `docs/operator/flapping-wing-compute-plan.md` (approved 2026-12-31).
- [ ] **`flapping_motion_table` writes time with 8 significant digits** (2026-12-30). From t = 100 on this very likely
  causes the force spikes that make the wings "not converged". Fixed in #96. The first runs of the wing study cross t = 100
  and will confirm it or not.
- [ ] **Three loaders average samples instead of time** (`_load_flapping`, `_load_moving`, `_load_transient`;
  2026-12-30). With a varying time step the mean is biased: 0.54 instead of 0.47 for the standard wing, and
  0.003 % for the only scored case (`turek_hron_cfd3`). `_load_flapping` is fixed (#96); the other two are open.

## What a CFD specialist would probe — carried from the Stage-23 re-evaluation (2026-10-24)

An outside review of the optimizer (2026-10-15, re-read and checked against `main` on 2026-10-24)
named gaps a CFD specialist would ask about. None blocks the foundation stages; each has an owner.

- [ ] **y+ is never measured, and the airfoil C-grid's wake cut fails checkMesh on non-orthogonality**
  (ADR-028). The quoted y+ values are estimates. Owner: **Stage 25** (the turbulent canonical cases:
  the TMR flat plate, NACA 0012 verification and the 2D bump).
- [ ] **No checkMesh gate inside the optimizer loop.** `aero/optimize/` never imports
  `aero.adapters.openfoam.mesh_quality`; a candidate counts if `blockMesh` exited 0. Owner: the
  optimizer's pre-registration, before rigid-flapping optimization.
- [ ] **"Held-out" CFD verification is a deterministic re-solve on the same grid**, so it cannot detect
  selection bias in the sense Hard Rule 14 intends. Make it genuinely held out (a different mesh of
  the family, or a different seed of what varies), or name it a re-solve. Owner: the same
  pre-registration.
- [ ] **The airfoil objective is fixed-AoA L/D, with no lift or thickness constraint, 2-D only, and no
  experimental reference for the airfoil model.** Owner: **Stage 26** (forward-model validation
  for the optimization targets).
- [ ] **FFD, CST or Hicks-Henne parameterisation, mesh morphing, the SU2/DAFoam adjoint, and optimizing
  over an imported geometry** (the Stage-18 pipeline is forward-only). Named in the mission document,
  with no stage, ADR or code. After the foundation, behind SCOPE-GATE and its own ADR.

## Rigid-flapping optimization — pre-registration items carried from Stage 21

The stage was Stage 22 until ADR-051 moved it behind the foundation stages 22–26. Its prompt draft
is `docs/handoff-bundle/LATER-rigid-flapping-optimization.md`.

- [ ] **Per-evaluation crash tolerance in the optimizer loop** (external review addendum C,
  operator decision 2026-10-13). This must be fixed in the rigid-flapping stage's
  pre-registration ADR, then built in that stage's first PR.

  **What exists today.** Both drivers already skip a failed solve: `scripts/stage17_speedup_arm.py`
  and the `EvaluateBatch` path of `aero/optimize/accelerated.py`. A failed solve becomes `None`,
  still counts against the budget (pre-registered S8) and is recorded in `IterationRecord.results`.

  **What is missing:**
  1. a **bounded retry** for transient infrastructure failures (SSH or host faults, which the
     Executor's `transport_error` already distinguishes from a solver failure), with no retry for
     a deterministic divergence;
  2. the **failure signature persisted in the evidence**. Today it is only printed.

  **To pre-register:** whether a retry consumes budget. The S8 analogue is "every attempt is a
  spent eval", and it must be stated before any campaign runs.

  **Boundary, non-negotiable:** this is per-evaluation retry of independent, restartable airfoil
  or rigid-flapping solves only. It does **not** reopen coupled-FSI restart (ADR-045 A19 /
  ADR-046 S5).

## Post-v0.1.0 — deferred by operator decision

- [ ] **The JOSS submission** (deferred 2026-10-15). JOSS's pre-review screening requires evidence
  of research use, and aspirational future use is not enough. The paper's research-impact
  statement is "testing so far". **Resume when** a publication, an analysis using the platform, or
  an external adopter exists: rewrite the impact statement from it, then follow
  `docs/release/joss.md`. The prepared metadata is on branch `joss-submission` (closed PR #68).
  The release itself (v0.1.0, Zenodo DOI 10.5281/zenodo.23396402) is unaffected.

## Post-v0.1.0 — proposed ADRs awaiting implementation

- [ ] **ADR-050: a hosted, CPU-only, outsider-reproducible CFD number** (addendum B, operator
  decision 2026-10-13: ADR now, build later). The parts:
  - `blasius_flat_plate` on `ubuntu-24.04`;
  - a pinned Apptainer running the digest-pinned OpenFOAM OCI image;
  - a `LocalContainerExecutor`;
  - the off-cluster four-tuple semantics (an OCI digest; an empty-input DVC hash);
  - output as a `reproducibility-proof` crate;
  - a non-required `hosted-repro.yml`.

  It interacts with O-07 (a content-addressed `dvc_input_hash`).
