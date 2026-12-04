param(
    [Parameter(Mandatory)] [string]$SuiteWheel,
    [Parameter(Mandatory)] [string]$SuiteWheelSha256,
    [Parameter(Mandatory)] [string]$PythonExe,
    [Parameter(Mandatory)] [string]$EnvironmentPath,
    [Parameter(Mandatory)] [string]$ArtifactDirectory
)
$ErrorActionPreference = "Stop"
# Bootstrap only the exact managed base; local extension wheels are separate.
& (Join-Path $PSScriptRoot "bootstrap_windows.ps1") `
    -SuiteWheel $SuiteWheel -SuiteWheelSha256 $SuiteWheelSha256 `
    -PythonExe $PythonExe -EnvironmentPath $EnvironmentPath `
    -ArtifactDirectory $ArtifactDirectory `
    -Components @("concord", "quillan", "scoreform") -Apply -Yes
exit $LASTEXITCODE
