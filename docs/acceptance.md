# Acceptance record — 2026-12-14

## Performed locally

- macOS arm64, CPython 3.11.14; FFmpeg/FFprobe 9.1.
- Fresh venv with pinned pip 25.3 and setuptools 80.9.0: editable package install and
  installed archfilm doctor passed. No mandatory Python runtime dependencies.
- 65 offline unittest regressions passed on Python 3.11.14. Coverage includes hashes,
  schema/path/Windows-name safety, actual process lock contention, journal-before-
  snapshot crash recovery, stale revisions, intent ambiguity, queued/running slot,
  terminal failure, billing binding/single-use/expiry, discovered role/duration
  contracts, worker scope tampering/isolation, missing-reference recovery, pilot
  gates, unknown evidence, hard rejection despite score, second-review disagreement,
  creative/technical budgets, split lineage/duration, real FFmpeg evidence and assembly.
- Ruff 0.17.7 correctness lint (E9/F), format checks and Python 3.11 compilation passed.
- Offline end-to-end fixture produced a 3.0-second synthetic master: hard rejection,
  changed retake, simulated human pilot/rubric lock, resume, continuity and approved-only
  assembly. Endpoint source indices 0/11 and timestamps were verified. Contact sheet
  was visually inspected. Audio branch tested with an original synthetic sine wave,
  explicit rights attestation, normalization and measured peak below 0 dB.
- Official installed Claude Code CLI 2.1.72 `claude plugin validate` passed. Local
  discovery validator finds four workflows and four native agent definitions. This
  is not a Cowork host installation test.
- Standalone Skill passed the skill-creator frontmatter/name validator. Archive CRC,
  canonical-source packaging, extracted CLI and plugin validation are verified during
  packaging; checksums are in dist/checksums.json.

## Mocked

All provider capabilities, model/tool IDs, acknowledgements, statuses, billing
approvals, visual reviewer results and human attestations in tests/demo are synthetic.
No live provider calls, credits, API keys, real architectural assets or generation
are used. Numerical metrics are advisory; tests prove policy/mechanics, not film quality.

## Remote CI

Windows and Linux CI with Python 3.11/3.13 is configured. The initial push triggers
actual runs; observed results will be appended after completion. Windows onboarding
script is included in the Windows jobs. The friend's HP Victus remains untested.

## Separate operator acceptance — not claimed

Cowork custom upload, native skill/agent discovery on the friend's version, concurrent
delegation/tool isolation, connector propagation, authorized shared-folder round trip,
actual images/video viewing, read-only Blender access, account-specific Seedance 2.5
settings/reference modes, job polling/retrieval and real pilot footage quality.
Run the guided checklist in cowork-runbook.md. Stop before any generation until an
explicit exact-request credit authorization. If native capabilities are missing,
use the documented sequential/head/manual-host fallback. No background host execution
or live outage diagnosis is claimed.
