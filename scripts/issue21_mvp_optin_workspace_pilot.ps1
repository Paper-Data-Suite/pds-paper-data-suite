# Suite #21 controlled, explicitly authorized pilot against an existing workspace.
# DOES NOT change active Suite .venv, launch other apps, or dispatch owner actions.
# Native published producers are intended to read, but this is NOT OS-enforced
# read-only confinement. Use only with a backup and district-approved records.
param(
    [Parameter(Mandatory = $true)]
    [string]$WorkspaceRoot,
    [string]$Repo = "C:\Dev\Python\Paper-Data-Suite\pds-paper-data-suite",
    [string]$Wheelhouse = "$HOME\Downloads\pds-issue21-wheelhouse",
    [switch]$ReuseQualifiedEnvironment
)

$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $Repo

if ((& git branch --show-current).Trim() -ne "21-integrate-scoreform-quillan-concord-attention") {
    throw "Unexpected Suite branch. Live pilot not started."
}
if (@(& git status --porcelain).Count -ne 0) {
    throw "Suite checkout must be clean. Live pilot not started."
}
$base = Join-Path $Repo ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $base -PathType Leaf)) {
    throw "Suite base Python missing. Live pilot not started."
}
# Read-Host can include accidental trailing whitespace. OneDrive cloud-sync
# directories may carry ReparsePoint without being links or junctions.
$WorkspaceRoot = $WorkspaceRoot.Trim()
if (-not [IO.Path]::IsPathRooted($WorkspaceRoot)) {
    throw "Specify an absolute existing workspace path."
}
$root = [IO.Path]::GetFullPath($WorkspaceRoot)
if (
    -not (Test-Path -LiteralPath $root -PathType Container) -or
    $root -eq [IO.Path]::GetPathRoot($root)
) {
    throw "Selected workspace missing or invalid."
}
$workspaceItem = Get-Item -LiteralPath $root -Force -ErrorAction Stop
if ($workspaceItem.LinkType -in @("SymbolicLink", "Junction", "MountPoint")) {
    throw "Selected workspace root is a link/junction. Live pilot refused."
}
# A generic ReparsePoint flag is NOT proof of a filesystem redirect. Windows
# Cloud Files / OneDrive placeholders can have that attribute with no LinkType.
# The Core B0 preflight independently validates the selected workspace/class.

Write-Host ""
Write-Host "SUITE #21 — EXPLICIT EXISTING-WORKSPACE PILOT" -ForegroundColor Yellow
Write-Host "Selected workspace: $root"
Write-Host "This is NOT a sandbox or a guarantee that dependencies cannot write."
Write-Host "Published ScoreForm, Quillan and Concord callbacks are read-only-intended."
Write-Host "Do NOT proceed without a recent independent backup and permission to"
Write-Host "inspect the selected classroom records."
Write-Host "No app launches, grading actions, publication, or automatic scanning."
Write-Host "The active Suite .venv will NOT be modified."
Write-Host ""
$ack = Read-Host "Type READ CLASSROOM RECORDS to continue (anything else cancels)"
if ($ack -cne "READ CLASSROOM RECORDS") {
    Write-Host "Cancelled. No workspace records evaluated."
    return
}

$specs = @(
    @("pds_core-0.6.7-py3-none-any.whl", "f2e6cc3ce38683a9eb574782a6f61369be0f237ed4d19dd3e6a3fd55596dd0dd"),
    @("scoreform-0.13.0-py3-none-any.whl", "4a4d158fda6e899f1835f3312ca8291622e2b1c7da219b349adf5e88b9b7c9b7"),
    @("quillan-0.10.6-py3-none-any.whl", "7dbe975c969e60cfda9a8489154450f95c4dc58a8d75afcfad92e7a3c026afbb"),
    @("pds_concord-0.3.4-py3-none-any.whl", "35fbebf4338420c83047f0cb4a09d06b22bb493abf4d67e6082e59ae4fc35b23")
)
$wheelPaths = @()
foreach ($spec in $specs) {
    $wheel = Join-Path $Wheelhouse $spec[0]
    if (-not (Test-Path -LiteralPath $wheel -PathType Leaf)) {
        throw "Missing exact official wheel: $($spec[0])"
    }
    if ((Get-FileHash -LiteralPath $wheel -Algorithm SHA256).Hash -ine $spec[1]) {
        throw "Published SHA-256 mismatch: $($spec[0])"
    }
    $wheelPaths += $wheel
}

# Reuse is opt-in, outside the district workspace and active Suite .venv.
# A damaged or stale cached environment is refused, never silently repaired.
$scratch = $null
if ($ReuseQualifiedEnvironment) {
    if ([string]::IsNullOrWhiteSpace($env:LOCALAPPDATA)) {
        throw "LOCALAPPDATA is unavailable; cannot use a separate pilot cache."
    }
    $pilotRoot = Join-Path $env:LOCALAPPDATA "PaperDataSuite\Issue21Pilot\Core067"
    if (Test-Path -LiteralPath $pilotRoot) {
        $cacheItem = Get-Item -LiteralPath $pilotRoot -Force
        if ($cacheItem.LinkType -in @("SymbolicLink", "Junction", "MountPoint")) {
            throw "Pilot cache is redirected; refusing to run."
        }
    } else {
        New-Item -ItemType Directory -Path $pilotRoot -Force | Out-Null
    }
    $venv = Join-Path $pilotRoot "venv"
} else {
    $scratch = Join-Path ([IO.Path]::GetTempPath()) (
        "pds21_real_pilot_" + [guid]::NewGuid().ToString("N")
    )
    $venv = Join-Path $scratch "venv"
    New-Item -ItemType Directory -Path $scratch -Force | Out-Null
}
$previousRoot = [Environment]::GetEnvironmentVariable("PDS_WORKSPACE_ROOT", "Process")
$previousWheelhouse = [Environment]::GetEnvironmentVariable("PDS_ATTENTION_WHEELHOUSE", "Process")
$previousBytecode = [Environment]::GetEnvironmentVariable("PYTHONDONTWRITEBYTECODE", "Process")
$previousClear = [Environment]::GetEnvironmentVariable("PDS_TEACHER_DIRECT_CONSOLE_CLEAR", "Process")
try {
    $python = Join-Path $venv "Scripts\python.exe"
    if (Test-Path -LiteralPath $venv) {
        if (-not $ReuseQualifiedEnvironment) {
            throw "Unexpected existing disposable pilot directory."
        }
        $venvItem = Get-Item -LiteralPath $venv -Force
        if ($venvItem.LinkType -in @("SymbolicLink", "Junction", "MountPoint")) {
            throw "Cached pilot environment is redirected; refusing to run."
        }
        if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
            throw "Pilot cache incomplete. Remove that cache separately before retry."
        }
        Write-Host "Reusing separate previously installed pilot environment." -ForegroundColor Cyan
    } else {
        & $base -m venv $venv
        if ($LASTEXITCODE -ne 0) { throw "Pilot environment creation failed." }
        $install = @(
            "-m", "pip", "install", "--isolated", "--no-cache-dir",
            "--only-binary=:all:"
        ) + $wheelPaths + @("packaging>=24,<27", "cryptography>=45,<47")
        & $python @install
        if ($LASTEXITCODE -ne 0) { throw "Official-publisher test installation failed." }
        if ($ReuseQualifiedEnvironment) {
            Write-Host "Created separate reusable pilot environment." -ForegroundColor Cyan
        }
    }
    & $python -m pip check
    if ($LASTEXITCODE -ne 0) { throw "Pilot dependency check failed." }

    # Every launch checks the installed Core and owner files against the four
    # official SHA-pinned wheels, not merely an old cache manifest.
    $checkInstalled = @'
import sys
from pathlib import Path
from paper_data_suite.module_attention_installed_custody import inspect_installed_owner

wheelhouse = Path(sys.argv[1])
for owner in ("scoreform", "quillan", "concord"):
    evidence = inspect_installed_owner(wheelhouse, owner)
    if not evidence.payload_matched or evidence.examined != ("core", owner):
        raise SystemExit("PDS21_PILOT installed official payload mismatch")
print("PDS21_PILOT all_official_payloads_matched")
'@
    & $python -B -c $checkInstalled $Wheelhouse
    if ($LASTEXITCODE -ne 0) {
        throw "Pilot installed package custody failed; no classroom evaluation."
    }

    $env:PDS_WORKSPACE_ROOT = $root
    $env:PDS_ATTENTION_WHEELHOUSE = $Wheelhouse
    $env:PYTHONDONTWRITEBYTECODE = "1"
    $env:PDS_TEACHER_DIRECT_CONSOLE_CLEAR = "1"

    Write-Host ""
    Write-Host "Pilot ready. Choose 10, the intended class, then one owner or All." -ForegroundColor Cyan
    Write-Host "Type E only if you want to read that selected scope."
    Write-Host "Q at Teacher Home exits. Do not share unredacted classroom logs."

    $app = @'
import sys
from paper_data_suite.evergreen_local_application_inventory import collect_local_launch_inventory
from paper_data_suite.teacher_experience_contracts import CoreTeacherContractObservation
from paper_data_suite.teacher_home import run_teacher_home

def refuse_other_apps(_):
    print("Classroom attention pilot: application launching disabled.")
    return 1

raise SystemExit(run_teacher_home(
    input_stream=sys.stdin,
    output=sys.stdout,
    collect_inventory=collect_local_launch_inventory,
    launch=refuse_other_apps,
    doctor=lambda: 1,
    show_help=lambda: None,
    recent=lambda: (),
    observe_contract=lambda: CoreTeacherContractObservation(
        False, frozenset(), False, False
    ),
))
'@
    & $python -c $app
    if ($LASTEXITCODE -ne 0) {
        throw "Real-workspace pilot did not exit successfully."
    }
}
finally {
    [Environment]::SetEnvironmentVariable(
        "PDS_WORKSPACE_ROOT", $previousRoot, "Process"
    )
    [Environment]::SetEnvironmentVariable(
        "PDS_ATTENTION_WHEELHOUSE", $previousWheelhouse, "Process"
    )
    [Environment]::SetEnvironmentVariable(
        "PYTHONDONTWRITEBYTECODE", $previousBytecode, "Process"
    )
    [Environment]::SetEnvironmentVariable(
        "PDS_TEACHER_DIRECT_CONSOLE_CLEAR", $previousClear, "Process"
    )
    if ($null -ne $scratch) {
        Remove-Item -LiteralPath $scratch -Recurse -Force -ErrorAction SilentlyContinue
        Write-Host "Separate disposable environment cleaned; active Suite .venv unchanged."
    } else {
        Write-Host "Reusable pilot package environment retained outside workspace."
        Write-Host "Active Suite .venv unchanged; the launcher stores no classroom data."
    }
}
