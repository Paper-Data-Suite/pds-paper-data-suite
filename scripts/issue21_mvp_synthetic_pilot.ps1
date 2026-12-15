# Suite #21: one-command, entirely synthetic manual Attention Needed pilot.
# The existing Suite virtual environment and any real workspace stay unchanged.
param(
    [string]$Repo = "C:\Dev\Python\Paper-Data-Suite\pds-paper-data-suite",
    [string]$Wheelhouse = "$HOME\Downloads\pds-issue21-wheelhouse"
)
$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $Repo
if ((& git branch --show-current).Trim() -ne "21-integrate-scoreform-quillan-concord-attention") {
    throw "Expected Suite #21 branch."
}
if (@(& git status --porcelain).Count -ne 0) {
    throw "Suite working tree must be clean."
}
$base = Join-Path $Repo ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $base -PathType Leaf)) {
    throw "Suite Python interpreter not found."
}
$specs = @(
    @("pds_core-0.6.7-py3-none-any.whl", "f2e6cc3ce38683a9eb574782a6f61369be0f237ed4d19dd3e6a3fd55596dd0dd"),
    @("scoreform-0.13.0-py3-none-any.whl", "4a4d158fda6e899f1835f3312ca8291622e2b1c7da219b349adf5e88b9b7c9b7"),
    @("quillan-0.10.6-py3-none-any.whl", "7dbe975c969e60cfda9a8489154450f95c4dc58a8d75afcfad92e7a3c026afbb"),
    @("pds_concord-0.3.4-py3-none-any.whl", "35fbebf4338420c83047f0cb4a09d06b22bb493abf4d67e6082e59ae4fc35b23")
)
$wheelPaths = @()
foreach ($spec in $specs) {
    $path = Join-Path $Wheelhouse $spec[0]
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) {
        throw "Missing official wheel: $($spec[0])"
    }
    $actual = (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash
    if ($actual -ine $spec[1]) {
        throw "Official wheel SHA-256 mismatch: $($spec[0])"
    }
    $wheelPaths += $path
}
$scratch = Join-Path ([IO.Path]::GetTempPath()) (
    "pds21_mvp_" + [guid]::NewGuid().ToString("N")
)
$venv = Join-Path $scratch "venv"
$workspace = Join-Path $scratch "fictional_workspace"
New-Item -ItemType Directory -Path $scratch -Force | Out-Null
try {
    & $base -m venv $venv
    if ($LASTEXITCODE -ne 0) { throw "Disposable venv creation failed." }
    $python = Join-Path $venv "Scripts\python.exe"
    & $python -m pip install --isolated --no-cache-dir --only-binary=:all: @wheelPaths "packaging>=24,<27" "cryptography>=45,<47"
    if ($LASTEXITCODE -ne 0) { throw "Disposable wheel install failed." }
    & $python -m pip check
    if ($LASTEXITCODE -ne 0) { throw "Disposable dependency check failed." }

    $setup = @'
import sys
from datetime import datetime, timezone
from pathlib import Path
from pds_core.class_metadata import (
    create_class_metadata,
    write_class_metadata_for_class,
)
from pds_core.classes import ensure_class_folder
from pds_core.routes import module_work_collection_dir
from pds_core.school_years import open_school_year
from pds_core.workspace import ensure_workspace_root

root = Path(sys.argv[1])
ensure_workspace_root(root)
open_school_year(root, "2026-2027",
    opened_at=datetime(2026, 9, 8, tzinfo=timezone.utc))
ensure_class_folder(root, "demo_class")
write_class_metadata_for_class(root, create_class_metadata(
    "demo_class", "2026-2027", created_at=datetime(2026, 9, 8, tzinfo=timezone.utc),
))
for owner in ("scoreform", "quillan", "concord"):
    module_work_collection_dir(
        root, "demo_class", owner
    ).mkdir(parents=True, exist_ok=True)
(root / "SYNTHETIC_ONLY.txt").write_bytes(b"fictional student data only")
'@
    & $python -c $setup $workspace
    if ($LASTEXITCODE -ne 0) { throw "Synthetic Core setup failed." }

    $priorRoot = [Environment]::GetEnvironmentVariable("PDS_WORKSPACE_ROOT", "Process")
    $priorWheels = [Environment]::GetEnvironmentVariable("PDS_ATTENTION_WHEELHOUSE", "Process")
    $priorClear = [Environment]::GetEnvironmentVariable("PDS_TEACHER_DIRECT_CONSOLE_CLEAR", "Process")
    try {
        $env:PDS_WORKSPACE_ROOT = $workspace
        $env:PDS_ATTENTION_WHEELHOUSE = $Wheelhouse
        $env:PDS_TEACHER_DIRECT_CONSOLE_CLEAR = "1"
        Write-Host "SYNTHETIC PILOT: choose 10, class 1, module 4, then E." -ForegroundColor Cyan
        Write-Host "This contains no real teacher/student records. Q exits and cleans up."
        Write-Host "Application statuses reflect the temporary installed wheels."
        Write-Host "Other application launches remain disabled in this attention pilot."

        $app = @'
import sys
from paper_data_suite.evergreen_local_application_inventory import (
    collect_local_launch_inventory,
)
from paper_data_suite.teacher_experience_contracts import CoreTeacherContractObservation
from paper_data_suite.teacher_home import run_teacher_home

def refuse_unrelated_launch(component):
    print("Synthetic Attention pilot: other application launches are disabled.")
    return 1

raise SystemExit(run_teacher_home(
    input_stream=sys.stdin, output=sys.stdout,
    collect_inventory=collect_local_launch_inventory,
    launch=refuse_unrelated_launch, doctor=lambda: 1,
    show_help=lambda: None, recent=lambda: (),
    observe_contract=lambda: CoreTeacherContractObservation(
        False, frozenset(), False, False
    ),
))
'@
        & $python -c $app
        if ($LASTEXITCODE -ne 0) { throw "Synthetic Teacher Home pilot failed." }
    }
    finally {
        [Environment]::SetEnvironmentVariable("PDS_WORKSPACE_ROOT", $priorRoot, "Process")
        [Environment]::SetEnvironmentVariable("PDS_ATTENTION_WHEELHOUSE", $priorWheels, "Process")
        [Environment]::SetEnvironmentVariable("PDS_TEACHER_DIRECT_CONSOLE_CLEAR", $priorClear, "Process")
    }
}
finally {
    Remove-Item -LiteralPath $scratch -Recurse -Force -ErrorAction SilentlyContinue
}
