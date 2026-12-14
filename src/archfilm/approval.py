"""Deterministic gates over human/AI-supplied visual reports. Not an AI vision model."""

import uuid
from .schemas import require, safe, DIMENSIONS, GATES, no_secrets, number, load
from .assets import digest, verify_refs
from .state import mutate, transition, atomic, now
from .provider_state import canonical_hash

RUBRIC = {
    "version": "1.0",
    "weights": DIMENSIONS,
    "minimum": 3.5,
    "critical_minimum": 3,
    "critical": ["geometry", "start", "end", "temporal", "camera"],
    "hard_gates": sorted(GATES),
}


def evidence_binding(root, s, sh):
    verify_refs(root, s, sh)
    c = sh["candidate"]
    require(c and c["evidence"], "candidate evidence required")
    j = s["jobs"][c["attempt_id"]]
    require(
        all(
            s["assets"][r["id"]]["sha256"] == r["sha256"] for r in j["reference_hashes"]
        ),
        "generation reference hash changed",
    )
    require(digest(safe(root, c["path"], True)) == c["sha256"], "candidate changed")
    e = load(safe(root, c["evidence"], True))
    require(
        e["candidate_hash"] == c["sha256"] and e["decode_valid"] is True,
        "evidence binding mismatch",
    )
    for f in e["frames"]:
        require(
            digest(safe(root, f["path"], True)) == f["sha256"], "evidence image changed"
        )
    return e


def context_hash(sh):
    return canonical_hash(
        {
            k: sh[k]
            for k in (
                "room",
                "movement",
                "composition",
                "lens",
                "invariants",
                "references",
                "lighting",
                "materials",
                "acceptance",
                "duration",
            )
        }
    )


def validate_review(root, s, sh, r):
    no_secrets(r)
    require(isinstance(r, dict), "review object required")
    required = {
        "schema_version",
        "candidate_hash",
        "reviewer_role",
        "reviewer_id",
        "independence",
        "rubric_version",
        "context_hash",
        "reference_ids",
        "sampling_coverage",
        "viewed_images",
        "scores",
        "confidence",
        "hard_gates",
        "findings",
        "verdict",
        "corrective_suggestions",
        "limitations",
        "technical_flags_addressed",
        "evidence_sufficient",
        "endpoint_comparison",
        "motion_review",
    }
    require(
        set(r) == required,
        "review keys missing/unknown: " + str(required.symmetric_difference(r)),
    )
    require(
        r["schema_version"] == 1 and r["rubric_version"] == RUBRIC["version"],
        "review/rubric version mismatch",
    )
    require(
        r["candidate_hash"] == sh["candidate"]["sha256"]
        and r["context_hash"] == context_hash(sh),
        "stale candidate/constraints review",
    )
    require(
        r["reviewer_role"] == "independent_approver" and r["reviewer_id"],
        "independent approver report required",
    )
    require(
        r["independence"] in ("separate_agent", "procedural_blind"),
        "independence disclosure required",
    )
    e = evidence_binding(root, s, sh)
    ids = {x["id"] for x in sh["references"]}
    require(set(r["reference_ids"]) == ids, "review must cover every reference ID")
    require(
        set(r["scores"]) == set(DIMENSIONS),
        "all dimensions required, including unknown",
    )
    for v in r["scores"].values():
        require(
            v is None or type(v) is int and 0 <= v <= 4,
            "scores must be ordinal 0–4 or null",
        )
    require(
        set(r["hard_gates"]) == GATES
        and all(x in ("pass", "fail", "unknown") for x in r["hard_gates"].values()),
        "all hard gates pass/fail/unknown required",
    )
    require(
        r["confidence"] in ("high", "medium", "low", "unknown"), "invalid confidence"
    )
    require(r["verdict"] in ("approve", "reject", "needs_human"), "invalid verdict")
    require(
        type(r["evidence_sufficient"]) is bool
        and type(r["technical_flags_addressed"]) is bool,
        "boolean evidence flags required",
    )
    require(
        isinstance(r["sampling_coverage"], list)
        and len(r["sampling_coverage"]) == 2
        and all(number(x, 0, 600) for x in r["sampling_coverage"]),
        "coverage start/end seconds required",
    )
    require(
        r["sampling_coverage"][0] == 0
        and r["sampling_coverage"][1] >= e["frames"][-1]["timestamp"],
        "review must cover full shot",
    )
    allowed = {f["path"] for f in e["frames"]} | {s["assets"][i]["path"] for i in ids}
    require(
        isinstance(r["viewed_images"], list) and set(r["viewed_images"]) <= allowed,
        "fabricated image evidence path",
    )
    require(
        set(r["endpoint_comparison"]) == {"start", "end"}
        and all(
            isinstance(v, str) and v.strip() for v in r["endpoint_comparison"].values()
        ),
        "separate endpoint comparisons required",
    )
    require(
        isinstance(r["motion_review"], str) and r["motion_review"].strip(),
        "ordered-frame motion assessment required",
    )
    require(
        isinstance(r["findings"], list)
        and isinstance(r["limitations"], list)
        and isinstance(r["corrective_suggestions"], list),
        "report lists required",
    )
    for f in r["findings"]:
        require(
            set(f)
            == {"timestamp", "severity", "reference_ids", "evidence", "description"},
            "invalid finding fields",
        )
        require(
            number(f["timestamp"], 0, sh["candidate"]["metadata"]["duration"]),
            "finding timestamp outside candidate",
        )
        require(
            f["severity"] in ("critical", "major", "minor", "info")
            and f["description"],
            "invalid finding severity/description",
        )
        require(
            f["reference_ids"] and set(f["reference_ids"]) <= ids,
            "finding reference IDs required",
        )
        require(
            f["evidence"] and set(f["evidence"]) <= allowed,
            "finding fabricated evidence",
        )
        for p in f["evidence"]:
            safe(root, p, True)
    return e, allowed


def verdict(root, s, sh, r):
    e, images = validate_review(root, s, sh, r)
    if (
        "fail" in r["hard_gates"].values()
        or any(f["severity"] in ("critical", "major") for f in r["findings"])
        or r["verdict"] == "reject"
    ):
        return "rejected", None
    values = list(r["scores"].values())
    if (
        None in values
        or "unknown" in r["hard_gates"].values()
        or set(r["viewed_images"]) != images
        or r["confidence"] != "high"
        or not r["evidence_sufficient"]
        or not r["technical_flags_addressed"]
        or r["verdict"] != "approve"
    ):
        return "needs_human", None
    # Endpoint fidelity needs real matching endpoint evidence, not only a general geometry reference.
    if not {"start", "end"} <= {x["role"] for x in sh["references"]}:
        return "needs_human", None
    if abs(sh["candidate"]["metadata"]["duration"] - sh["duration"]) > max(
        0.1, sh["duration"] * 0.02
    ):
        return "needs_human", None
    weighted = sum(r["scores"][k] * v for k, v in DIMENSIONS.items())
    ok = weighted >= RUBRIC["minimum"] and all(
        r["scores"][k] >= RUBRIC["critical_minimum"] for k in RUBRIC["critical"]
    )
    return ("approved" if ok else "needs_human"), weighted


def approve(root, shot_id, report, second=None, human=None):
    def apply(s):
        sh = s["shots"][shot_id]
        require(sh["state"] in ("reviewing", "needs_human"), "shot not in review")
        result, score = verdict(root, s, sh, report)
        if second is not None:
            result2, _ = verdict(root, s, sh, second)
            require(
                second["reviewer_id"] != report["reviewer_id"]
                or (
                    second["independence"] == "procedural_blind"
                    and second["motion_review"] != report["motion_review"]
                ),
                "second review must be distinct blind pass",
            )
            if result2 != result:
                result = "needs_human"
        if (
            (
                sh["pilot"] == "complex"
                or sh.get("complex")
                or (score is not None and score < 3.7)
            )
            and second is None
            and human is None
        ):
            result = "needs_human"
        if sh["pilot"] and not human and result == "approved":
            result = "needs_human"
        if (
            not s["pilot_lock"]
            and not sh["pilot"]
            and not human
            and result == "approved"
        ):
            result = "needs_human"
        if human is not None:
            no_secrets(human)
            require(
                human.get("operator")
                and human.get("rationale")
                and human.get("decision") in ("approve", "reject"),
                "explicit human decision/rationale required",
            )
            # Human may override artistic findings explicitly, never corrupt evidence/integrity.
            require(
                report["hard_gates"]["integrity"] == "pass",
                "cannot override invalid media integrity",
            )
            result = "approved" if human["decision"] == "approve" else "rejected"
        rid = "review_" + uuid.uuid4().hex
        rel = f"reviews/{shot_id}/{rid}.json"
        record = {
            "report": report,
            "second": second,
            "human_attestation": human,
            "decision": result,
            "weighted_score": score,
            "timestamp": now(),
        }
        atomic(safe(root, rel), record)
        sh["review"] = rel
        sh["review_hash"] = digest(safe(root, rel))
        sh["human_approved"] = bool(human and human["decision"] == "approve")
        if sh["state"] == "needs_human" and result == "needs_human":
            pass
        else:
            transition(sh, result)
        s["continuity"] = None
        return {"decision": result, "weighted_score": score, "review": rel}

    return mutate(root, "approve", apply)


def lock_pilots(root, operator, rationale):
    require(
        operator.strip() and rationale.strip(),
        "human rubric calibration rationale required",
    )
    no_secrets({"operator": operator, "rationale": rationale})

    def apply(s):
        pilots = [x for x in s["shots"].values() if x["pilot"]]
        require(
            len(pilots) == 3
            and {x["pilot"] for x in pilots} == {"simple", "complex", "movement"},
            "exactly three representative pilots required",
        )
        require(
            all(x["state"] == "approved" and x.get("human_approved") for x in pilots),
            "all pilots must be approved by human",
        )
        s["pilot_lock"] = {
            "rubric": RUBRIC,
            "operator": operator,
            "rationale": rationale,
            "timestamp": now(),
            "pilots": {x["id"]: x["candidate"]["sha256"] for x in pilots},
        }

    return mutate(root, "pilot-lock", apply)


def review_context(root, shot_id):
    from .state import read

    s = read(root)
    sh = s["shots"][shot_id]
    e = evidence_binding(root, s, sh)
    ordered = sorted(s["shots"].values(), key=lambda x: x["position"])
    i = ordered.index(sh)
    adj = []
    for idx in (i - 1, i + 1):
        if 0 <= idx < len(ordered):
            other = ordered[idx]
            if other["state"] in ("approved", "assembled"):
                oe = evidence_binding(root, s, other)
                adj.append(
                    {
                        "shot_id": other["id"],
                        "endpoint": oe["frames"][-1 if idx < i else 0],
                    }
                )
    # Deliberately exclude prompt, retake rationale and generator self-assessment.
    return {
        "schema_version": 1,
        "shot_id": shot_id,
        "context_hash": context_hash(sh),
        "candidate_hash": sh["candidate"]["sha256"],
        "rubric": RUBRIC,
        "bibles": s.get("bibles"),
        "constraints": {
            k: sh[k]
            for k in (
                "room",
                "duration",
                "movement",
                "composition",
                "lens",
                "invariants",
                "lighting",
                "materials",
                "acceptance",
            )
        },
        "references": [
            {**s["assets"][r["id"]], "role": r["role"]} for r in sh["references"]
        ],
        "evidence": e,
        "adjacent_approved_endpoints": adj,
        "instruction": "Inspect actual images and ordered motion evidence; no image access => needs_human. Return report without reading generator assessment.",
    }
