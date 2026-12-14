[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if (-not (Get-Command py -ErrorAction SilentlyContinue)) {
    throw 'Install Python 3.11+ from https://www.python.org/downloads/windows/ (include launcher).'
}
& py -3 -c "import sys; assert sys.version_info >= (3,11), 'Python 3.11+ required'"
if ($LASTEXITCODE -ne 0) { throw 'Python 3.11+ is required.' }
foreach ($program in @('ffmpeg','ffprobe')) {
    if (-not (Get-Command $program -ErrorAction SilentlyContinue)) {
        throw "$program missing. Install using https://ffmpeg.org/download.html and add to PATH. No software was installed."
    }
}
Get-CimInstance Win32_ComputerSystem | Select-Object Manufacturer, Model, TotalPhysicalMemory
Get-CimInstance Win32_Processor | Select-Object Name, NumberOfCores
if (-not (Test-Path '.venv')) {
    & py -3 -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'venv creation failed' }
}
$filmPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
& $filmPython -m pip install 'pip==25.3' 'setuptools==80.9.0'
if ($LASTEXITCODE -ne 0) { throw 'Pinned build-tool installation failed' }
& $filmPython -m pip install --no-build-isolation --no-deps -e .
if ($LASTEXITCODE -ne 0) { throw 'Harness install failed' }
& $filmPython -m archfilm.cli doctor
if ($LASTEXITCODE -ne 0) { throw 'Diagnostics failed' }
& $filmPython -m unittest discover -s tests -p test_smoke.py -v
if ($LASTEXITCODE -ne 0) { throw 'Smoke tests failed' }
Write-Host 'Ready. See README.md for plugin/Skill upload and authorized shared-folder setup.'
