"""Head-owned planning, immutable worker scopes, and scheduling priorities."""

import copy
import uuid
from .schemas import require, shot as validate_shot, ident, no_secrets, safe, load
from .state import mutate, read, atomic, transition
from .assets import verify_refs


def plan(root, data):
    require(isinstance(data, list) and data, "nonempty shot array required")
    for shot in data:
        validate_shot(shot)
    require(len({x["id"] for x in data}) == len(data), "duplicate shot ID")
    require(
        len({x["position"] for x in data}) == len(data), "duplicate sequence position"
    )
    ids = {x["id"] for x in data}
    for shot in data:
        require(
            all(d in ids and d != shot["id"] for d in shot["dependencies"]),
            "unknown/self dependency",
        )

    def visit(i, seen):
        require(i not in seen, "dependency cycle")
        for d in next(x for x in data if x["id"] == i)["dependencies"]:
            visit(d, seen | {i})

    for i in ids:
        visit(i, set())

    def apply(s):
        require(
            not s["jobs"] and not s["pilot_lock"],
            "production plan locked; use scoped retake or new project",
        )
        s["shots"] = {}
        for raw in data:
            sh = copy.deepcopy(raw)
            sh["state"] = "planned"
            sh["attempts"] = []
            sh["candidate"] = None
            try:
                verify_refs(root, s, sh)
                transition(
                    sh, "ready" if sh["confidence"] == "high" else "blocked_evidence"
                )
            except ValueError:
                transition(sh, "blocked_evidence")
            s["shots"][sh["id"]] = sh

    return mutate(root, "plan", apply)


def next_work(root):
    s = read(root)
    for sh in sorted(s["shots"].values(), key=lambda x: x["position"]):
        if sh["state"] in ("candidate_ready", "reviewing"):
            return {"action": "review", "shot": sh["id"]}
    active = [
        j["id"]
        for j in s["jobs"].values()
        if j["state"] not in ("succeeded", "failed", "canceled")
    ]
    if active:
        return {
            "action": "reconcile",
            "jobs": active,
            "other_work": "prepare immutable packages or review existing candidates",
        }
    for sh in sorted(
        s["shots"].values(), key=lambda x: (x["pilot"] is None, x["position"])
    ):
        if sh["state"] == "ready" and all(
            s["shots"][d]["state"] in ("approved", "assembled")
            for d in sh["dependencies"]
        ):
            if s["pilot_lock"] or sh["pilot"]:
                return {"action": "prepare", "shot": sh["id"]}
    return {
        "action": "human_or_evidence",
        "reason": "no eligible work; inspect status/pilot gate",
    }


def prepare(root, shot_id, worker=1):
    ident(shot_id)

    def apply(s):
        require(
            type(worker) is int and 1 <= worker <= s["config"]["workers"],
            "worker outside fixed pool",
        )
        sh = s["shots"][shot_id]
        verify_refs(root, s, sh)
        scope = {
            "schema_version": 1,
            "revision": s["revision"],
            "worker": worker,
            "shot": copy.deepcopy(sh),
            "references": [s["assets"][r["id"]] for r in sh["references"]],
            "forbidden": [
                "provider operations",
                "canonical state writes",
                "Blender changes",
            ],
        }
        rel = f"shots/{shot_id}/scope-{uuid.uuid4().hex}.json"
        atomic(safe(root, rel), scope)
        from .assets import digest

        s.setdefault("scopes", {})[rel] = {
            "sha256": digest(safe(root, rel)),
            "worker": worker,
            "shot_id": shot_id,
        }
        return {"scope": rel}

    return mutate(root, "prepare", apply)


def worker_result(root, scope_path, result):
    scope = load(safe(root, scope_path, True))
    require(scope_path.startswith("shots/"), "invalid scope location")
    from .assets import digest

    s = read(root)
    binding = s.get("scopes", {}).get(scope_path)
    require(
        binding and binding["sha256"] == digest(safe(root, scope_path, True)),
        "scope unregistered or modified",
    )
    require(
        scope["worker"] == binding["worker"]
        and scope["shot"]["id"] == binding["shot_id"],
        "scope identity mismatch",
    )
    require(
        isinstance(result, dict)
        and set(result) == {"proposal", "evaluation", "limitations"},
        "invalid worker result",
    )
    no_secrets(result)
    rel = f"shots/{ident(scope['shot']['id'])}/worker-{scope['worker']}-{uuid.uuid4().hex}.json"
    # Workers only add unique result files, never write the canonical journal.
    p = safe(root, rel)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("x", encoding="utf-8") as f:
        import json

        json.dump(
            {"scope": scope_path, "result": result},
            f,
            ensure_ascii=False,
            allow_nan=False,
        )
    return {"result": rel}


def resolve_evidence(root, shot_id, data):
    from .schemas import shot as validate_shot

    no_secrets(data)
    require(
        set(data) == {"references", "operator", "rationale"}
        and data["operator"]
        and data["rationale"],
        "human-confirmed reference resolution required",
    )

    def apply(s):
        sh = s["shots"][shot_id]
        require(
            sh["state"] == "blocked_evidence" and not sh["attempts"],
            "only unsubmitted evidence-blocked shots may resolve",
        )
        sh["references"] = copy.deepcopy(data["references"])
        sh["confidence"] = "high"
        validate_shot(sh)
        verify_refs(root, s, sh)
        sh["history"].append({"evidence_resolution": data})
        transition(sh, "ready")
        return {
            "shot_id": shot_id,
            "state": "ready",
            "invariants": "unchanged; material geometry changes require new project and pilots",
        }

    return mutate(root, "resolve-evidence", apply)
