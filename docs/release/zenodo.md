# Zenodo release & DOI workflow

`aero-research-platform` is archived to [Zenodo](https://zenodo.org) so each
release is citable from external papers, alongside the four-fold provenance
contract (ADR-004).

## Concept DOI vs version DOI

Zenodo issues two kinds of DOI:

- **Concept DOI** — one per project, stable forever, always resolves to the
  *latest* release. This is the DOI in `CITATION.cff`.
- **Version DOI** — one per GitHub release, points at that exact archive.

A concept DOI can be **reserved** before the first release and written into
`CITATION.cff` ahead of time.

## One-time setup (operator)

1. Sign in to <https://zenodo.org> with the GitHub account that owns the repo.
2. **Account → GitHub**: flip the `aero-research-platform` repository switch
   **on**. This installs the Zenodo release webhook.
3. In the repository's Zenodo entry, **reserve the concept DOI** (Zenodo shows
   a reserved DOI before any release exists).
4. Record the reserved concept DOI in `CITATION.cff` under `identifiers:`
   (`type: doi`). Commit it: `docs(stage-NN): record reserved Zenodo DOI`.
5. Validate: `cffconvert --validate`.

## Per-release flow

1. The operator tags the release (`vX.Y.Z`; `tag-handoff-gate` must go green), then creates and
   **publishes** a GitHub Release from the tag, with the artifacts from `release-readiness.yml`
   attached. A draft mints nothing. **Do not count on that for a pre-release:** Zenodo's GitHub
   integration skips only drafts (`invenio_github/receivers.py`, read 2026-12-24), so a pre-release
   in this repository must be expected to mint a permanent version DOI.
2. The Zenodo webhook archives the tarball automatically and mints a **version
   DOI**; the concept DOI updates to point at it.
3. No manual upload step — the GitHub Release is the trigger.

## Replacing the webhook token (operator)

Switching the repository off and on keeps the old token. Only disconnecting GitHub deletes it. Done on 2026-12-31.

1. **Have a password first.** Zenodo hides **Disconnect** when GitHub is the only way to sign in. Log out, then
   **Login → Forgot password?**.
2. **Profile menu → GitHub:** note which repositories are on. Disconnecting switches all of them off.
3. **Linked accounts → Disconnect** next to GitHub. Wait about five minutes, because Zenodo removes its webhooks in the
   background.
4. **Linked accounts → Connect**, then **GitHub** and switch the repository on. If it is already on, switch it off and on.
   Reload the page: the repository must now stand under **Enabled Repositories**. Check this before every Release.
5. In the repository's **Settings → Webhooks** there is exactly one `zenodo.org` entry. Its address contains the token.

Published records and the DOI series are kept. Publish no Release while the switch is off: it would not be archived.
If that happened (as at `v0.1.3`), switch it on, set the Release back to draft and publish it again. Tag, notes and files stay.

## Notes

- Zenodo only archives **GitHub Releases**, not bare tags — create the Release.
- `.zenodo.json` (repo root, since Stage 21) is **authoritative**: when it exists, Zenodo ignores
  `CITATION.cff`. It deliberately has no `version` or `publication_date`, because those come from
  the tag and the Release. `tests/unit/test_release_metadata_consistency.py` keeps it consistent
  with `CITATION.cff`, `pyproject.toml` and the paper.
- Never print the Zenodo webhook configuration (`gh api .../hooks`): it contains a token.
- The concept DOI reservation is **permanent** — it is requested once, with
  operator `approved`.

## Version DOIs

Each published release gets a version DOI. It is recorded here in the first PR after publication,
and `scripts/release_readiness.py --gate joss` requires it. Concept DOI: `10.5281/zenodo.20292712`.

| Release | Version DOI | Published |
|---|---|---|
| v0.1.0 | [`10.5281/zenodo.23396402`](https://doi.org/10.5281/zenodo.23396402) (record 23396402) | 2026-10-15 |
| v0.1.1 | none: tagged, no GitHub Release (the operator's choice) | — |
| v0.1.2 | [`10.5281/zenodo.25639632`](https://doi.org/10.5281/zenodo.25639632) (record 25639632) | 2026-12-25 |
| v0.1.3 | [`10.5281/zenodo.25842271`](https://doi.org/10.5281/zenodo.25842271) (record 25842271) | 2026-12-31 |
