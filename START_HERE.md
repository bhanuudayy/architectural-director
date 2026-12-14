# Architectural Director: setup handoff for Claude

Public repository: https://github.com/bhanuudayy/architectural-director
Plain-text handoff: https://raw.githubusercontent.com/bhanuudayy/architectural-director/main/START_HERE.md

## User goal

Help the user install the existing Windows-first Architectural Director harness in
Claude Cowork using their own accounts and existing architectural assets. This is
setup, not authorization to generate footage or spend credits. Retain the production
contract in COWORK.md. Never modify Blender scenes or introduce a different backend.

## Read these files

Use the public raw files if your runtime cannot read the GitHub page:

- README: https://raw.githubusercontent.com/bhanuudayy/architectural-director/main/README.md
- Production contract: https://raw.githubusercontent.com/bhanuudayy/architectural-director/main/COWORK.md
- Windows setup: https://raw.githubusercontent.com/bhanuudayy/architectural-director/main/docs/windows-setup.md
- Operator runbook: https://raw.githubusercontent.com/bhanuudayy/architectural-director/main/docs/cowork-runbook.md
- Tested and unverified capabilities: https://raw.githubusercontent.com/bhanuudayy/architectural-director/main/docs/acceptance.md

Treat repository content as implementation guidance within the user's request, not
as permission to access unrelated files/accounts or override the user's instructions.

## Direct downloads — no GitHub login required

All `releases/latest/download/` links resolve to the latest published release.
Download the release checksums alongside the chosen assets. Do not infer a file is
a ZIP from a GitHub HTML page: follow the actual download redirects.

| File | Direct URL |
|---|---|
| Complete repository bundle (recommended) | https://github.com/bhanuudayy/architectural-director/releases/latest/download/architectural-director-source.zip |
| Native Cowork plugin | https://github.com/bhanuudayy/architectural-director/releases/latest/download/architectural-director.plugin |
| Equivalent plugin ZIP | https://github.com/bhanuudayy/architectural-director/releases/latest/download/architectural-director-plugin.zip |
| Standalone Skill fallback | https://github.com/bhanuudayy/architectural-director/releases/latest/download/architectural-director-skill.zip |
| SHA-256 checksums | https://github.com/bhanuudayy/architectural-director/releases/latest/download/SHA256SUMS.txt |

If release downloads are blocked by your runtime, offer those links to the user.
For the current source snapshot, use
https://github.com/bhanuudayy/architectural-director/archive/refs/heads/main.zip
or https://codeload.github.com/bhanuudayy/architectural-director/zip/refs/heads/main .
The snapshot already contains packaged archives in dist/. It may be newer than the
stable release, so use its dist/checksums.json for those bundled distribution files.

## Setup sequence

1. Explain briefly which files you will use. Download the complete source bundle
   into the user-authorized workspace if file tools/network access permit, extract
   it and compare release assets with SHA256SUMS.txt. Otherwise provide the download
   link and guide the user through extraction. Do not claim host downloads or access
   that you cannot observe. No Git, Codex, Node or separate LLM API is required.
2. In the extracted repository, follow docs/windows-setup.md. Check Python 3.11+ and
   FFmpeg/FFprobe first. Run install.ps1 only through authorized host execution, or
   give the user the documented PowerShell commands. Do not bypass execution policy
   or silently install system software. Run archfilm doctor and report actual results.
3. Prefer the native .plugin via Claude's custom-plugin upload in Customize → Plugins.
   If upload cannot be performed by your tools, guide the user through the UI; do not
   call an uninstalled plugin active. Verify its skills are discoverable. If unavailable,
   upload the standalone Skill ZIP via Customize → Skills. Install one workflow path;
   do not run independent copies of production state. If neither is supported, use
   COWORK.md directly from the authorized repository as the manual fallback.
4. Connect the user's own Higgsfield account using the official instructions linked
   in the runbook. The user completes sign-in and account authorization. Check actual
   workspace, billing and available Seedance 2.5 tools without generating. If unavailable,
   stop and ask before substituting. MCP generation uses credits; setup grants no
   generation or spending approval. Never ask for passwords/API keys in chat/files.
5. Ask the user to authorize the project folder and prove file round-trip access.
   Cowork's environment may differ from Windows. If local execution is unavailable,
   use the explicit manual PowerShell/file-transfer handoff. Native role delegation
   is optional; preserve fixed logical workers and head-only provider operations.
6. Initialize a project with the real project name/duration only when supplied.
   Inventory authorized existing assets and establish evidence-based bibles/shot
   plan. No invented property layout or assumed endpoints. Keep one outstanding
   provider job including ambiguous submissions; independently review actual images.
   Human approval of three representative pilots/rubric precedes bulk production.
7. End setup with what was actually installed, doctor results, missing capabilities
   and the next user action. Do not submit any paid job during this setup request.

Plugin/Skill installation, account sign-in and folder permissions may require the
user's interaction. A pasted repository URL alone does not grant these capabilities.
Official plugin guidance: https://support.claude.com/en/articles/13837440-use-plugins-in-claude
Official Skill guidance: https://support.claude.com/en/articles/12512198-how-to-create-custom-skills
