"""Approved-only FFmpeg assembly with explicit trims, aspect preservation, and verification."""

import shutil
import uuid
from .schemas import safe, require, load
from .state import mutate, atomic, transition
from .timeline import validate_timeline
from .evidence import run, probe
from .assets import digest


def assemble(root, timeline):
    def apply(s):
        duration = validate_timeline(root, s, timeline)
        run_id = "assembly_" + uuid.uuid4().hex
        base = f"output/{run_id}"
        out = safe(root, base)
        out.mkdir(parents=True)
        parts = []
        for i, c in enumerate(timeline["clips"]):
            sh = s["shots"][c["shot_id"]]
            src = safe(root, sh["candidate"]["path"], True)
            part = out / f"part-{i:04d}.mp4"
            vf = f"scale={timeline['width']}:{timeline['height']}:force_original_aspect_ratio=decrease,pad={timeline['width']}:{timeline['height']}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={timeline['fps']}"
            run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-xerror",
                    "-protocol_whitelist",
                    "file,pipe",
                    "-i",
                    str(src),
                    "-ss",
                    str(c["in"]),
                    "-t",
                    str(c["out"] - c["in"]),
                    "-map",
                    "0:v:0",
                    "-vf",
                    vf,
                    "-an",
                    "-c:v",
                    "libx264",
                    "-preset",
                    "medium",
                    "-crf",
                    "18",
                    "-pix_fmt",
                    "yuv420p",
                    str(part),
                ],
                300,
            )
            parts.append(part)
        listing = out / "concat.txt"
        listing.write_text(
            "".join(f"file '{p.name}'\n" for p in parts), encoding="utf-8"
        )
        silent = out / "picture.mp4"
        run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-xerror",
                "-f",
                "concat",
                "-safe",
                "1",
                "-i",
                str(listing),
                "-c",
                "copy",
                str(silent),
            ],
            300,
        )
        final = out / "final-master.mp4"
        if timeline.get("audio"):
            audio = safe(root, timeline["audio"]["path"], True)
            run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-xerror",
                    "-protocol_whitelist",
                    "file,pipe",
                    "-i",
                    str(silent),
                    "-i",
                    str(audio),
                    "-map",
                    "0:v:0",
                    "-map",
                    "1:a:0",
                    "-af",
                    "apad,loudnorm=I=-18:TP=-1.5:LRA=11,alimiter=limit=0.95",
                    "-t",
                    str(duration),
                    "-c:v",
                    "copy",
                    "-c:a",
                    "aac",
                    "-movflags",
                    "+faststart",
                    str(final),
                ],
                300,
            )
        else:
            shutil.copyfile(silent, final)
        # Assembly may exceed individual clip's 600-second bound; decode final separately.
        meta = probe(final)
        require(
            abs(meta["duration"] - duration) <= max(0.15, len(parts) / timeline["fps"]),
            "final duration mismatch",
        )
        qc = run(
            [
                "ffmpeg",
                "-hide_banner",
                "-nostats",
                "-xerror",
                "-i",
                str(final),
                "-vf",
                "blackdetect=d=0.1:pic_th=0.98",
                "-af",
                "volumedetect",
                "-f",
                "null",
                "-",
            ],
            600,
        )
        require(
            "black_start:" not in qc.stderr,
            "unexpected black frames in master; inspect before release",
        )
        import re

        peaks = re.findall(r"max_volume: ([\-\d.]+) dB", qc.stderr)
        require(
            not peaks or max(map(float, peaks)) < 0,
            "audio clipping risk: review master",
        )
        review = out / "review-master.mp4"
        run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-xerror",
                "-i",
                str(final),
                "-c:v",
                "libx264",
                "-crf",
                "24",
                "-preset",
                "medium",
                "-c:a",
                "aac",
                "-movflags",
                "+faststart",
                str(review),
            ],
            600,
        )
        require(
            abs(probe(review)["duration"] - duration) <= 0.2, "review duration mismatch"
        )
        report = {
            "schema_version": 1,
            "synthetic": s["config"]["synthetic"],
            "timeline": timeline,
            "duration": meta["duration"],
            "expected_duration": duration,
            "metadata": meta,
            "final_hash": digest(final),
            "review_hash": digest(review),
            "shots": [
                {
                    k: sh.get(k)
                    for k in (
                        "id",
                        "room",
                        "purpose",
                        "duration",
                        "references",
                        "review",
                        "candidate",
                        "history",
                    )
                }
                for sh in sorted(s["shots"].values(), key=lambda x: x["position"])
            ],
            "reviews": {
                i: load(safe(root, sh["review"], True)) for i, sh in s["shots"].items()
            },
            "continuity": s["continuity"],
            "unresolved_issues": [],
            "audio_policy": "supplied rights-confirmed track normalized"
            if timeline.get("audio")
            else "silent picture master; generated audio excluded unless supplied with rights attestation",
            "validation": {
                "decode": True,
                "duration": True,
                "all_shots": True,
                "black_frames": False,
                "audio_peak_db": peaks,
            },
        }
        atomic(out / "manifest.json", report)
        for sh in s["shots"].values():
            if sh["state"] == "approved":
                transition(sh, "assembled")
        for p in [*parts, listing, silent]:
            p.unlink()
        return {
            "final": f"{base}/final-master.mp4",
            "review": f"{base}/review-master.mp4",
            "manifest": f"{base}/manifest.json",
            "duration": meta["duration"],
        }

    return mutate(root, "assemble", apply)
