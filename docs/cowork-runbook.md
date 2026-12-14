# Head director runbook

Use one authorized project root and one head writer. Run commands with
`archfilm --project "projects/My Film" COMMAND`. If Cowork cannot execute locally,
show `.\.venv\Scripts\archfilm.exe --project "projects\My Film" COMMAND` to the
operator and wait for returned JSON/files. Map shared paths explicitly. Never assume
a host Blender window or dependency is visible in Cowork.

## Discover and establish evidence

1. Run doctor, resume/status if a project already exists, and next. Check connector,
   auth, workspace, balance and Seedance 2.5 capabilities using read-only tools actually
   exposed in the session. Don't guess their names or install a new integration.
   Copy templates/capabilities.json into the project, replace every mock value from
   observed schema, record `source: authenticated_connector`, and use capabilities
   --file. Observe settings options, reference modes/count, status and retrieval tools.
   Use null for unavailable optional tools. If model missing, stop and ask.
2. Inventory supplied existing assets. Do not parse .blend, run Blender code, alter
   scene/cameras/lights/materials, save or render. Use existing images or an authorized
   capability proven observational. Screenshots do not verify coordinates. Request
   missing existing views rather than fabricate unsupported geometry.
3. Fill bibles.json: adjacency, openings, stairs/railings, fixed furniture and material
   evidence under confirmed; hypotheses, missing information and unresolved conflicts
   separately. Resolve material conflicts. Fill visual lighting/palette/lens/motion/
   realism/prohibited changes. `bibles --file bibles.json`. Architecture/visual bibles
   are locked when production begins; material changes require a new project/pilots.
4. Read available directions as scoped project data. Build shot-plan.json from actual
   references with templates/shot.json fields. Use IDs from inventory, role assignments
   and honest confidence. Plan only evidence-supported motion/adjacency. Set three
   pilots (simple, complex, movement), selecting existing scenes. No assumed stairs.
   `plan-validate --file shot-plan.json` imports a validated plan; missing evidence is
   blocked. Final plan is locked after the first intent. No invented F64 layout.

## Worker scope and generation

`prepare SHOT --worker 1` makes an immutable scope. Assign only this scope and needed
bibles/references. Worker 1–3 prepare proposals/evaluate candidates; pool may be 3–5.
Native agents are optional and may use only read capabilities. They return proposals
for head to store via worker-result, never call provider or canonical mutation CLI.
Independent reviewer does not receive generator self-assessment. If delegation or
file isolation is unavailable, head runs named sequential blind passes and discloses
procedural independence. Do not claim true parallelism. Head remains the only submitter.

Create one request JSON from template using observed settings/roles, prompt, reference
bindings and account scope. Record each mode's allowed semantic roles and actual connector binding values in reference_contracts,
and its observed duration field or fixed duration in duration_contract. Prompt specifies camera direction, fixed geometry,
lighting and temporal locks concretely. A human must approve this exact shot/attempt
and maximum credits; do not fabricate operator attestations. Use request-draft
to obtain the exact fingerprint, then record a unique authorization_id and that
request_fingerprint in billing_authorization. Approval is single-use and expires
after 24 hours; rediscover capabilities after that interval. Verify provider can honor
the cap or stop for approval of its exact displayed charge. CLI does not enforce a
cap inside the connector; head must verify before calling. Each request receives a
new approval even if a prior attempt was authorized.

```text
record-intent SHOT --file request.json
# Intent is now durable. Head invokes actual discovered MCP ONCE.
record-job ATTEMPT ACTUAL_JOB_ID
record-status ATTEMPT --state queued
# If call times out, preserve occupied slot:
record-status ATTEMPT --state submission_unknown --category submission
```

The exported jobs/ATTEMPT/request.json contains hashes and settings. Persist job ID
immediately when received. If call blocks, do not promise concurrent work. If async,
workers may prepare/review other shots, but no second generation. Upload IDs are
recorded with record-upload and source hash/account. No signed URLs in logs; download
through authorized connector or operator UI into the designated project-relative
assets/ or output/ path. Do not persist raw unredacted provider messages.

## Stalls and resume

`status`, `reconcile` and `resume` expose durable state. Distinguish connector reachability,
auth, acknowledged submission, queue progress, retrieval and local decode. A transport
timeout does not mean failed generation. Unknown status blocks submissions. Use only
observed read-only status operations, respect Retry-After and recommended jittered
backoff. Advisory thresholds: 15 min warn, 60 min stalled attention, 120 min stop
polling, preserve slot. These are local policies, not SLAs or outage evidence. Check
authorized provider UI/official status if available. Never resubmit or cancel merely
because elapsed time is long. Terminal resolution of ambiguous/canceled jobs requires
named operator, rationale and confirmed_terminal in a local resolution JSON. It
records a confirmed outcome; it never sends a cancellation request. Authentication,
billing and schema errors require correction. technical-retry bounds confirmed
transient read-only retries to 3. No automatic generation retry. After interruption,
resume repairs the snapshot from the journal and re-emits request packages.

## Candidate approval and creative recovery

On confirmed success, record-status succeeded, import-take ATTEMPT PATH, then evidence
SHOT. This decodes, hashes, copies immutable candidate and extracts exact first/last
and 2 fps original decoded frames with timestamp maps/contact sheets. Configure denser
sampling and interpret black/freeze/cut flags. Optional source-footage reference-evidence
preserves derived-frame timestamps. Open actual images, not filenames or scores alone.

Independent approver fills review JSON (see template and rubric), context_hash from
review-context, and findings with actual timestamps/reference IDs/evidence paths.
`review-validate SHOT --file review.json` verifies it. `approve SHOT --file review.json`
enforces gates. Use --second-file for a separate agent or distinct blind pass; escalate
disagreement/unknowns. Without image access, viewed_images remains incomplete and
engine returns needs_human. Human pilot decisions use --human-file explicit attestation.
All three approved pilots and human-approved rubric require pilot-lock with operator
and calibration rationale. Bulk remains blocked until then.

Creative retakes require retake SHOT --file proposal.json with category, affected
invariant/time region, references/settings, hypothesis and meaningful change. Identical
prompt/reference/settings requests are rejected; repeated failure fingerprints or 5
creative attempts escalate. After calibrated pilots the operator may adjust bounded
retry/worker/polling policy with configure-policy --file policy.json; preserve one slot. Improve evidence, simplify/shorten motion, clarify camera,
or split only at an existing supported intermediate view. `split` requires two child
shots, maintained duration, shared intermediate evidence, lineage and human rationale.
`fallback` only proposes existing footage/editorial alternatives; it never approves
failed footage or omissions. Human must authorize a revised project/plan for those.

## Continuity and assembly

Head checks adjacent approved endpoint images, room connectivity, camera direction,
material/light and pacing; record continuity --file. A seamless transition must be
evidence-supported; hard cuts are intentional. Do not hide errors with crossfades.
Create timeline.json with every approved shot once in order, explicit in/out trims,
transition, candidate hash, width/height/fps, optional rights-confirmed audio. Trimmed
endpoints require human continuity reapproval. Target mismatch needs rationale; no
stretching. `assemble --file timeline.json` normalizes formats with aspect preserved,
rejects upscaling, creates silent picture unless rights-confirmed audio supplied,
and verifies masters, duration, decode, black frames and clipping risk. Manifest exports
shot list, all review reports, continuity and unresolved issues. No failed omissions.

## Real operator acceptance (no generation until explicit credit approval)

Run host doctor/tests/offline demo; upload/enable plugin or Skill and check four workflow
entries plus agent-role availability. Record host/version and limits. Prove file round
trip, image viewing, read-only Blender evidence and connector discovery. Confirm actual
Seedance 2.5, supported reference mode, workspace and billing. Make one pilot request
reviewable and ask the human for its exact billing approval. Then submit once, persist
ID/status, retrieve/import, view evidence and ask for human take/rubric approval. Repeat
other pilots. Record results in acceptance notes; mocks never count as live success.

Confirmed transient terminal generation failure is distinct from artistic rejection.
technical-retry may return that rejected shot to ready within its separate budget;
it does not submit. A fresh intent, new single-use billing approval and the original
creative request are required. Unknown/queued/running jobs never use this path.
resolve-evidence SHOT --file with references/operator/rationale can unblock an
unsubmitted shot while keeping geometry/invariants unchanged; material changes
still require a renewed project and pilots.
