# Windows onboarding

Use your own eligible Claude and Higgsfield accounts. Download current Claude from
[its official site](https://claude.com/download). Python 3.11+ is available from
[python.org](https://www.python.org/downloads/windows/); FFmpeg/FFprobe are linked
from [ffmpeg.org](https://ffmpeg.org/download.html). Install those yourself and put
both executables on PATH. Restart PowerShell after PATH changes. The repository
installer checks dependencies and never installs them silently, bypasses policy,
changes security settings or requires elevation. GPU/VRAM is never assumed.

Extract the clone/ZIP in a writable folder, preferably with a short path. Unicode
and spaces are supported. If a locked output cannot be replaced, close media viewers
and rerun the command; preserve the journal. Avoid sync software during writes.

```powershell
Set-Location "C:\Films\architectural-director"
.\install.ps1
.\.venv\Scripts\archfilm.exe doctor
```

If your execution policy blocks install.ps1, do not bypass it. Run these commands
manually under your existing policy instead:

```powershell
py -3 --version
ffmpeg -version
ffprobe -version
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install "pip==25.3" "setuptools==80.9.0"
.\.venv\Scripts\python.exe -m pip install --no-build-isolation --no-deps -e .
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Installer dependency checks are read-only. The application itself uses only the
standard library. Optional OpenCV is not installed by default. FFmpeg binaries and
Python/system package licenses remain separate. To rebuild archives, run scripts/package_skill.py. The three named distribution
archives are staged, CRC-verified and atomically replaced from canonical source;
checksums are regenerated. Production assets and projects are never included.

Upload dist/architectural-director.plugin through Claude Customize → Plugins custom
upload. Use dist/architectural-director-plugin.zip if the host accepts ZIP. For the
fallback, upload dist/architectural-director-skill.zip in Customize → Skills. If
neither is available, read COWORK.md from the authorized repository. Actual upload,
agent/tool discovery and installation need verification on that Cowork version.

Connect your own Higgsfield in Claude Settings → Connectors using
[official instructions](https://higgsfield.ai/enterprise-help-center/platform/integrations).
Verify workspace, billing and actual Seedance 2.5 schema without generating. No account
sharing, API key or separate LLM API is needed. Grant only the project folder required.

Cowork/cloud paths may differ from the host. Test: operator creates a small marker
in the project, Claude reads it and writes a response, then the operator reads that
response locally. Agree the project-root mapping and relative file paths. If this
round trip or Python/FFmpeg execution is unavailable, use manual file transfer and
run each head-issued command locally; wait for JSON results. No daemon is installed.
Native concurrency is optional; same named roles can run sequentially with disclosure.

Target-host acceptance: run doctor, full tests, offline_demo, upload plugin/Skill,
check all four workflows/roles, confirm immutable scopes, read a reference image,
check read-only connector discovery, then follow the pilot checklist. Diagnostics
do not generate. A real generation needs explicit billing approval.
