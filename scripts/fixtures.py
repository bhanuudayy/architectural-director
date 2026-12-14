"""SYNTHETIC ONLY: shared offline contract fixtures. Never a real visual review."""

import uuid
from pathlib import Path
from archfilm import assets, approval, cli, evidence, provider_state, scheduler, state
from archfilm.schemas import DIMENSIONS, GATES, safe


def base_project(root, media=False, bulk=False):
    root = Path(root)
    state.initialize(
        root, "SYNTHETIC TEST PATTERN", 3 if media else None, synthetic=True
    )
    if media:
        evidence.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "testsrc2=size=320x180:rate=12",
                "-t",
                "1",
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                str(root / "assets/synthetic.mp4"),
            ]
        )
        for n, idx in [("start", 0), ("end", 11)]:
            evidence.run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-i",
                    str(root / "assets/synthetic.mp4"),
                    "-vf",
                    f"select=eq(n\\,{idx})",
                    "-frames:v",
                    "1",
                    str(root / f"references/{n}.png"),
                ]
            )
    else:
        # Original tiny PPM fixture: no image generation provider.
        for name in ("start", "end"):
            (root / f"references/{name}.ppm").write_bytes(
                b"P6\n2 2\n255\n" + bytes([40, 100, 170] * 4)
            )
    inv = assets.inventory(root)
    start = next(i for i, a in inv.items() if "/start." in a["path"])
    end = next(i for i, a in inv.items() if "/end." in a["path"])
    c = {
        "account_scope": "FAKE_WORKSPACE",
        "checked_at": state.now(),
        "observed_by": "SYNTHETIC_FIXTURE",
        "model_display": "Seedance 2.5",
        "model_id": "FAKE_MODEL",
        "settings_options": {"duration": [1], "quality": ["FAKE_QUALITY"]},
        "reference_modes": ["FAKE_ENDPOINTS"],
        "reference_contracts": {
            "FAKE_ENDPOINTS": {
                "roles": {"start": ["start"], "end": ["end"]},
                "required_roles": ["start", "end"],
            }
        },
        "duration_contract": {"setting": "duration", "fixed_seconds": None},
        "max_references": 2,
        "submit_tool": "FAKE_SUBMIT",
        "status_tool": "FAKE_STATUS",
        "retrieval_tool": None,
        "billing": "credits",
        "source": "synthetic_fixture",
    }
    provider_state.capabilities(root, c)
    b = {
        "architecture": {
            "confirmed": [
                {
                    "fact": "Synthetic test pattern only; no architectural facts",
                    "reference_ids": [start, end],
                    "confidence": "high",
                }
            ],
            "hypotheses": [],
            "missing": ["All real property evidence"],
            "conflicts": [],
        },
        "visual": {
            "lighting": "synthetic",
            "palette": "test pattern",
            "lens_language": "none",
            "motion": "synthetic pattern only",
            "realism": "not real architecture",
            "prohibited_changes": ["No real geometry claims"],
        },
    }
    cli.bibles(root, b)
    shots = []
    for pos, pilot in enumerate(
        ["simple", "complex", "movement"] + ([None] if bulk else [])
    ):
        shots.append(
            {
                "id": f"s{pos + 1}",
                "position": pos,
                "room": "SYNTHETIC_PATTERN",
                "purpose": "offline contract exercise",
                "duration": 1,
                "transition": "hard_cut",
                "movement": "synthetic pattern motion",
                "composition": "test pattern",
                "lens": "not an architectural lens",
                "invariants": ["pattern remains readable"],
                "references": [
                    {"id": start, "role": "start"},
                    {"id": end, "role": "end"},
                ],
                "confidence": "high",
                "lighting": "synthetic",
                "materials": "none",
                "dependencies": [],
                "acceptance": ["valid synthetic decode"],
                "history": [],
                "pilot": pilot,
            }
        )
    scheduler.plan(root, shots)
    return root


def request(root, shot="s1", prompt="SYNTHETIC REQUEST NOT FOR SUBMISSION"):
    s = state.read(root)
    c = s["capabilities"]
    q = {
        "model_id": c["model_id"],
        "account_scope": c["account_scope"],
        "prompt": prompt,
        "settings": {"duration": 1, "quality": "FAKE_QUALITY"},
        "reference_mode": "FAKE_ENDPOINTS",
        "reference_bindings": {
            r["id"]: r["role"] for r in s["shots"][shot]["references"]
        },
    }
    fingerprint = provider_state.request_draft(root, shot, q)["request_fingerprint"]
    q["billing_authorization"] = {
        "approved": True,
        "approved_by": "SIMULATED_OPERATOR",
        "rationale": "OFFLINE FIXTURE ONLY",
        "timestamp": state.now(),
        "max_credits": 1,
        "account_scope": c["account_scope"],
        "shot_id": shot,
        "authorization_id": "FAKE_AUTH_" + uuid.uuid4().hex,
        "request_fingerprint": fingerprint,
    }
    return q


def submit(root, shot="s1", prompt="SYNTHETIC REQUEST NOT FOR SUBMISSION"):
    return provider_state.record_intent(root, shot, request(root, shot, prompt))[
        "attempt_id"
    ]


def success(root, attempt):
    provider_state.record_job(root, attempt, "FAKE_JOB_" + uuid.uuid4().hex)
    provider_state.record_status(root, attempt, "running")
    provider_state.record_status(root, attempt, "succeeded")


def candidate(
    root, shot="s1", real=False, prompt="SYNTHETIC REQUEST NOT FOR SUBMISSION"
):
    attempt = submit(root, shot, prompt)
    success(root, attempt)
    if real:
        evidence.import_take(root, attempt, "assets/synthetic.mp4")
        evidence.make_evidence(root, shot)
    else:
        # Unit-only mock: media inspection is exercised separately with actual FFmpeg.
        def mock(s):
            rel = f"jobs/{attempt}/mock.bin"
            safe(root, rel).parent.mkdir(parents=True, exist_ok=True)
            safe(root, rel).write_bytes(b"SYNTHETIC_MOCK_NOT_VIDEO")
            frame = f"jobs/{attempt}/frame.ppm"
            safe(root, frame).write_bytes(b"P6\n2 2\n255\n" + bytes([40, 100, 170] * 4))
            e = {
                "candidate_hash": assets.digest(safe(root, rel)),
                "decode_valid": True,
                "frames": [
                    {
                        "path": frame,
                        "timestamp": 0,
                        "sha256": assets.digest(safe(root, frame)),
                        "role": "start",
                    },
                    {
                        "path": frame,
                        "timestamp": 0.9,
                        "sha256": assets.digest(safe(root, frame)),
                        "role": "end",
                    },
                ],
                "technical_flags": [],
                "metadata": {"duration": 1},
            }
            erel = f"jobs/{attempt}/mock-evidence.json"
            state.atomic(safe(root, erel), e)
            sh = s["shots"][shot]
            sh["state"] = "reviewing"
            sh["candidate"] = {
                "path": rel,
                "sha256": assets.digest(safe(root, rel)),
                "evidence": erel,
                "attempt_id": attempt,
                "metadata": {"duration": 1},
            }

        state.mutate(root, "SYNTHETIC_UNIT_MOCK", mock)
    return attempt


def review(root, shot="s1"):
    c = approval.review_context(root, shot)
    e = c["evidence"]
    images = sorted(
        {f["path"] for f in e["frames"]} | {r["path"] for r in c["references"]}
    )
    return {
        "schema_version": 1,
        "candidate_hash": c["candidate_hash"],
        "context_hash": c["context_hash"],
        "reviewer_role": "independent_approver",
        "reviewer_id": "SIMULATED_REVIEWER",
        "independence": "procedural_blind",
        "rubric_version": "1.0",
        "reference_ids": [r["id"] for r in c["references"]],
        "sampling_coverage": [0, e["frames"][-1]["timestamp"]],
        "viewed_images": images,
        "scores": {k: 4 for k in DIMENSIONS},
        "confidence": "high",
        "hard_gates": {k: "pass" for k in GATES},
        "findings": [],
        "verdict": "approve",
        "corrective_suggestions": [],
        "limitations": [
            "SYNTHETIC simulated review; no actual architectural quality claim"
        ],
        "technical_flags_addressed": True,
        "evidence_sufficient": True,
        "endpoint_comparison": {
            "start": "SIMULATED start check",
            "end": "SIMULATED end check",
        },
        "motion_review": "SIMULATED ordered-frame review, not live AI vision",
    }


HUMAN = {
    "operator": "SIMULATED_OPERATOR",
    "decision": "approve",
    "rationale": "SYNTHETIC offline attestation; not a real pilot approval",
}


def approve_all(root, real=False):
    for shot in ("s1", "s2", "s3"):
        candidate(root, shot, real)
        approval.approve(root, shot, review(root, shot), human=HUMAN)
    approval.lock_pilots(
        root, "SIMULATED_OPERATOR", "SYNTHETIC rubric calibration only"
    )


def continuity_report(root):
    s = state.read(root)
    ordered = sorted(s["shots"].values(), key=lambda x: x["position"])
    pairs = []
    from archfilm.schemas import load

    for a, b in zip(ordered, ordered[1:]):
        pairs.append(
            {
                "shots": [a["id"], b["id"]],
                "transition": b["transition"],
                "pass": True,
                "endpoint_images": [
                    load(safe(root, a["candidate"]["evidence"]))["frames"][-1]["path"],
                    load(safe(root, b["candidate"]["evidence"]))["frames"][0]["path"],
                ],
                "connectivity": "SYNTHETIC no room claim",
                "camera_direction": "SYNTHETIC pattern",
                "materials_lighting": "SYNTHETIC pattern",
                "pacing": "SYNTHETIC one-second clips",
            }
        )
    return {
        "candidate_hashes": {
            i: sh["candidate"]["sha256"] for i, sh in s["shots"].items()
        },
        "reviewer": "SIMULATED_CONTINUITY",
        "images_inspected": True,
        "unresolved": [],
        "pairs": pairs,
    }


def film_timeline(root):
    s = state.read(root)
    return {
        "schema_version": 1,
        "width": 320,
        "height": 180,
        "fps": 12,
        "audio": None,
        "clips": [
            {
                "shot_id": i,
                "candidate_hash": sh["candidate"]["sha256"],
                "in": 0,
                "out": 1,
                "transition": "hard_cut",
            }
            for i, sh in s["shots"].items()
        ],
    }


def retake_proposal(root, category="geometry"):
    s = state.read(root)
    return {
        "category": category,
        "invariant": "SYNTHETIC test constraint",
        "time_region": [0, 0.5],
        "reference_ids": list(s["assets"])[:1],
        "settings": {},
        "hypothesis": "SYNTHETIC test hypothesis",
        "change": "SYNTHETIC simplify test motion",
    }
