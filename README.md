# Architectural Director

A Windows-first, local-file production harness for an architectural film directed
in Claude Cowork through the operator's own Higgsfield MCP connection. Python owns
state, evidence and deterministic gates; Claude supplies planning and actual visual
review. No separate LLM API, hosted backend, Codex runtime or GPU is required.

**No generation happens in this repository.** The head performs the authorized MCP
handoff in Cowork. Every intent consumes the single slot until reconciled. Current
Higgsfield documentation describes MCP as credit-billed, including unlimited web
accounts: explicit per-attempt billing approval is required. See [research](docs/research.md).
Seedance 2.5 must be exposed by the actual connector; no silent model substitution.

## Share this link with Claude

Paste this into Claude Cowork:

> Help me set up Architectural Director from https://github.com/bhanuudayy/architectural-director. Read START_HERE.md first, download the required release files, and guide me through Windows setup, plugin installation and connecting my own Higgsfield account. Run diagnostics before production. Do not generate footage or spend credits during setup.

Claude can read the [plain-text setup handoff](https://raw.githubusercontent.com/bhanuudayy/architectural-director/main/START_HERE.md)
without GitHub authentication. [START_HERE.md](START_HERE.md) lists all direct downloads.

| Download | Use |
|---|---|
| [Complete source ZIP](https://github.com/bhanuudayy/architectural-director/releases/latest/download/architectural-director-source.zip) | Windows installer, engine, templates, docs and packaged plugin/Skill; recommended starting bundle |
| [Cowork plugin](https://github.com/bhanuudayy/architectural-director/releases/latest/download/architectural-director.plugin) | Upload using Claude's custom-plugin installation UI |
| [Standalone Skill ZIP](https://github.com/bhanuudayy/architectural-director/releases/latest/download/architectural-director-skill.zip) | Fallback if plugin installation is unavailable |
| [Release checksums](https://github.com/bhanuudayy/architectural-director/releases/latest/download/SHA256SUMS.txt) | SHA-256 for the release files |

No GitHub account is required to read or download. A repository link lets Claude
retrieve instructions/files where web access is available; it does not automatically
install a plugin, grant laptop folder access, or authorize an account. Claude will
identify any steps you need to complete in its UI. The user supplies their own
eligible Claude/Higgsfield accounts and project evidence.

## Windows quick start

Download the complete source ZIP above and extract it, or fork/clone this public
repository. A live source snapshot is also available from Code → Download ZIP. Open PowerShell in the extracted root:

```powershell
.\install.ps1
.\.venv\Scripts\archfilm.exe doctor
.\.venv\Scripts\archfilm.exe init "projects\My Film" --name "My Film"
.\.venv\Scripts\archfilm.exe --project "projects\My Film" inventory
```

The installer checks Python 3.11+, FFmpeg and FFprobe, creates a local venv, installs
pinned build tooling and this dependency-free package, and runs smoke tests. It
never installs system software or changes PowerShell policy. If execution policy
blocks scripts, use the equivalent commands in [Windows setup](docs/windows-setup.md).
Project identity and target duration are configurable (`--target 270` only when
confirmed by the real brief). Real property geometry and shots must come from assets.
Copy authorized existing assets into the project's assets/ or references/ folders;
retain your originals. Project contents are gitignored. Do not push private footage.

## Choose one Cowork installation

**Native plugin:** upload `dist/architectural-director.plugin` through Claude's
Customize → Plugins custom-plugin upload. A ZIP equivalent is included. It has four
workflow skills and four agent roles and reuses the same Python engine. Enable it,
then check discovery using `/` in Cowork. [Official plugin help](https://support.claude.com/en/articles/13837440-use-plugins-in-claude).
Host installation and connector access still need the operator acceptance below.

**Standalone Skill:** upload `dist/architectural-director-skill.zip` in Customize →
Skills. The ZIP contains a single architectural-director folder, relative references,
templates and an engine generated from src/archfilm. Its dependency-free entrypoint
is `python scripts/archfilm.py` from the extracted Skill folder. [Official Skill help](https://support.claude.com/en/articles/12512198-how-to-create-custom-skills).
Keep the cloned repository/shared project accessible for the full COWORK.md fallback.
If either upload is unavailable, authorize the project folder and explicitly ask
Claude to read COWORK.md from the repository instead. No compatibility is assumed.

Use your own eligible Claude and Higgsfield accounts. Connect Higgsfield in Claude's
connector settings using the official instructions linked in the runbook. Never
share accounts or put credentials into a project. Authorize the shared project
folder; prove file round-trip access before production. Cowork may use a cloud or
sandbox filesystem. If it cannot run host Python/FFmpeg, it emits relative JSON
requests and the operator runs the displayed PowerShell commands against the host
project. There is no background host worker.

## Operator sequence

Follow [the runbook](docs/cowork-runbook.md) for capability discovery, bibles, shot
plan, three human-approved pilots and rubric lock, bulk production, review, retakes,
continuity and assembly. [CLI contracts](docs/cli.md) documents every command. The
[quality rubric](docs/quality-rubric.md) defines the deterministic approval policy.
Blender is read-only: use existing images/footage or an already authorized capability
that guarantees observational queries. Never execute arbitrary Blender code, change
a view/camera/scene or render a new view. Screenshots do not establish coordinates.

Resume a saved project in PowerShell, then have the head reconcile the existing job:

```powershell
.\.venv\Scripts\archfilm.exe --project "projects\My Film" resume
.\.venv\Scripts\archfilm.exe --project "projects\My Film" reconcile
```

## Offline verification

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe scripts/offline_demo.py --project "work\Synthetic Demo"
.\.venv\Scripts\python.exe scripts/package_skill.py
```

The demo uses clearly synthetic test patterns, mock connector records and simulated
human attestations; it makes no network calls and proves no real footage quality.
See [acceptance record](docs/acceptance.md) for performed, mocked and unverified checks.
Windows CI installation passed. Setup on the target laptop, Cowork upload/discovery
and a real authenticated pilot remain operator-run acceptance stages. No paid job is started by diagnostics.

## Copyable Cowork launch

> Use the Architectural Director skill in this authorized project folder. Read COWORK.md and run diagnostics. Inspect existing assets and the open Blender scene only through read-only authorized capabilities. Establish architectural and visual bibles, prepare a supported shot plan, and select three representative pilot shots. You are the head director and the only agent allowed to operate Higgsfield. Use three scene workers if delegation is available, otherwise execute the same roles sequentially. Maintain at most one outstanding provider job. Never use paid credits without explicit approval. Independently evaluate every candidate against actual reference evidence, diagnose failures, and persist all state. Stop for my pilot approval before bulk production. If a job is stuck, reconcile it rather than resubmitting. Resume from persisted state when interrupted. Assemble only approved footage and report all unresolved issues.

## Design and licensing

All code and workflow text is original MIT work. This permits a friend to fork and
adapt a small inspectable harness without importing incompatible upstream code or
relicensing it. [Notices](THIRD_PARTY_NOTICES.md) and [research](docs/research.md)
record upstream interfaces, source hashes, licenses, limitations and reuse decisions.
The fixed worker pool is 3–5 (default 3); native concurrency is optional. Only the head
writes canonical production state. This is a workflow boundary, not a security sandbox
against an operator with direct filesystem access. Do not grant workers host execution
or provider tools. Where tool restrictions cannot be enforced, use sequential roles.
