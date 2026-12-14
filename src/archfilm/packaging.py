"""Deterministic archives generated from one canonical source tree."""

import hashlib
import json
import os
import tempfile
import re
import zipfile
from .schemas import require, safe


def validate(repo):
    m = json.loads((repo / ".claude-plugin/plugin.json").read_text())
    require(
        m["name"] == "architectural-director"
        and re.fullmatch(r"\d+\.\d+\.\d+", m["version"]),
        "invalid plugin identity/version",
    )
    require(
        set(m)
        <= {
            "name",
            "version",
            "description",
            "author",
            "license",
            "keywords",
            "skills",
        },
        "unknown manifest field",
    )
    require(m["skills"] == ["./skill/"], "canonical skill directory required")
    skills = list((repo / "skill").glob("*/SKILL.md"))
    require(len(skills) == 4, "four plugin workflow skills required")
    for p in skills:
        text = p.read_text()
        require(text.startswith("---\n"), "skill metadata missing")
        meta = text.split("---", 2)[1]
        require(
            re.search(r"^name: " + re.escape(p.parent.name) + r"$", meta, re.M)
            and re.search(r"^description: .+", meta, re.M),
            "invalid skill metadata",
        )
    agents = list((repo / "agents").glob("*.md"))
    require(len(agents) == 4, "four native agent roles required")
    for p in agents:
        text = p.read_text()
        require(
            text.startswith("---\n") and "description:" in text.split("---", 2)[1],
            "invalid agent metadata",
        )
    return {
        "manifest": "local structural validation passed; official CLI separately recorded",
        "skills": [x.parent.name for x in skills],
        "agents": [x.stem for x in agents],
    }


def archive(path, items):
    # These named archives are generated deliverables, never source/production assets.
    # Stage and verify before replacement so a failed rebuild preserves the last ZIP.
    fd, temporary = tempfile.mkstemp(prefix=".archive-", dir=path.parent)
    os.close(fd)
    try:
        with zipfile.ZipFile(temporary, "w", zipfile.ZIP_DEFLATED) as z:
            for name, data in sorted(items.items()):
                info = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o100644 << 16
                z.writestr(info, data)
        with zipfile.ZipFile(temporary) as z:
            require(z.testzip() is None, "archive integrity failure")
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    return {"path": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def package(repo, output="dist"):
    repo = repo.resolve()
    result = validate(repo)
    out = safe(repo, output)
    out.mkdir(parents=True, exist_ok=True)
    skill = {}
    base = repo / "skill/architectural-director"
    for p in base.rglob("*"):
        if p.is_file():
            skill["architectural-director/" + p.relative_to(base).as_posix()] = (
                p.read_bytes()
            )
    for p in (repo / "src/archfilm").glob("*.py"):
        skill["architectural-director/engine/archfilm/" + p.name] = p.read_bytes()
    for p in (repo / "templates").glob("*"):
        if p.is_file():
            skill["architectural-director/templates/" + p.name] = p.read_bytes()
    skill["architectural-director/scripts/archfilm.py"] = (
        repo / "scripts/skill_entry.py"
    ).read_bytes()
    skill["architectural-director/LICENSE"] = (repo / "LICENSE").read_bytes()
    result["skill"] = archive(out / "architectural-director-skill.zip", skill)
    plugin = {}
    for folder in (
        ".claude-plugin",
        "skill",
        "agents",
        "src",
        "templates",
        "docs",
        "scripts",
        "tests",
        "examples",
    ):
        for p in (repo / folder).rglob("*"):
            if (
                p.is_file()
                and "__pycache__" not in p.parts
                and p.suffix not in (".pyc",)
            ):
                require(not p.is_symlink(), "source symlink forbidden")
                plugin[p.relative_to(repo).as_posix()] = p.read_bytes()
    for f in (
        "README.md",
        "START_HERE.md",
        "COWORK.md",
        "AGENTS.md",
        "LICENSE",
        "THIRD_PARTY_NOTICES.md",
        "pyproject.toml",
        "install.ps1",
    ):
        plugin[f] = (repo / f).read_bytes()
    result["plugin"] = archive(out / "architectural-director.plugin", plugin)
    result["plugin_zip"] = archive(out / "architectural-director-plugin.zip", plugin)
    (out / "checksums.json").write_text(json.dumps(result, indent=2) + "\n")
    return result
