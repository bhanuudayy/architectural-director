"""JSON-only command interface. All production inputs stay under the selected root."""

import argparse
import json
import sys
from pathlib import Path
from . import (
    assets,
    approval,
    diagnostics,
    evidence,
    export,
    provider_state,
    recovery,
    scheduler,
    schemas,
    state,
    timeline,
)


def parser():
    p = argparse.ArgumentParser(
        prog="archfilm",
        description="Offline architectural filmmaking state and evidence harness",
    )
    p.add_argument(
        "--project",
        default=".",
        help="authorized project root (host path; all other production paths relative)",
    )
    sub = p.add_subparsers(dest="command", required=True)
    x = sub.add_parser("init")
    x.add_argument("path")
    x.add_argument("--name", required=True)
    x.add_argument("--target", type=float)
    x.add_argument("--workers", type=int, default=3)
    x.add_argument("--synthetic", action="store_true")
    for cmd in ("doctor", "inventory", "next", "status", "resume"):
        sub.add_parser(cmd)
    for cmd in (
        "plan-validate",
        "capabilities",
        "bibles",
        "continuity",
        "assemble",
        "configure-policy",
    ):
        x = sub.add_parser(cmd)
        x.add_argument("--file", required=True)
    x = sub.add_parser("prepare")
    x.add_argument("shot")
    x.add_argument("--worker", type=int, default=1)
    x = sub.add_parser("worker-result")
    x.add_argument("--scope", required=True)
    x.add_argument("--file", required=True)
    x = sub.add_parser("request-draft")
    x.add_argument("shot")
    x.add_argument("--file", required=True)
    x = sub.add_parser("resolve-evidence")
    x.add_argument("shot")
    x.add_argument("--file", required=True)
    x = sub.add_parser("record-intent")
    x.add_argument("shot")
    x.add_argument("--file", required=True)
    x = sub.add_parser("record-job")
    x.add_argument("attempt")
    x.add_argument("job_id")
    for cmd in ("record-status", "reconcile"):
        x = sub.add_parser(cmd)
        x.add_argument("attempt", nargs="?" if cmd == "reconcile" else None)
        x.add_argument("--state", choices=sorted(provider_state.EDGES))
        x.add_argument("--message", default="")
        x.add_argument("--category")
        x.add_argument("--resolution-file")
        x.add_argument("--retry-after", type=float)
    x = sub.add_parser("technical-retry")
    x.add_argument("attempt")
    x = sub.add_parser("record-upload")
    x.add_argument("attempt")
    x.add_argument("--file", required=True)
    x = sub.add_parser("import-take")
    x.add_argument("attempt")
    x.add_argument("path")
    x = sub.add_parser("evidence")
    x.add_argument("shot")
    x.add_argument("--fps", type=float, default=2)
    x.add_argument("--black", type=float, default=0.98)
    x.add_argument("--freeze", type=float, default=1)
    x.add_argument("--cut", type=float, default=0.35)
    for cmd in ("review-validate", "approve"):
        x = sub.add_parser(cmd)
        x.add_argument("shot")
        x.add_argument("--file", required=True)
        if cmd == "approve":
            x.add_argument("--second-file")
            x.add_argument("--human-file")
    x = sub.add_parser("review-context")
    x.add_argument("shot")
    x = sub.add_parser("reference-evidence")
    x.add_argument("asset")
    x.add_argument("--fps", type=float, default=2)
    x = sub.add_parser("pilot-lock")
    x.add_argument("--operator", required=True)
    x.add_argument("--rationale", required=True)
    for cmd in ("retake", "fallback"):
        x = sub.add_parser(cmd)
        x.add_argument("shot")
        x.add_argument("--file", required=True)
    x = sub.add_parser("split")
    x.add_argument("shot")
    x.add_argument("--file", required=True)
    x.add_argument("--operator", required=True)
    x.add_argument("--rationale", required=True)
    x = sub.add_parser("package-skill")
    x.add_argument("--repo", default=".")
    x.add_argument("--output", default="dist")
    return p


def bibles(root, data):
    schemas.no_secrets(data)
    schemas.require(
        set(data) == {"architecture", "visual"},
        "architecture and visual bible required",
    )

    def apply(s):
        arch = data["architecture"]
        visual = data["visual"]
        schemas.require(
            set(arch) == {"confirmed", "hypotheses", "missing", "conflicts"},
            "separate confirmed facts, hypotheses, missing information and conflicts",
        )
        schemas.require(
            arch["confirmed"] and not arch["conflicts"],
            "confirmed evidence required; resolve material conflicts",
        )
        for fact in arch["confirmed"]:
            schemas.require(
                set(fact) == {"fact", "reference_ids", "confidence"}
                and fact["fact"]
                and fact["confidence"] == "high",
                "confirmed fact requires high confidence",
            )
            schemas.require(
                fact["reference_ids"]
                and set(fact["reference_ids"]) <= set(s["assets"]),
                "bible fact references missing",
            )
        schemas.require(
            all(
                visual.get(k)
                for k in (
                    "lighting",
                    "palette",
                    "lens_language",
                    "motion",
                    "realism",
                    "prohibited_changes",
                )
            ),
            "visual bible incomplete",
        )
        schemas.require(
            not s["jobs"],
            "bibles locked after production starts; material changes need new project and pilots",
        )
        s["bibles"] = data
        state.atomic(schemas.safe(root, "state/bibles.json"), data)

    return state.mutate(root, "bibles", apply)


def dispatch(a):
    root = Path(a.project).absolute()
    schemas.require(not root.is_symlink(), "project symlink forbidden")
    root = root.resolve()

    def doc(path):
        return schemas.load(schemas.safe(root, path, True))

    c = a.command
    if c == "init":
        return state.initialize(a.path, a.name, a.target, a.workers, a.synthetic)
    if c == "doctor":
        return diagnostics.doctor(
            root if (root / "state/events.jsonl").exists() else None
        )
    if c == "inventory":
        return assets.inventory(root)
    if c == "plan-validate":
        return scheduler.plan(root, doc(a.file))
    if c == "configure-policy":
        return state.configure_policy(root, doc(a.file))
    if c == "bibles":
        return bibles(root, doc(a.file))
    if c == "next":
        return scheduler.next_work(root)
    if c == "prepare":
        return scheduler.prepare(root, a.shot, a.worker)
    if c == "worker-result":
        return scheduler.worker_result(root, a.scope, doc(a.file))
    if c == "capabilities":
        return provider_state.capabilities(root, doc(a.file))
    if c == "request-draft":
        return provider_state.request_draft(root, a.shot, doc(a.file))
    if c == "resolve-evidence":
        return scheduler.resolve_evidence(root, a.shot, doc(a.file))
    if c == "record-intent":
        return provider_state.record_intent(root, a.shot, doc(a.file))
    if c == "record-job":
        return provider_state.record_job(root, a.attempt, a.job_id)
    if c in ("record-status", "reconcile"):
        if c == "reconcile" and not a.state:
            return diagnostics.status(root)
        schemas.require(a.attempt and a.state, "attempt and --state required")
        return provider_state.record_status(
            root,
            a.attempt,
            a.state,
            a.message,
            a.category,
            doc(a.resolution_file) if a.resolution_file else None,
            a.retry_after,
        )
    if c == "technical-retry":
        return provider_state.technical_retry(root, a.attempt)
    if c == "record-upload":
        return provider_state.upload_record(root, a.attempt, doc(a.file))
    if c == "import-take":
        return evidence.import_take(root, a.attempt, a.path)
    if c == "evidence":
        return evidence.make_evidence(root, a.shot, a.fps, a.black, a.freeze, a.cut)
    if c == "review-validate":
        s = state.read(root)
        report = doc(a.file)
        v, score = approval.verdict(root, s, s["shots"][a.shot], report)
        return {"valid": True, "policy_verdict": v, "weighted_score": score}
    if c == "approve":
        return approval.approve(
            root,
            a.shot,
            doc(a.file),
            doc(a.second_file) if a.second_file else None,
            doc(a.human_file) if a.human_file else None,
        )
    if c == "review-context":
        return approval.review_context(root, a.shot)
    if c == "reference-evidence":
        return evidence.reference_evidence(root, a.asset, a.fps)
    if c == "pilot-lock":
        return approval.lock_pilots(root, a.operator, a.rationale)
    if c == "retake":
        return recovery.retake(root, a.shot, doc(a.file))
    if c == "fallback":
        return recovery.fallback(root, a.shot, doc(a.file))
    if c == "split":
        return recovery.split(root, a.shot, doc(a.file), a.operator, a.rationale)
    if c == "continuity":
        return timeline.continuity(root, doc(a.file))
    if c == "status":
        return diagnostics.status(root)
    if c == "resume":
        return diagnostics.resume(root)
    if c == "assemble":
        return export.assemble(root, doc(a.file))
    if c == "package-skill":
        from .packaging import package

        return package(Path(a.repo), a.output)
    raise ValueError("unsupported command")


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        result = dispatch(args)
        print(
            json.dumps(
                {"ok": True, "result": result},
                ensure_ascii=False,
                allow_nan=False,
                indent=2,
            )
        )
        return (
            3
            if args.command == "doctor" and not (result["ffmpeg"] and result["ffprobe"])
            else 0
        )
    except (ValueError, KeyError, TypeError, OSError) as e:
        message = str(e)
        print(json.dumps({"ok": False, "error": message}, ensure_ascii=False))
        return (
            4
            if "another writer" in message
            else 3
            if " missing; see Windows" in message
            else 2
        )


if __name__ == "__main__":
    sys.exit(main())
