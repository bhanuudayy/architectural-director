"""Manual/agent MCP handoff only. This module never calls a provider or network."""

import copy
import hashlib
import json
import uuid
from .schemas import require, ident, no_secrets, safe, number
from .state import mutate, now, atomic, transition
from .assets import verify_refs

TERMINAL = {"succeeded", "failed", "canceled"}
EDGES = {
    "intent_recorded": {
        "submission_unknown",
        "queued",
        "running",
        "succeeded",
        "failed",
    },
    "submission_unknown": {
        "queued",
        "running",
        "succeeded",
        "failed",
        "canceled",
        "status_unknown",
    },
    "queued": {"running", "succeeded", "failed", "canceled", "status_unknown"},
    "running": {"succeeded", "failed", "canceled", "status_unknown"},
    "status_unknown": {"queued", "running", "succeeded", "failed", "canceled"},
    "succeeded": set(),
    "failed": set(),
    "canceled": set(),
}


def canonical_hash(obj):
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, allow_nan=False).encode()
    ).hexdigest()


def capabilities(root, c):
    require(isinstance(c, dict), "capability object required")
    for k in (
        "account_scope",
        "checked_at",
        "observed_by",
        "model_display",
        "model_id",
        "settings_options",
        "reference_modes",
        "reference_contracts",
        "duration_contract",
        "max_references",
        "submit_tool",
        "status_tool",
        "retrieval_tool",
        "billing",
        "source",
    ):
        require(k in c, f"capability missing {k}")
    no_secrets(c)
    require(
        c["model_display"] == "Seedance 2.5",
        "requested model unavailable: ask before substituting",
    )
    require(
        c["billing"] == "credits",
        "MCP billing must be explicitly known; unlimited entitlement not assumed",
    )
    require(
        c["source"] in ("authenticated_connector", "synthetic_fixture"),
        "unverified capability source",
    )
    require(
        isinstance(c["settings_options"], dict) and c["settings_options"],
        "observed settings choices required",
    )
    for options in c["settings_options"].values():
        require(
            isinstance(options, list) and options,
            "settings choices must be nonempty arrays",
        )
    require(
        type(c["max_references"]) is int and c["max_references"] >= 1,
        "reference limit missing",
    )
    require(
        isinstance(c["reference_modes"], list) and c["reference_modes"],
        "reference modes missing",
    )
    require(
        set(c["reference_contracts"]) == set(c["reference_modes"]),
        "per-mode role contracts required",
    )
    for mode, contract in c["reference_contracts"].items():
        require(
            set(contract) == {"roles", "required_roles"}
            and isinstance(contract["roles"], dict),
            "invalid reference contract",
        )
        require(
            set(contract["required_roles"]) <= set(contract["roles"]),
            "required reference roles missing",
        )
        for role, bindings in contract["roles"].items():
            require(
                role
                in ("start", "end", "geometry", "material", "motion", "intermediate")
                and isinstance(bindings, list)
                and bindings,
                "observed role binding options required",
            )
    dc = c["duration_contract"]
    require(
        set(dc) == {"setting", "fixed_seconds"}, "observed duration contract required"
    )
    require(
        (dc["setting"] in c["settings_options"] and dc["fixed_seconds"] is None)
        or (dc["setting"] is None and number(dc["fixed_seconds"], 0.1, 600)),
        "invalid duration contract",
    )
    for k in ("account_scope", "checked_at", "observed_by", "model_id", "submit_tool"):
        require(isinstance(c[k], str) and c[k].strip(), f"empty {k}")

    def apply(s):
        require(
            not any(j["state"] not in TERMINAL for j in s["jobs"].values()),
            "cannot change account/capabilities with occupied slot",
        )
        require(
            c["source"] != "synthetic_fixture" or s["config"]["synthetic"],
            "mock capabilities forbidden in real project",
        )
        from datetime import datetime

        datetime.fromisoformat(c["checked_at"])
        s["capabilities"] = copy.deepcopy(c)

    return mutate(root, "capabilities", apply)


def record_intent(root, shot_id, request):
    ident(shot_id)
    no_secrets(request)

    def apply(s):
        require(
            not any(j["state"] not in TERMINAL for j in s["jobs"].values()),
            "global generation slot occupied, including ambiguous intent",
        )
        sh = s["shots"][shot_id]
        require(
            s.get("bibles"),
            "architectural and visual bibles required before generation",
        )
        require(sh["state"] == "ready", "shot is not ready")
        require(
            all(
                s["shots"][d]["state"] in ("approved", "assembled")
                for d in sh["dependencies"]
            ),
            "dependencies unapproved",
        )
        require(
            sh["pilot"] or s["pilot_lock"],
            "bulk generation requires human-approved pilots and rubric",
        )
        require(
            sum(
                1
                for a in sh["attempts"]
                if s["jobs"][a].get("kind", "creative") == "creative"
                and not (
                    s["jobs"][a]["state"] == "failed"
                    and s["jobs"][a]["error_category"] == "transient"
                )
            )
            < s["config"]["max_creative_attempts"],
            "creative attempt budget exhausted: human review",
        )
        verify_refs(root, s, sh)
        c = s["capabilities"]
        require(c is not None, "discover authenticated connector capabilities first")
        require(
            request.get("model_id") == c["model_id"],
            "model not discovered; no automatic substitution",
        )
        require(
            isinstance(request.get("prompt"), str) and request["prompt"].strip(),
            "prompt required",
        )
        settings = request.get("settings", {})
        require(
            set(settings) == set(c["settings_options"]),
            "settings must match discovered contract",
        )
        for key, val in settings.items():
            require(val in c["settings_options"][key], f"unsupported setting: {key}")
        require(
            request.get("reference_mode") in c["reference_modes"],
            "unsupported reference mode",
        )
        mode = request["reference_mode"]
        contract = c["reference_contracts"][mode]
        require(
            set(contract["required_roles"]) <= {r["role"] for r in sh["references"]},
            "required reference role missing",
        )
        for ref in sh["references"]:
            require(
                ref["role"] in contract["roles"]
                and request.get("reference_bindings", {}).get(ref["id"])
                in contract["roles"][ref["role"]],
                "unsupported reference role binding for selected mode",
            )
        dc = c["duration_contract"]
        requested_duration = (
            settings[dc["setting"]] if dc["setting"] else dc["fixed_seconds"]
        )
        require(
            number(requested_duration, 0.1, 600)
            and abs(requested_duration - sh["duration"]) < 0.001,
            "provider duration must match planned shot",
        )
        require(
            len(sh["references"]) <= c["max_references"],
            "reference count exceeds observed support",
        )
        require(
            set(request.get("reference_bindings", {}))
            == {r["id"] for r in sh["references"]},
            "bind every reference to connector role",
        )
        require(request.get("account_scope") == c["account_scope"], "account mismatch")
        auth = request.get("billing_authorization", {})
        require(
            auth.get("approved") is True
            and auth.get("approved_by")
            and auth.get("rationale")
            and auth.get("timestamp"),
            "explicit operator billing approval required per intent",
        )
        require(
            number(auth.get("max_credits"), 0.001, 1e9), "explicit credit cap required"
        )
        require(
            auth.get("account_scope") == c["account_scope"]
            and auth.get("shot_id") == shot_id,
            "billing authorization scope mismatch",
        )
        refs = [
            {"id": r["id"], "role": r["role"], "sha256": s["assets"][r["id"]]["sha256"]}
            for r in sh["references"]
        ]
        fp = canonical_hash(
            {
                "prompt": request["prompt"],
                "references": refs,
                "settings": settings,
                "mode": request["reference_mode"],
                "model_id": c["model_id"],
                "account_scope": c["account_scope"],
            }
        )
        require(
            auth.get("request_fingerprint") == fp,
            "billing authorization must bind exact request fingerprint",
        )
        require(
            isinstance(auth.get("authorization_id"), str)
            and auth["authorization_id"].strip(),
            "single-use authorization ID required",
        )
        require(
            all(
                j["request"]["billing_authorization"]["authorization_id"]
                != auth["authorization_id"]
                for j in s["jobs"].values()
            ),
            "billing authorization already consumed",
        )
        from datetime import datetime, timezone

        checked = datetime.fromisoformat(c["checked_at"])
        approved = datetime.fromisoformat(auth["timestamp"])
        require(
            checked.tzinfo and approved.tzinfo,
            "timezone-aware discovery/approval timestamps required",
        )
        require(
            0 <= (datetime.now(timezone.utc) - checked).total_seconds() <= 86400,
            "capabilities expired; rediscover after reconciling slot",
        )
        require(
            0 <= (datetime.now(timezone.utc) - approved).total_seconds() <= 86400,
            "billing authorization expired",
        )
        technical = sh.get("technical_retry_pending", False)
        if technical:
            previous = s["jobs"][sh["attempts"][-1]]
            require(
                previous["state"] == "failed"
                and previous["error_category"] == "transient",
                "technical resubmission requires confirmed transient terminal failure",
            )
            require(
                previous["fingerprint"] == fp,
                "technical retry must preserve original creative request; use retake for artistic changes",
            )
        else:
            require(
                all(s["jobs"][a]["fingerprint"] != fp for a in sh["attempts"]),
                "identical creative request forbidden",
            )
        if sh["attempts"] and not technical:
            require(
                sh.get("retake")
                and sh["retake"].get("hypothesis")
                and sh["retake"].get("change"),
                "retake hypothesis/change required",
            )
        aid = "attempt_" + uuid.uuid4().hex
        j = {
            "id": aid,
            "kind": "technical_retry" if technical else "creative",
            "shot_id": shot_id,
            "state": "intent_recorded",
            "provider_job_id": None,
            "timestamp": now(),
            "last_progress": now(),
            "last_checked": None,
            "poll_count": 0,
            "technical_retries": 0,
            "fingerprint": fp,
            "prompt_hash": canonical_hash(request["prompt"]),
            "reference_hashes": refs,
            "request": copy.deepcopy(request),
            "provider_message": "",
            "error_category": None,
            "account_scope": c["account_scope"],
            "upload_ids": [],
        }
        s["jobs"][aid] = j
        sh["attempts"].append(aid)
        sh["technical_retry_pending"] = False
        transition(sh, "submitted")
        return {
            "attempt_id": aid,
            "instruction": "Intent persisted. Head may call discovered MCP once; on timeout mark submission_unknown. Never call again until reconciled.",
        }

    result = mutate(root, "record-intent", apply)
    # Canonical intent already durable; export is reconstructable on resume.
    from .state import read

    j = read(root)["jobs"][result["attempt_id"]]
    rel = f"jobs/{j['id']}/request.json"
    atomic(safe(root, rel), j)
    result["package"] = rel
    return result


def record_job(root, attempt_id, provider_job_id):
    require(
        isinstance(provider_job_id, str)
        and provider_job_id.strip()
        and len(provider_job_id) <= 300,
        "invalid provider job ID",
    )
    no_secrets(provider_job_id)

    def apply(s):
        j = s["jobs"][attempt_id]
        require(j["state"] not in TERMINAL, "terminal job immutable")
        require(
            j["provider_job_id"] in (None, provider_job_id),
            "cannot replace job identity",
        )
        require(
            not any(
                x["id"] != attempt_id and x["provider_job_id"] == provider_job_id
                for x in s["jobs"].values()
            ),
            "job ID already bound",
        )
        j["provider_job_id"] = provider_job_id
        sh = s["shots"][j["shot_id"]]
        if sh["state"] == "submitted":
            transition(sh, "awaiting_provider")

    return mutate(root, "record-job", apply)


def record_status(
    root,
    attempt_id,
    status,
    message="",
    category=None,
    resolution=None,
    retry_after=None,
):
    no_secrets({"message": message, "resolution": resolution})
    require(
        category
        in (
            None,
            "connector",
            "authentication",
            "submission",
            "queue",
            "retrieval",
            "local",
            "billing",
            "schema",
            "transient",
            "artistic",
        ),
        "invalid diagnostic category",
    )
    require(
        retry_after is None or number(retry_after, 0, 86400),
        "invalid Retry-After seconds",
    )

    def apply(s):
        j = s["jobs"][attempt_id]
        old = j["state"]
        require(
            status == old or status in EDGES[old],
            f"illegal provider transition {old} -> {status}",
        )
        if status in ("queued", "running", "succeeded"):
            require(j["provider_job_id"], "acknowledged job ID required")
        if status == "canceled" or (
            old in ("intent_recorded", "submission_unknown", "status_unknown")
            and status == "failed"
        ):
            require(
                isinstance(resolution, dict)
                and resolution.get("operator")
                and resolution.get("rationale")
                and resolution.get("confirmed_terminal") is True,
                "ambiguous/ canceled job needs explicit operator terminal resolution",
            )
        if old != status:
            j["last_progress"] = now()
        j.update(
            state=status,
            provider_message=message[:1000],
            error_category=category,
            last_checked=now(),
            retry_after=retry_after,
        )
        j["poll_count"] += 1
        if status in ("failed", "canceled"):
            sh = s["shots"][j["shot_id"]]
            if sh["state"] in ("submitted", "awaiting_provider"):
                transition(sh, "rejected")

    return mutate(root, "record-status", apply)


def technical_retry(root, attempt_id):
    """Bound read-only retries or prepare a confirmed-terminal transient resubmission. Never calls a provider."""

    def apply(s):
        j = s["jobs"][attempt_id]
        require(
            j["error_category"] == "transient",
            "only confirmed transient read-only failures may retry",
        )
        if j["state"] == "failed":
            sh = s["shots"][j["shot_id"]]
            require(
                sh["state"] == "rejected",
                "failed shot must be rejected before technical retry",
            )
            require(
                sh.get("technical_retries_used", 0)
                < s["config"]["max_technical_retries"],
                "technical retry budget exhausted",
            )
            sh["technical_retries_used"] = sh.get("technical_retries_used", 0) + 1
            sh["technical_retry_pending"] = True
            transition(sh, "ready")
            return {
                "action": "prepare new durable intent for confirmed transient failure",
                "count": sh["technical_retries_used"],
                "generation_resubmission": False,
                "billing": "fresh exact-request operator approval required",
            }
        require(
            j["technical_retries"] < s["config"]["max_technical_retries"],
            "technical retry budget exhausted",
        )
        require(s["capabilities"]["status_tool"], "status polling unsupported")
        j["technical_retries"] += 1
        return {
            "action": "read-only status retry",
            "count": j["technical_retries"],
            "generation_resubmission": False,
        }

    return mutate(root, "technical-retry", apply)


def upload_record(root, attempt_id, data):
    require(
        set(data) == {"asset_id", "source_id", "source_hash", "account_scope"},
        "invalid upload record",
    )
    no_secrets(data)

    def apply(s):
        j = s["jobs"][attempt_id]
        require(data["account_scope"] == j["account_scope"], "upload account mismatch")
        require(
            data["source_id"] in s["assets"]
            and data["source_hash"] == s["assets"][data["source_id"]]["sha256"],
            "upload source hash mismatch",
        )
        require(
            data["source_id"] in {x["id"] for x in j["reference_hashes"]},
            "upload outside request scope",
        )
        j["upload_ids"].append(copy.deepcopy(data))

    return mutate(root, "record-upload", apply)


def request_draft(root, shot_id, request):
    from .state import read

    s = read(root)
    sh = s["shots"][shot_id]
    verify_refs(root, s, sh)
    no_secrets(request)
    c = s["capabilities"]
    require(c is not None, "capabilities required")
    refs = [
        {"id": r["id"], "role": r["role"], "sha256": s["assets"][r["id"]]["sha256"]}
        for r in sh["references"]
    ]
    fp = canonical_hash(
        {
            "prompt": request["prompt"],
            "references": refs,
            "settings": request["settings"],
            "mode": request["reference_mode"],
            "model_id": c["model_id"],
            "account_scope": c["account_scope"],
        }
    )
    return {
        "request_fingerprint": fp,
        "request": request,
        "reference_hashes": refs,
        "next": "Human reviews exact prompt/references/settings/workspace/credit cap. Record a new single-use approval for this fingerprint before record-intent.",
    }
