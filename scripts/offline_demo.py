"""Offline acceptance only: fake provider + FFmpeg test patterns. No network calls."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import fixtures
from archfilm import approval, diagnostics, export, recovery, state, timeline


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--project", required=True)
    a = p.parse_args()
    root = Path(a.project).resolve()
    fixtures.base_project(root, media=True)
    # Deliberately reject a technically valid synthetic first take despite perfect scores.
    fixtures.candidate(root, real=True)
    r = fixtures.review(root)
    r["hard_gates"]["morphing"] = "fail"
    rejected = approval.approve(root, "s1", r)
    recovery.retake(root, "s1", fixtures.retake_proposal(root))
    fixtures.candidate(
        root, "s1", real=True, prompt="SYNTHETIC corrected simpler test motion"
    )
    approval.approve(root, "s1", fixtures.review(root), human=fixtures.HUMAN)
    for shot in ("s2", "s3"):
        fixtures.candidate(root, shot, real=True)
        approval.approve(root, shot, fixtures.review(root, shot), human=fixtures.HUMAN)
    approval.lock_pilots(
        root, "SIMULATED_OPERATOR", "SYNTHETIC calibration; not live approval"
    )
    diagnostics.resume(root)
    timeline.continuity(root, fixtures.continuity_report(root))
    result = export.assemble(root, fixtures.film_timeline(root))
    summary = {
        "synthetic": True,
        "provider": "mock only; no requests",
        "review": "simulated; no real AI vision or human approval",
        "rejection_exercised": rejected["decision"],
        "resume": True,
        "result": result,
        "live_connector_verified": False,
        "windows_host_verified": False,
    }
    state.atomic(root / "acceptance-summary.json", summary)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
