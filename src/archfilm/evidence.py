"""Bounded FFmpeg operations using argument arrays, no shell. Evidence is immutable."""

import json
import re
import shutil
import subprocess
import uuid
from pathlib import Path
from .schemas import require, safe, number
from .assets import digest
from .state import atomic, mutate, transition, now


def run(args, timeout=180):
    require(shutil.which(args[0]) is not None, f"{args[0]} missing; see Windows setup")
    try:
        r = subprocess.run(
            args,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as e:
        raise ValueError(
            "local processing timeout; reduce clip size or inspect manually"
        ) from e
    require(
        r.returncode == 0,
        "media tool failed: " + re.sub(r"https?://\S+", "[redacted]", r.stderr[-1500:]),
    )
    return r


def probe(path):
    r = run(
        [
            "ffprobe",
            "-v",
            "error",
            "-protocol_whitelist",
            "file,pipe",
            "-format_whitelist",
            "mov,matroska,webm,avi,png_pipe,ppm_pipe,jpeg_pipe,webp_pipe,image2,tiff_pipe,exr_pipe,wav,mp3,flac,ogg",
            "-show_streams",
            "-show_format",
            "-of",
            "json",
            str(path),
        ],
        60,
    )
    d = json.loads(r.stdout)
    streams = [
        {
            k: v
            for k, v in x.items()
            if k
            in (
                "index",
                "codec_type",
                "codec_name",
                "width",
                "height",
                "r_frame_rate",
                "avg_frame_rate",
                "duration",
                "nb_frames",
                "sample_rate",
                "channels",
                "time_base",
            )
        }
        for x in d["streams"]
    ]
    return {
        "duration": float(d.get("format", {}).get("duration", 0)),
        "format": d.get("format", {}).get("format_name"),
        "streams": streams,
    }


def validate_video(path):
    d = probe(path)
    v = next((x for x in d["streams"] if x["codec_type"] == "video"), None)
    require(
        v is not None and number(d["duration"], 0.1, 600),
        "video duration must be .1–600 seconds",
    )
    require(
        v.get("width", 0) > 0
        and v.get("height", 0) > 0
        and v["width"] * v["height"] <= 16777216,
        "invalid/oversize video",
    )
    require(
        Path(path).stat().st_size <= 5_000_000_000,
        "video too large for local bounded processing",
    )
    run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-xerror",
            "-protocol_whitelist",
            "file,pipe",
            "-i",
            str(path),
            "-map",
            "0:v:0",
            "-f",
            "null",
            "-",
        ],
        180,
    )
    return d


def import_take(root, attempt_id, relative_path):
    src = safe(root, relative_path, True)
    require(
        relative_path.startswith(("assets/", "output/", "jobs/")),
        "download inside assets/, jobs/, or output/",
    )

    def apply(s):
        j = s["jobs"][attempt_id]
        require(
            j["state"] == "succeeded",
            "provider must be confirmed succeeded before import",
        )
        sh = s["shots"][j["shot_id"]]
        require(
            sh["state"] in ("submitted", "awaiting_provider"),
            "candidate already imported or shot not awaiting",
        )
        metadata = validate_video(src)
        rel = f"jobs/{attempt_id}/candidate{src.suffix.lower()}"
        dst = safe(root, rel)
        require(not dst.exists(), "candidate immutable: destination exists")
        dst.parent.mkdir(parents=True, exist_ok=True)
        before = digest(src)
        shutil.copyfile(src, dst)
        require(
            digest(dst) == before and digest(src) == before,
            "candidate changed during copy",
        )
        sh["candidate"] = {
            "path": rel,
            "sha256": before,
            "metadata": metadata,
            "attempt_id": attempt_id,
            "imported_at": now(),
            "evidence": None,
        }
        transition(sh, "candidate_ready")
        return sh["candidate"]

    return mutate(root, "import-take", apply)


def make_evidence(root, shot_id, fps=2, black=0.98, freeze=1, cut=0.35):
    require(
        number(fps, 0.5, 10)
        and number(black, 0.5, 1)
        and number(freeze, 0.1, 60)
        and number(cut, 0.01, 1),
        "invalid evidence thresholds",
    )

    def apply(s):
        sh = s["shots"][shot_id]
        c = sh["candidate"]
        require(
            sh["state"] in ("candidate_ready", "reviewing", "needs_human") and c,
            "candidate unavailable",
        )
        src = safe(root, c["path"], True)
        require(digest(src) == c["sha256"], "candidate hash mismatch")
        metadata = validate_video(src)
        r = run(
            [
                "ffprobe",
                "-v",
                "error",
                "-protocol_whitelist",
                "file,pipe",
                "-select_streams",
                "v:0",
                "-show_entries",
                "frame=best_effort_timestamp_time",
                "-of",
                "json",
                str(src),
            ],
            120,
        )
        times = [
            float(x["best_effort_timestamp_time"])
            for x in json.loads(r.stdout)["frames"]
            if "best_effort_timestamp_time" in x
        ]
        require(times and len(times) <= 36000, "missing/too many frame timestamps")
        qc = run(
            [
                "ffmpeg",
                "-hide_banner",
                "-nostats",
                "-protocol_whitelist",
                "file,pipe",
                "-i",
                str(src),
                "-vf",
                f"blackdetect=d=0.1:pic_th={black},freezedetect=n=-50dB:d={freeze},select=gt(scene\\,{cut}),showinfo",
                "-af",
                "astats=metadata=1:reset=0",
                "-f",
                "null",
                "-",
            ]
        )
        flags = [
            x.strip()
            for x in qc.stderr.splitlines()
            if any(
                k in x
                for k in (
                    "black_start:",
                    "freeze_start:",
                    "freeze_end:",
                    "pts_time:",
                    "Peak level dB:",
                )
            )
        ]
        selected = [0]
        last = times[0]
        for i, t in enumerate(times[1:], 1):
            if t - last >= 1 / fps - 1e-6:
                selected.append(i)
                last = t
        if selected[-1] != len(times) - 1:
            selected.append(len(times) - 1)
        # Densify half a second around observed cuts/black/freeze boundaries.
        # Motion without detected cuts still needs an ordered-frame reviewer and denser pass if uncertain.
        import bisect

        flagged = []
        for line in flags:
            flagged.extend(
                float(x)
                for x in re.findall(
                    r"(?:pts_time:|black_start:|freeze_start:|freeze_end:)\s*([0-9.]+)",
                    line,
                )
            )
        for center in flagged[:300]:
            for step in range(-5, 6):
                target = center + step * 0.1
                if times[0] <= target <= times[-1]:
                    idx = bisect.bisect_left(times, target)
                    if idx < len(times):
                        selected.append(idx)
        selected = sorted(set(selected))
        require(len(selected) <= 6002, "too many evidence images")
        eid = "evidence_" + uuid.uuid4().hex
        base = f"jobs/{c['attempt_id']}/{eid}"
        out = safe(root, base)
        out.mkdir(parents=True)
        # Select original decoded frame indices; timestamp mapping is from ffprobe, not filename inference.
        expr = "+".join(f"eq(n,{i})" for i in selected)
        escaped = expr.replace(",", chr(92) + ",")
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
                "-vf",
                f"select={escaped},scale=960:960:force_original_aspect_ratio=decrease",
                "-fps_mode",
                "vfr",
                "-frames:v",
                str(len(selected)),
                str(out / "frame-%05d.png"),
            ]
        )
        frames = []
        for n, idx in enumerate(selected, 1):
            rel = f"{base}/frame-{n:05d}.png"
            p = safe(root, rel, True)
            frames.append(
                {
                    "path": rel,
                    "timestamp": times[idx] - times[0],
                    "source_frame": idx,
                    "sha256": digest(p),
                    "role": "start"
                    if idx == 0
                    else "end"
                    if idx == len(times) - 1
                    else "sample",
                }
            )
        sheets = []
        for offset in range(0, len(frames), 24):
            dest = out / f"contact-{offset // 24:03d}.jpg"
            import math

            count = min(24, len(frames) - offset)
            cols = min(6, count)
            rows = math.ceil(count / cols)
            run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-start_number",
                    str(offset + 1),
                    "-i",
                    str(out / "frame-%05d.png"),
                    "-vf",
                    f"scale=240:240:force_original_aspect_ratio=decrease,pad=240:240:(ow-iw)/2:(oh-ih)/2,tile={cols}x{rows}",
                    "-frames:v",
                    "1",
                    str(dest),
                ]
            )
            sheets.append(
                {
                    "path": dest.relative_to(Path(root).resolve()).as_posix()
                    if dest.is_absolute()
                    else dest.relative_to(root).as_posix(),
                    "frames": frames[offset : offset + 24],
                    "order": "left-to-right, top-to-bottom; use mapped timestamps",
                }
            )
        e = {
            "schema_version": 1,
            "candidate_hash": c["sha256"],
            "frames": frames,
            "contact_sheets": sheets,
            "fps_requested": fps,
            "thresholds": {"black": black, "freeze_seconds": freeze, "cut": cut},
            "densification": {
                "flagged_boundaries_seconds": flagged,
                "window_seconds": 0.5,
                "requested_step_seconds": 0.1,
            },
            "metadata": metadata,
            "technical_flags": flags,
            "decode_valid": True,
            "limitations": [
                "Metrics advisory; static shots may legitimately freeze.",
                "Images scaled preserving aspect; no numerical geometry proof.",
                "Reviewer must interpret cuts, flags and ordered motion frames.",
            ],
        }
        rel = f"{base}/manifest.json"
        atomic(safe(root, rel), e)
        c["evidence"] = rel
        if sh["state"] == "candidate_ready":
            transition(sh, "reviewing")
        return {
            "manifest": rel,
            "frame_count": len(frames),
            "technical_flags": flags,
            "contact_sheets": [x["path"] for x in sheets],
        }

    return mutate(root, "evidence", apply)


def reference_evidence(root, asset_id, fps=2):
    """Reuse the exact same extraction engine in an isolated synthetic processing view.
    Nothing is submitted; the source is only read. Derivatives remain labeled/source-bound.
    """
    import tempfile
    from .state import initialize
    from .state import read as read_state

    s = read_state(root)
    require(asset_id in s["assets"], "unknown source asset")
    a = s["assets"][asset_id]
    src = safe(root, a["path"], True)
    require(digest(src) == a["sha256"], "source changed")
    validate_video(src)
    # A temporary project isolates processing state, without modifying production shots/jobs.
    with tempfile.TemporaryDirectory(prefix="archfilm-reference-") as tmp:
        initialize(tmp, "derived-reference-processing", synthetic=True)
        dest = Path(tmp) / "assets/source.mp4"
        shutil.copyfile(src, dest)

        def scaffold(st):
            st["shots"] = {
                "source": {
                    "state": "candidate_ready",
                    "candidate": {
                        "path": "assets/source.mp4",
                        "sha256": a["sha256"],
                        "attempt_id": "derived",
                    },
                }
            }

        mutate(tmp, "reference-processing-only", scaffold)
        result = make_evidence(tmp, "source", fps)
        data = __import__("archfilm.schemas", fromlist=["load"]).load(
            Path(tmp) / result["manifest"]
        )
        base = "references/derived_" + uuid.uuid4().hex
        srcdir = (Path(tmp) / result["manifest"]).parent
        dst = safe(root, base)
        dst.mkdir()

        def remap(obj):
            if isinstance(obj, dict):
                return {
                    k: (base + "/" + Path(v).name if k == "path" else remap(v))
                    for k, v in obj.items()
                }
            if isinstance(obj, list):
                return [remap(x) for x in obj]
            return obj

        data = remap(data)
        for file in srcdir.iterdir():
            if file.name != "manifest.json":
                shutil.copyfile(file, dst / file.name)
        data["source_asset_id"] = asset_id
        data["source_path"] = a["path"]
        data["source_hash"] = a["sha256"]
        data["derivation"] = (
            "decoded existing footage frames; not Blender renders or generated ground truth"
        )
        atomic(dst / "manifest.json", data)
    return {
        "manifest": base + "/manifest.json",
        "source_hash": a["sha256"],
        "frame_count": len(data["frames"]),
    }
