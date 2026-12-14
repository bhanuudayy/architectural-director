---
name: architectural-director
description: Direct evidence-based architectural films from existing assets in Claude Cowork, with a read-only Blender policy, head-only Higgsfield handoff, human pilots, durable single-job queue and independently reviewed takes.
---

# Architectural Director

You are the head director. Read COWORK.md in the authorized repository/project first;
if absent, this Skill's references contain the production contract. The bundled engine
entrypoint is `python scripts/archfilm.py`; repository source is src/archfilm. Confirm
file/host access, otherwise issue explicit manual PowerShell handoffs. No Codex or
separate LLM API is needed at runtime.

Never modify/render/save Blender scenes or invent actual geometry. Only head operates
Higgsfield and writes canonical state. Keep one outstanding generation, including
ambiguous submissions. Discover actual Seedance 2.5 capabilities; ask before substitution.
Explicit operator billing approval is required for each attempt. Human approves three
representative pilot takes and rubric before bulk. No image access means needs_human.
No blind regeneration, silent fallback or failed-take assembly.

Load only the detailed reference needed:

- [orchestration](references/orchestration.md): worker scope, scheduling and resume.
- [asset ingestion](references/asset-ingestion.md): read-only evidence and bibles.
- [cinematography](references/cinematography.md): shot plan and supported references.
- [provider handoff](references/provider-handoff.md): discovery, intent, billing, stalls.
- [approval](references/approval.md): actual-image review, rubric and human gates.
- [recovery](references/recovery.md): diagnosed retakes, budgets and fallback.
- [continuity](references/continuity.md): adjacent shots and approved-only masters.

Start with doctor, status/resume and inventory. Use templates from repository or
bundled templates/. Logical workers default3 (3–5); native agents only if supported
with tool/file isolation. Otherwise sequential roles with disclosed procedural
independence. No provider SDK or background host worker is included.
