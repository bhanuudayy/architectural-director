"""Distinct creative retakes, technical retries, and human fallback decisions."""

import copy
from .schemas import require, no_secrets, shot as validate_shot
from .state import mutate, transition, now
from .provider_state import canonical_hash, TERMINAL
from .assets import verify_refs

ACTIONS = {
    "geometry": "use stronger existing matching views or simplify movement",
    "endpoint": "verify reference roles/aspect and supported mode; shorten shot",
    "camera": "clarify direction/destination using supported motion evidence",
    "temporal": "reduce complexity or split at evidence-supported intermediate view",
    "appearance": "refine material/light references and restrained language",
    "upload": "check actual formats, limits and account-scoped upload IDs",
    "provider": "reconcile original job; no artistic retake until terminal",
    "repeated": "change strategy or escalate to human",
}


def retake(root, shot_id, proposal):
    no_secrets(proposal)
    for k in (
        "category",
        "invariant",
        "time_region",
        "reference_ids",
        "settings",
        "hypothesis",
        "change",
    ):
        require(k in proposal, f"retake missing {k}")
    require(
        proposal["category"] in ACTIONS
        and proposal["hypothesis"].strip()
        and proposal["change"].strip(),
        "meaningful retake hypothesis/change required",
    )

    def apply(s):
        sh = s["shots"][shot_id]
        require(
            sh["state"] in ("rejected", "needs_human"),
            "only rejected or escalated shots can retake",
        )
        require(
            all(s["jobs"][a]["state"] in TERMINAL for a in sh["attempts"]),
            "original provider job unresolved",
        )
        require(
            set(proposal["reference_ids"]) <= set(s["assets"]),
            "unknown retake references",
        )
        fingerprint = canonical_hash(
            {
                k: proposal[k]
                for k in (
                    "category",
                    "invariant",
                    "time_region",
                    "reference_ids",
                    "settings",
                )
            }
        )
        history = sh["history"]
        repeats = sum(1 for h in history if h.get("failure_fingerprint") == fingerprint)
        if (
            sum(
                1
                for a in sh["attempts"]
                if s["jobs"][a].get("kind", "creative") == "creative"
                and not (
                    s["jobs"][a]["state"] == "failed"
                    and s["jobs"][a]["error_category"] == "transient"
                )
            )
            >= s["config"]["max_creative_attempts"]
            or repeats >= 2
        ):
            if sh["state"] != "needs_human":
                transition(sh, "needs_human")
            return {
                "decision": "needs_human",
                "reason": "creative budget or repeated failure exhausted",
                "recommendation": ACTIONS["repeated"],
            }
        sh["history"].append(
            {
                "timestamp": now(),
                "failure_fingerprint": fingerprint,
                "proposal": copy.deepcopy(proposal),
            }
        )
        sh["retake"] = copy.deepcopy(proposal)
        sh["previous_candidate"] = sh["candidate"]
        sh["candidate"] = None
        transition(sh, "ready")
        s["continuity"] = None
        if sh["pilot"] and s["pilot_lock"]:
            s["pilot_lock"] = None
        return {"decision": "ready", "recommendation": ACTIONS[proposal["category"]]}

    return mutate(root, "retake", apply)


def split(root, shot_id, children, operator, rationale):
    require(operator and rationale, "human split approval required")
    no_secrets({"operator": operator, "rationale": rationale})
    require(
        isinstance(children, list) and len(children) == 2,
        "split requires two child shots",
    )
    for c in children:
        validate_shot(c)

    def apply(s):
        parent = s["shots"][shot_id]
        require(
            parent["state"] in ("rejected", "needs_human", "ready", "blocked_evidence"),
            "parent not eligible for split",
        )
        require(
            not parent["pilot"],
            "pilot split requires a new pilot plan/project and recalibration",
        )
        require(
            all(s["jobs"][a]["state"] in TERMINAL for a in parent["attempts"]),
            "unresolved parent job",
        )
        require(
            abs(sum(c["duration"] for c in children) - parent["duration"]) < 0.001,
            "split must maintain duration",
        )
        require(
            len({c["id"] for c in children}) == 2
            and all(c["id"] not in s["shots"] for c in children),
            "new child IDs required",
        )
        require(
            all(c["confidence"] == "high" for c in children),
            "split evidence confidence insufficient",
        )
        for c in children:
            verify_refs(root, s, c)
        shared = {r["id"] for r in children[0]["references"] if r["role"] == "end"} & {
            r["id"] for r in children[1]["references"] if r["role"] == "start"
        }
        require(shared, "split needs existing matching intermediate view")
        ordered = sorted(s["shots"].values(), key=lambda x: x["position"])
        idx = ordered.index(parent)
        for i, c in enumerate(children):
            sh = copy.deepcopy(c)
            sh.update(state="ready", attempts=[], candidate=None, parent=shot_id)
            sh["dependencies"] = (
                parent["dependencies"] if i == 0 else [children[0]["id"]]
            )
            children[i] = sh
        ordered[idx : idx + 1] = children
        for sh in ordered:
            if sh["id"] not in {c["id"] for c in children}:
                sh["dependencies"] = [
                    children[-1]["id"] if d == shot_id else d
                    for d in sh["dependencies"]
                ]
        for pos, sh in enumerate(ordered):
            sh["position"] = pos
        s.setdefault("split_history", []).append(
            {
                "parent": parent,
                "children": [c["id"] for c in children],
                "operator": operator,
                "rationale": rationale,
                "timestamp": now(),
            }
        )
        s["shots"] = {sh["id"]: sh for sh in ordered}
        s["continuity"] = None

    return mutate(root, "split", apply)


def fallback(root, shot_id, proposal):
    no_secrets(proposal)
    require(
        proposal.get("description")
        and proposal.get("evidence_ids")
        and proposal.get("reason"),
        "fallback description/evidence/reason required",
    )

    def apply(s):
        sh = s["shots"][shot_id]
        require(
            sh["state"] in ("rejected", "needs_human"), "fallback only after failure"
        )
        require(
            set(proposal["evidence_ids"]) <= set(s["assets"]),
            "fallback evidence missing",
        )
        require(
            all(s["jobs"][a]["state"] in TERMINAL for a in sh["attempts"]),
            "provider unresolved",
        )
        transition(sh, "fallback_proposed")
        sh["fallback"] = proposal
        return {
            "decision": "fallback_proposed",
            "next": "human must authorize revised plan; never assemble failed/omitted shot silently",
        }

    return mutate(root, "fallback", apply)
