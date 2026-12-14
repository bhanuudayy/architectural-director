# Evidence-first rubric 1.0

The approval module is a deterministic policy engine, not a vision model. A reviewer
must actually inspect original reference images, candidate endpoint and sampled
images, ordered motion evidence, constraints/bibles, and adjacent approved endpoints.
No image access means needs_human. No claim of video viewing from sampled frames.
Densify evidence using `evidence --fps 4` or higher when motion/cuts/geometry are uncertain.
Reference footage can be inspected with `reference-evidence`; timestamps and derived
image labels are preserved. Missing intermediate truth lowers confidence.

Ordinal scores: 0 unusable, 1 major defects, 2 noticeable defects, 3 professional /
acceptable, 4 excellent. Unknown is JSON null, never zero/perfect or renormalized.

| Dimension | Weight |
|---|---:|
| Geometry | 30% |
| Start fidelity | 10% |
| End fidelity | 10% |
| Temporal stability | 15% |
| Camera fidelity | 15% |
| Material/lighting | 10% |
| Photorealism/cinematic quality | 10% |

Auto-pass requires weighted score >=3.5/4, geometry/start/end/temporal/camera each >=3,
all hard gates pass, complete matching endpoint evidence, high confidence, sufficient
evidence, every sampled/reference image inspected, and interpreted technical flags.
Any major/critical finding or hard failure rejects irrespective of score. Unknown
critical evidence escalates. Heuristic metrics never prove geometry. Different
perspective, lighting and legitimate occlusion require interpretation.

Hard gates: openings, structure (walls/stairs/railings), layout/locked furniture,
morphing, endpoints, camera direction/destination, severe flicker/warping, and media
integrity. Findings require timestamps, reference IDs, actual evidence paths and
severity. Corrupt media cannot be human-overridden. Artistic overrides require an
explicit named human attestation and rationale; global criteria never change silently.
Review reports and generator rationale stay separate. Review JSON binds candidate,
constraint hash, rubric, sampling coverage, viewed images, separate endpoint and
ordered motion assessments, scores, confidence, gates, findings, verdict, limitations
and corrective suggestions. These are attestations, not proof a person/model looked.

Three actual representative pilot categories need human approval before bulk. Lock
rubric with pilot-lock and a calibration rationale. Complex pilots need a second
independent review or explicit human review. Borderline/complex bulk shots need a
second distinct blind pass (procedural independence is disclosed) or human escalation.
If passes disagree, escalate. A material bible/plan change requires renewed pilots;
engine locks those once production starts and directs to a new project. No failed
take is ever selected as a fallback automatically.
