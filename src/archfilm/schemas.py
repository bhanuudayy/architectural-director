"""Strict boundary checks for portable JSON contracts; unknown critical values fail closed."""

import json
import math
import re
from pathlib import Path, PureWindowsPath


class Invalid(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise Invalid(message)


def load(path):
    p = Path(path)
    require(p.stat().st_size <= 10_000_000, "JSON exceeds 10 MB")

    def pairs(items):
        d = {}
        for k, v in items:
            require(k not in d, f"duplicate JSON key: {k}")
            d[k] = v
        return d

    return json.loads(
        p.read_text(encoding="utf-8-sig"),
        object_pairs_hook=pairs,
        parse_constant=lambda s: (_ for _ in ()).throw(Invalid(f"nonfinite {s}")),
    )


def number(x, low=0, high=86400):
    return type(x) in (int, float) and math.isfinite(x) and low <= x <= high


def ident(x):
    require(
        isinstance(x, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", x),
        "invalid ID",
    )
    require(
        x.upper()
        not in {
            "CON",
            "PRN",
            "AUX",
            "NUL",
            *(f"COM{i}" for i in range(10)),
            *(f"LPT{i}" for i in range(10)),
        },
        "Windows reserved ID",
    )
    return x


def safe(root, rel, exists=False):
    require(isinstance(rel, str) and rel and len(rel) <= 2048, "invalid relative path")
    win = PureWindowsPath(rel)
    require(
        not win.drive and not win.root and not Path(rel).is_absolute(),
        "absolute path forbidden",
    )
    parts = rel.replace("\\", "/").split("/")
    require(
        all(
            x not in ("", ".", "..")
            and not re.search(r'[<>:"|?*\x00-\x1f]', x)
            and not x.endswith((" ", "."))
            and x.split(".")[0].upper()
            not in {
                "CON",
                "PRN",
                "AUX",
                "NUL",
                *(f"COM{i}" for i in range(10)),
                *(f"LPT{i}" for i in range(10)),
            }
            for x in parts
        ),
        "unsafe path component",
    )
    root = Path(root).resolve()
    p = root
    for part in parts:
        p = p / part
        require(not p.is_symlink(), "symlinks forbidden")
    require(p.resolve().is_relative_to(root), "path escapes project")
    if exists:
        require(p.is_file(), f"missing file: {rel}")
    return p


def no_secrets(value):
    text = json.dumps(value, ensure_ascii=False)
    require(
        not re.search(r"https?://|Bearer\s|gh[pousr]_|sk-[A-Za-z0-9]", text, re.I),
        "URLs/credentials forbidden in portable records; use local paths and redacted messages",
    )


def shot(s):
    require(isinstance(s, dict), "shot must be object")
    for k in (
        "id",
        "position",
        "room",
        "purpose",
        "duration",
        "transition",
        "movement",
        "composition",
        "lens",
        "invariants",
        "references",
        "confidence",
        "lighting",
        "materials",
        "dependencies",
        "acceptance",
        "history",
        "pilot",
    ):
        require(k in s, f"shot missing {k}")
    ident(s["id"])
    require(type(s["position"]) is int and s["position"] >= 0, "invalid position")
    require(number(s["duration"], 0.1, 600), "invalid shot duration")
    for k in (
        "room",
        "purpose",
        "movement",
        "composition",
        "lens",
        "lighting",
        "materials",
    ):
        require(isinstance(s[k], str) and s[k].strip(), f"missing {k}")
    require(s["transition"] in ("hard_cut", "seamless"), "unsupported transition")
    require(
        s["confidence"] in ("high", "medium", "low", "unknown"), "invalid confidence"
    )
    for k in ("invariants", "references", "dependencies", "acceptance", "history"):
        require(isinstance(s[k], list), f"{k} must be array")
    require(s["invariants"] and s["acceptance"], "constraints required")
    for r in s["references"]:
        require(
            isinstance(r, dict) and set(r) == {"id", "role"},
            "reference requires id and role",
        )
        ident(r["id"])
        require(
            r["role"]
            in ("start", "end", "geometry", "material", "motion", "intermediate"),
            "invalid reference role",
        )
    require(
        len({r["id"] for r in s["references"]}) == len(s["references"]),
        "unique reference IDs required; copy an existing still under a distinct provenance path for multiple roles",
    )
    require(
        s["pilot"] in (None, "simple", "complex", "movement"), "invalid pilot category"
    )
    no_secrets(s)
    return s


DIMENSIONS = {
    "geometry": 0.30,
    "start": 0.10,
    "end": 0.10,
    "temporal": 0.15,
    "camera": 0.15,
    "material_lighting": 0.10,
    "cinematic": 0.10,
}
GATES = {
    "openings",
    "structure",
    "layout",
    "morphing",
    "endpoints",
    "camera",
    "flicker",
    "integrity",
}
