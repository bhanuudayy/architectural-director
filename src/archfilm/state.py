"""Single writer, revision checks, fsynced append-only journal and recoverable snapshot.
The journal is authoritative. A crash after journal fsync but before snapshot is safe.
A partial/corrupt journal blocks mutations; never auto-drop an ambiguous intent.
"""

import copy
import json
import os
import tempfile
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from .schemas import require, safe


def now():
    return datetime.now(timezone.utc).isoformat()


def atomic(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".pending-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            json.dump(
                value, f, ensure_ascii=False, allow_nan=False, sort_keys=True, indent=2
            )
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


@contextmanager
def lock(root):
    p = safe(root, "state/writer.lock")
    p.parent.mkdir(parents=True, exist_ok=True)
    f = p.open("a+b")
    if f.tell() == 0:
        f.write(b"0")
        f.flush()
    f.seek(0)
    try:
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        f.close()
        raise ValueError("project has another writer; retry after it finishes")
    try:
        yield
    finally:
        f.seek(0)
        if os.name == "nt":
            msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            fcntl.flock(f, fcntl.LOCK_UN)
        f.close()


def read(root):
    journal = safe(root, "state/events.jsonl")
    require(journal.exists(), "project not initialized")
    last = None
    with journal.open(encoding="utf-8") as f:
        for line in f:
            require(
                line.endswith("\n"),
                "partial journal: preserve files and request manual recovery",
            )
            e = json.loads(line)
            require(
                e["revision"] == (0 if last is None else last["revision"] + 1),
                "journal revision gap",
            )
            last = e
    require(
        last is not None and last["state"]["schema_version"] == 1,
        "unsupported/empty state",
    )
    return last["state"]


def commit(root, state, action, previous):
    state["revision"] = previous + 1
    event = {
        "schema_version": 1,
        "revision": state["revision"],
        "timestamp": now(),
        "action": action,
        "state": state,
    }
    p = safe(root, "state/events.jsonl")
    with p.open("a", encoding="utf-8", newline="\n") as f:
        f.write(
            json.dumps(event, ensure_ascii=False, allow_nan=False, sort_keys=True)
            + "\n"
        )
        f.flush()
        os.fsync(f.fileno())
    atomic(safe(root, "state/current.json"), state)


def mutate(root, action, fn, revision=None):
    with lock(root):
        s = read(root)
        require(revision is None or revision == s["revision"], "stale revision")
        candidate = copy.deepcopy(s)
        result = fn(candidate)
        commit(root, candidate, action, s["revision"])
        return result if result is not None else candidate


SHOT_EDGES = {
    "planned": {"blocked_evidence", "ready", "needs_human"},
    "blocked_evidence": {"ready", "needs_human"},
    "ready": {"submitted", "needs_human"},
    "submitted": {"awaiting_provider", "candidate_ready", "rejected", "needs_human"},
    "awaiting_provider": {"candidate_ready", "rejected", "needs_human"},
    "candidate_ready": {"reviewing", "needs_human"},
    "reviewing": {"approved", "rejected", "needs_human"},
    "rejected": {"ready", "needs_human", "fallback_proposed"},
    "needs_human": {"ready", "reviewing", "approved", "rejected", "fallback_proposed"},
    "fallback_proposed": {"needs_human", "ready"},
    "approved": {"assembled", "needs_human"},
    "assembled": set(),
}


def transition(shot, target):
    require(
        target in SHOT_EDGES.get(shot["state"], set()),
        f"illegal shot transition {shot['state']} -> {target}",
    )
    shot["state"] = target


def initialize(root, name, target=None, workers=3, synthetic=False):
    from .schemas import number

    require(type(workers) is int and 3 <= workers <= 5, "workers must be 3–5")
    require(target is None or number(target, 0.1, 7200), "invalid target duration")
    root = Path(root)
    require(not root.is_symlink(), "symlink root forbidden")
    root.mkdir(parents=True, exist_ok=True)
    for d in ("assets", "references", "shots", "jobs", "reviews", "state", "output"):
        safe(root, d).mkdir(exist_ok=True)
    with lock(root):
        require(
            not safe(root, "state/events.jsonl").exists(), "project already initialized"
        )
        config = {
            "name": name,
            "target_duration": target,
            "workers": workers,
            "max_creative_attempts": 5,
            "max_technical_retries": 3,
            "slot_limit": 1,
            "requested_model": "Seedance 2.5",
            "synthetic": synthetic,
            "poll_warn_minutes": 15,
            "poll_stall_minutes": 60,
            "poll_stop_minutes": 120,
        }
        s = {
            "schema_version": 1,
            "revision": 0,
            "config": config,
            "assets": {},
            "shots": {},
            "jobs": {},
            "pilot_lock": None,
            "capabilities": None,
            "continuity": None,
        }
        atomic(safe(root, "project.json"), config)
        commit(root, s, "init", -1)
    return s


def configure_policy(root, policy):
    from .schemas import no_secrets, number

    no_secrets(policy)
    require(
        policy.get("operator") and policy.get("rationale"),
        "operator policy authorization/rationale required",
    )
    allowed = {
        "workers",
        "max_creative_attempts",
        "max_technical_retries",
        "poll_warn_minutes",
        "poll_stall_minutes",
        "poll_stop_minutes",
    }
    require(
        set(policy) <= allowed | {"operator", "rationale"},
        "unsupported policy; generation slot remains fixed at one",
    )

    def apply(s):
        require(
            s["pilot_lock"] or not s["jobs"],
            "policy changes during production require calibrated pilots",
        )
        cfg = dict(s["config"])
        for key in allowed:
            if key in policy:
                cfg[key] = policy[key]
        require(
            type(cfg["workers"]) is int and 3 <= cfg["workers"] <= 5,
            "workers must be 3–5",
        )
        require(
            type(cfg["max_creative_attempts"]) is int
            and 1 <= cfg["max_creative_attempts"] <= 20,
            "creative budget must be 1–20",
        )
        require(
            type(cfg["max_technical_retries"]) is int
            and 0 <= cfg["max_technical_retries"] <= 10,
            "technical budget must be 0–10",
        )
        require(
            all(
                number(cfg[k], 1, 1440)
                for k in (
                    "poll_warn_minutes",
                    "poll_stall_minutes",
                    "poll_stop_minutes",
                )
            ),
            "invalid poll thresholds",
        )
        require(
            cfg["poll_warn_minutes"]
            < cfg["poll_stall_minutes"]
            < cfg["poll_stop_minutes"],
            "poll thresholds must increase",
        )
        s["config"] = cfg
        s.setdefault("policy_history", []).append(
            {"timestamp": now(), "authorization": policy}
        )

    return mutate(root, "configure-policy", apply)
