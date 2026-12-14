# Acceptance record — 2026-12-14

## Performed locally

- macOS arm64, CPython 3.11.14; FFmpeg/FFprobe 9.1.
- Fresh venv with pinned pip 25.3 and setuptools 80.9.0: editable package install and
  installed archfilm doctor passed. No mandatory Python runtime dependencies.
- 66 offline unittest regressions passed on Python 3.11.14. Coverage includes hashes,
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

## Remote CI — passed

[Final CI run](https://github.com/bhanuudayy/architectural-director/actions/runs/49254841883)
validated code commit `ab09fec9231712a6d0bfaaf7667c3587b9ca861d` on all four jobs:
Windows and Ubuntu, each with Python 3.11 and 3.13. Each job passed all 66 offline
regressions, Ruff lint/format, synthetic end-to-end assembly and compilation. Both
Windows jobs also executed install.ps1 successfully, including dependency checks,
venv installation, diagnostics and smoke tests. The preceding initial run also passed.

A fresh local Git clone independently completed the synthetic acceptance demo.
The Skill/plugin archives were CRC-checked; the standalone extracted engine matched
canonical source and ran doctor, and the extracted plugin passed official CLI
validation. Distribution rebuilds are deterministic and atomic, including recovery
from a failed archive write. Final handoff changes after the tested commit affect
only research/acceptance documentation and regenerated distribution archives.

These are actual Windows runner checks; the friend's HP Victus, Cowork installation,
shared-folder mapping, native agent execution and authenticated connector are not
covered by them. Those remain the operator checks below.

## Separate operator acceptance — not claimed

Cowork custom upload, native skill/agent discovery on the friend's version, concurrent
delegation/tool isolation, connector propagation, authorized shared-folder round trip,
actual images/video viewing, read-only Blender access, account-specific Seedance 2.5
settings/reference modes, job polling/retrieval and real pilot footage quality.
Run the guided checklist in cowork-runbook.md. Stop before any generation until an
explicit exact-request credit authorization. If native capabilities are missing,
use the documented sequential/head/manual-host fallback. No background host execution
or live outage diagnosis is claimed.
