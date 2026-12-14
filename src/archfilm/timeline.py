"""Continuity attestation bound to approved candidate identities and explicit edits."""

from .schemas import require, no_secrets, safe, number, load
from .state import mutate, now
from .approval import evidence_binding
from .assets import digest
from .provider_state import canonical_hash


def approved_bindings(root, s):
    require(s["shots"], "no shots")
    require(s["pilot_lock"], "human pilot/rubric approval required")
    result = {}
    for sh in s["shots"].values():
        require(
            sh["state"] in ("approved", "assembled"),
            "every shot must be approved; no silent omission",
        )
        evidence_binding(root, s, sh)
        require(
            digest(safe(root, sh["review"], True)) == sh["review_hash"],
            "review changed",
        )
        result[sh["id"]] = sh["candidate"]["sha256"]
    return result


def continuity(root, report):
    no_secrets(report)

    def apply(s):
        bindings = approved_bindings(root, s)
        require(
            report.get("candidate_hashes") == bindings,
            "continuity candidate set mismatch",
        )
        require(
            report.get("reviewer") and report.get("images_inspected") is True,
            "continuity must inspect actual images",
        )
        require(
            report.get("unresolved") == [], "resolve continuity issues before assembly"
        )
        ordered = sorted(s["shots"].values(), key=lambda x: x["position"])
        pairs = [[a["id"], b["id"]] for a, b in zip(ordered, ordered[1:])]
        require(
            [x.get("shots") for x in report.get("pairs", [])] == pairs,
            "continuity must cover every adjacent pair",
        )
        for p in report["pairs"]:
            require(
                p.get("transition") in ("hard_cut", "seamless")
                and p.get("pass") is True,
                "continuity pair failed",
            )
            a, b = (s["shots"][x] for x in p["shots"])
            expected = [
                load(safe(root, a["candidate"]["evidence"], True))["frames"][-1][
                    "path"
                ],
                load(safe(root, b["candidate"]["evidence"], True))["frames"][0]["path"],
            ]
            require(
                p.get("endpoint_images") == expected, "pair endpoint evidence mismatch"
            )
            for k in (
                "connectivity",
                "camera_direction",
                "materials_lighting",
                "pacing",
            ):
                require(
                    isinstance(p.get(k), str) and p[k].strip(),
                    f"continuity needs {k} finding",
                )
            require(
                p["transition"] == b["transition"], "transition differs from shot plan"
            )
        s["continuity"] = {
            "report": report,
            "timestamp": now(),
            "binding": canonical_hash(bindings),
        }
        return s["continuity"]

    return mutate(root, "continuity", apply)


def validate_timeline(root, s, t):
    no_secrets(t)
    bindings = approved_bindings(root, s)
    require(
        s["continuity"] and s["continuity"]["binding"] == canonical_hash(bindings),
        "global continuity review required",
    )
    require(
        isinstance(t, dict) and t.get("schema_version") == 1,
        "timeline version required",
    )
    clips = t.get("clips", [])
    ordered = sorted(s["shots"].values(), key=lambda x: x["position"])
    require(
        [c.get("shot_id") for c in clips] == [x["id"] for x in ordered],
        "timeline missing, duplicate, or reordered shots",
    )
    duration = 0
    for c in clips:
        sh = s["shots"][c["shot_id"]]
        require(
            c.get("candidate_hash") == bindings[sh["id"]], "timeline stale candidate"
        )
        require(
            number(c.get("in"), 0, 600)
            and number(c.get("out"), 0, 600)
            and c["out"] > c["in"],
            "invalid trim",
        )
        require(
            c["out"] <= sh["candidate"]["metadata"]["duration"] + 0.001,
            "trim outside clip",
        )
        require(
            c.get("transition") == sh["transition"], "timeline/plan transition mismatch"
        )
        if (
            c["in"] > 0
            or abs(c["out"] - sh["candidate"]["metadata"]["duration"]) > 0.01
        ):
            require(
                t.get("trim_approval", {}).get("operator")
                and t["trim_approval"].get("rationale"),
                "trim endpoints need human continuity reapproval",
            )
        duration += c["out"] - c["in"]
    target = s["config"]["target_duration"]
    if target and abs(duration - target) > 0.1:
        require(
            t.get("duration_approval", {}).get("operator")
            and t["duration_approval"].get("rationale"),
            "target mismatch needs explicit approval; no stretching",
        )
    for k in ("width", "height"):
        require(
            type(t.get(k)) is int and 16 <= t[k] <= 3840 and t[k] % 2 == 0,
            "even output dimensions 16–3840 required",
        )
    require(type(t.get("fps")) is int and 12 <= t["fps"] <= 60, "fps must be 12–60")
    for sh in ordered:
        v = next(
            x
            for x in sh["candidate"]["metadata"]["streams"]
            if x["codec_type"] == "video"
        )
        require(
            t["width"] <= v["width"] and t["height"] <= v["height"],
            "upscaling disabled; choose dimensions no larger than sources",
        )
    audio = t.get("audio")
    if audio:
        require(
            audio.get("rights_confirmed") is True
            and audio.get("operator")
            and audio.get("rights_basis"),
            "audio rights attestation required",
        )
        safe(root, audio.get("path"), True)
    return duration
