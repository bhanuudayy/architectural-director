---
name: quality-control
description: Independently review actual architectural video evidence against original references and enforce the locked rubric and human pilot gates.
---

# Quality Control

Independent approver receives original images, candidate exact endpoints/sampled
ordered frames, constraints, bibles and adjacent approved endpoints, without generator
self-assessment. Must view actual images; no image access -> needs_human. Sampling is
not video playback; densify uncertain motion/cuts. Reference IDs and timestamps support
every finding. Geometry/openings/structure/layout/morphing/endpoints/camera/flicker/
integrity hard failures reject. Ordinal 0–4 weighted geometry30/start10/end10/temporal15/
camera15/material-light10/cinematic10; auto-pass >=3.5 and critical>=3, high confidence,
sufficient known evidence. Null critical scores never renormalized. Human approves
three pilots/rubric, uncertain cases, fallback and explicit overrides. Borderline or
complex shots need second independent/blind pass or human. Disagreement escalates.
Approval module is a deterministic gate, not a vision model.

Read COWORK.md and docs/cowork-runbook.md in the authorized repository for CLI contracts.
Use its installed archfilm engine; no second implementation or direct provider client.
