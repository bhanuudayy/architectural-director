# CLI contracts

Global `--project ROOT` precedes subcommand. ROOT is an authorized host directory;
all input --file/media/scope paths are relative to ROOT. Output is JSON with ok/result
or ok/error. Exit codes: 0 success (including a valid needs_human/rejected policy
result), 2 invalid input/state, 3 missing dependency, 4 concurrent writer. Read policy
verdicts, not only exit code. No arbitrary shell execution or provider network calls.

| Command | Arguments / purpose |
|---|---|
| doctor | Python/FFmpeg, host and honest connector/Blender unknowns |
| init | PATH --name NAME [--target SECONDS] [--workers 3..5] [--synthetic] |
| inventory | Hash existing assets/ and references/ with media metadata |
| configure-policy | --file POLICY; operator-authorized budgets, fixed pool and polling thresholds; one generation slot remains enforced |
| bibles | --file architecture-and-visual.json; lock after production starts |
| plan-validate | --file shot-array.json; validates and imports before first intent |
| next | Prioritize completed reviews, occupied slot reconcile, pilots/ready work |
| prepare | SHOT --worker 1; immutable scoped context path |
| worker-result | --scope PATH --file RESULT; unique result only, no canonical write |
| capabilities | --file observed.json; actual account contract, mocks synthetic only |
| request-draft | SHOT --file REQUEST; exact fingerprint for operator billing review |
| record-intent | SHOT --file REQUEST; slot acquisition before a single MCP call |
| record-job | ATTEMPT PROVIDER_JOB_ID; immediate durable acknowledgement |
| record-status | ATTEMPT --state STATE [--message REDACTED] [--category CATEGORY] [--retry-after SECONDS] [--resolution-file PATH] |
| record-upload | ATTEMPT --file UPLOAD; source hash/account binding |
| technical-retry | ATTEMPT; bounds read-only confirmed transient retries, no submit |
| import-take | ATTEMPT RELATIVE_MEDIA; verify/copy immutable local candidate |
| evidence | SHOT [--fps 2] [--black .98] [--freeze 1] [--cut .35]; original decoded frame/timestamp evidence |
| reference-evidence | ASSET_ID [--fps 2]; derived frames/contact sheets from existing footage, no scene rendering |
| review-context | SHOT; blind reference/constraint/bible/evidence package without generator rationale |
| review-validate | SHOT --file REPORT; schema/evidence and deterministic verdict |
| approve | SHOT --file REPORT [--second-file REPORT] [--human-file ATTESTATION] |
| pilot-lock | --operator NAME --rationale CALIBRATION; three human-approved pilots |
| retake | SHOT --file PROPOSAL; failure fingerprint, hypothesis/change, budget |
| split | SHOT --file TWO_CHILDREN --operator NAME --rationale TEXT |
| fallback | SHOT --file PROPOSAL; human escalation, never auto-assemble |
| status / reconcile | Diagnostics; reconcile can also take record-status arguments |
| resume | Replay authoritative journal, repair snapshot and handoff packages |
| continuity | --file REPORT; inspect all adjacent endpoint pairs |
| assemble | --file TIMELINE; approved-only masters and complete review export |
| package-skill | --repo REPOSITORY --output dist; generate both plugin/Skill archives |

See templates/ and scripts/offline_demo.py for executable synthetic examples. The
fake model/tool identifiers must never be copied into authenticated capabilities.
MCP results are manually/agent translated into these neutral contracts, not treated
as a provider SDK. Account credentials and signed URLs are not contract fields.
The engine stores full-state journal events for inspectability; it targets modest
single-film projects, not a large-scale distributed service. Back up whole projects.

Confirmed transient terminal generation failure is distinct from artistic rejection.
technical-retry may return that rejected shot to ready within its separate budget;
it does not submit. A fresh intent, new single-use billing approval and the original
creative request are required. Unknown/queued/running jobs never use this path.
resolve-evidence SHOT --file with references/operator/rationale can unblock an
unsubmitted shot while keeping geometry/invariants unchanged; material changes
still require a renewed project and pilots.
