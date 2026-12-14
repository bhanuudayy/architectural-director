"""No live outage claims. Local policy recommendations, never implicit slot release."""

import platform
import random
import shutil
from datetime import datetime, timezone
from .state import read, atomic
from .schemas import safe


def doctor(root=None):
    d = {
        "python": platform.python_version(),
        "os": platform.system(),
        "machine": platform.machine(),
        "cpu": platform.processor(),
        "ffmpeg": bool(shutil.which("ffmpeg")),
        "ffprobe": bool(shutil.which("ffprobe")),
        "gpu": "unknown; optional",
        "connector": "unverified: head must discover in authorized Cowork session",
        "authentication": "unverified",
        "billing": "blocked until per-attempt approval",
        "blender": "no integration installed by harness",
        "host_execution": "verify shared-folder mapping in Cowork; otherwise manual PowerShell handoff",
    }
    if root:
        d["production"] = status(root)
    return d


def job_diagnostic(j, config, capabilities, at=None):
    t = at or datetime.now(timezone.utc)
    elapsed = max(0, (t - datetime.fromisoformat(j["last_progress"])).total_seconds())
    mins = elapsed / 60
    terminal = j["state"] in ("succeeded", "failed", "canceled")
    stop = mins >= config["poll_stop_minutes"]
    checked = (
        datetime.fromisoformat(j["last_checked"]) if j.get("last_checked") else None
    )
    delay = max(
        j.get("retry_after") or 0,
        min(300, 5 * 2 ** min(j["poll_count"], 6)) * random.uniform(0.8, 1.2),
    )
    poll_supported = bool(capabilities and capabilities.get("status_tool"))
    level = (
        "terminal"
        if terminal
        else (
            "polling_stopped"
            if stop
            else "stalled"
            if mins >= config["poll_stall_minutes"]
            else "warning"
            if mins >= config["poll_warn_minutes"]
            else "active"
        )
    )
    return {
        "attempt_id": j["id"],
        "provider_job_id": j["provider_job_id"],
        "state": j["state"],
        "minutes_without_progress": round(mins, 2),
        "last_successful_progress": j["last_progress"],
        "last_checked": j["last_checked"],
        "provider_message": j["provider_message"],
        "error_category": j["error_category"],
        "level": level,
        "slot_preserved": not terminal,
        "next_poll_delay_seconds": round(delay, 2),
        "poll_due": bool(
            poll_supported
            and not terminal
            and not stop
            and (checked is None or (t - checked).total_seconds() >= delay)
        ),
        "next_action": "inspect candidate"
        if j["state"] == "succeeded"
        else "operator reconcile using provider UI; do not resubmit"
        if stop
        or not poll_supported
        or j["state"] in ("submission_unknown", "status_unknown")
        else "bounded read-only status check when due; no resubmission",
    }


def status(root):
    s = read(root)
    return {
        "revision": s["revision"],
        "project": s["config"],
        "pilot_locked": bool(s["pilot_lock"]),
        "shots": {i: x["state"] for i, x in s["shots"].items()},
        "jobs": [
            job_diagnostic(j, s["config"], s["capabilities"])
            for j in s["jobs"].values()
        ],
    }


def resume(root):
    from .state import lock

    with lock(root):
        s = read(root)
        atomic(safe(root, "state/current.json"), s)
        for j in s["jobs"].values():
            atomic(safe(root, f"jobs/{j['id']}/request.json"), j)
    return {
        "resumed": True,
        "status": status(root),
        "warning": "No background execution while Cowork is closed; head must reconcile occupied slot.",
    }
