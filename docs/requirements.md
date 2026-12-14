# Implementation map and deliberate boundaries

| Brief area | Implementation / evidence |
|---|---|
| Discovery, licenses, current docs | research.md; original MIT implementation; THIRD_PARTY_NOTICES.md |
| Local Cowork orchestration, Windows | COWORK.md; install.ps1; windows-setup.md; native Skill/agent files |
| Ingestion, read-only architecture/visual bibles | assets.py, schemas.py, cli.bibles; no Blender parser/client |
| Evidence-supported shot fields/references/pilots | scheduler.py, templates/shot.json, approval.lock_pilots |
| Durable scheduler and provider slot | state.py journal+kernel lock; provider_state.py intent-before-handoff |
| Stalled queue/auth/retrieval diagnostics | diagnostics.py; status/reconcile/resume/doctor; no automatic provider calls |
| Media QC, exact frames/maps/sheets | evidence.py; optional advisory metrics.py; FFmpeg integration tests |
| Independent review, rubric and human gates | approval.py; blind review-context; second pass and named override |
| Diagnosed recovery and splitting | recovery.py; technical retry separately bounded in provider_state.py |
| Global continuity and masters | timeline.py, export.py; trims/audio/duration/rights/upscale gates |
| All requested CLI equivalents | cli.py; cli.md; machine JSON and documented exits |
| Offline fake-provider acceptance | scripts/fixtures.py, offline_demo.py, 66 tests and Windows/Linux CI |
| Both distribution forms | packaging.py, scripts/package_skill.py, dist/; same canonical src/archfilm |

The manual/agent provider adapter intentionally has no direct API/network client.
The head translates observed MCP responses into neutral durable contracts. It must
verify actual billing charge/cap enforcement before calling: the local engine cannot
force a connector to honor a spending limit. Native role tool restrictions and scoped
writes are workflow controls, not a hardened sandbox against direct filesystem access.

This release conservatively enforces exactly one outstanding provider intent/job.
Material bible/production-plan changes and fallback/omission require an explicitly
revised project and renewed pilots rather than silently weakening an active film.
Unsubmitted evidence-blocked shots may resolve new existing views with human rationale
without altering invariants. Technical terminal transient retries may reuse creative
inputs with a fresh bounded intent and credit approval; artistic identical retakes
are forbidden. Bounded resource limits are local safety policies, not provider limits.
