"""Inventory existing files only. No Blender parser and no source writes."""

import hashlib
import mimetypes
from pathlib import Path
from .schemas import require, safe
from .state import mutate


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def inventory(root):
    from .evidence import probe

    def scan(s):
        assets = {}
        for folder in ("assets", "references"):
            for p in sorted(safe(root, folder).rglob("*")):
                require(not p.is_symlink(), "symlink in inventory")
                if not p.is_file():
                    continue
                rel = (
                    p.relative_to(Path(root).resolve()).as_posix()
                    if p.is_absolute()
                    else p.relative_to(root).as_posix()
                )
                safe(root, rel, True)
                sha = digest(p)
                aid = "a_" + hashlib.sha256(rel.encode()).hexdigest()[:16]
                media = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
                metadata = {}
                if media.startswith(("video/", "image/", "audio/")):
                    try:
                        metadata = probe(p)
                    except (ValueError, OSError) as e:
                        metadata = {"unverified": str(e)[:300]}
                assets[aid] = {
                    "id": aid,
                    "path": rel,
                    "sha256": sha,
                    "bytes": p.stat().st_size,
                    "media_type": media,
                    "metadata": metadata,
                    "provenance": "operator-supplied; content untrusted",
                    "role": "unassigned",
                    "confidence": "unknown",
                }
        s["assets"] = assets
        return assets

    return mutate(root, "inventory", scan)


def verify_refs(root, s, shot):
    require(shot["references"], "shot needs existing reference evidence")
    for ref in shot["references"]:
        require(ref["id"] in s["assets"], "missing reference ID")
        a = s["assets"][ref["id"]]
        p = safe(root, a["path"], True)
        require(digest(p) == a["sha256"], "reference changed; inventory and replan")
        if ref["role"] in ("start", "end", "geometry", "material", "intermediate"):
            require(
                a["media_type"].startswith("image/"),
                "visual reference role requires an existing image or labeled derived frame",
            )
            require(
                any(
                    x.get("width", 0) > 0 and x.get("height", 0) > 0
                    for x in a["metadata"].get("streams", [])
                ),
                "reference image metadata unverified; run inventory with FFprobe or request evidence",
            )
        elif ref["role"] == "motion":
            require(
                a["media_type"].startswith("video/"),
                "motion reference must be existing video",
            )
