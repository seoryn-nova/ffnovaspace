[CmdletBinding()]
param(
    [string]$ProjectPath = 'C:\FFNOVA',
    [string]$UnityExe = 'C:\Program Files\Unity\Hub\Editor\2018.4.11f1\Editor\Unity.exe'
)

$ErrorActionPreference = 'Stop'
$ExpectedVersion = '2018.4.11f1'
$Scene = 'Assets\Scenes\Launcher.unity'
$Diagnostics = Join-Path $ProjectPath 'FFNOVA_Diagnostics'

foreach ($relative in @('Assets', 'Packages', 'ProjectSettings', $Scene, 'Assets\Editor\FFNOVAEditorLaunchSmokeTest.cs')) {
    if (-not (Test-Path -LiteralPath (Join-Path $ProjectPath $relative))) {
        throw "Required project path is missing: $relative"
    }
}
if (-not (Test-Path -LiteralPath $UnityExe -PathType Leaf)) {
    throw "Unity Editor not found: $UnityExe"
}

$versionFile = Join-Path $ProjectPath 'ProjectSettings\ProjectVersion.txt'
$versionMatch = Select-String -LiteralPath $versionFile -Pattern '^m_EditorVersion:\s*(.+)$' | Select-Object -First 1
$actualVersion = if ($versionMatch) { $versionMatch.Matches[0].Groups[1].Value.Trim() } else { '' }
if ($actualVersion -ne $ExpectedVersion) {
    throw "This test requires Unity $ExpectedVersion; project declares '$actualVersion'."
}

$normalizedProjectPath = [IO.Path]::GetFullPath($ProjectPath).TrimEnd('\')
$runningEditor = Get-CimInstance Win32_Process -Filter "Name = 'Unity.exe'" |
    Where-Object {
        $_.CommandLine -and
        $_.CommandLine.IndexOf($normalizedProjectPath, [StringComparison]::OrdinalIgnoreCase) -ge 0
    } |
    Select-Object -First 1
if ($runningEditor) {
    throw "Unity already has this project open (PID $($runningEditor.ProcessId)). Close that Editor instance before running the batch smoke test."
}

New-Item -ItemType Directory -Force -Path $Diagnostics | Out-Null
$smokeStartedAt = Get-Date
$stamp = $smokeStartedAt.ToString('yyyyMMdd_HHmmss')
$editorLog = Join-Path $Diagnostics "UNITY_LAUNCHER_SMOKE_EDITOR_$stamp.log"
$arguments = @(
    '-batchmode',
    '-nographics',
    '-quit',
    '-projectPath', ('"' + $ProjectPath + '"'),
    '-executeMethod', 'FFNOVA.EditorTests.EditorLaunchSmokeTest.Run',
    '-logFile', ('"' + $editorLog + '"')
)

Write-Host "Unity: $UnityExe"
Write-Host "Project: $ProjectPath"
Write-Host 'Running Launcher scene-open/component smoke test...'
$process = Start-Process -FilePath $UnityExe -ArgumentList ($arguments -join ' ') -Wait -PassThru

$compilerErrors = @()
if (Test-Path -LiteralPath $editorLog -PathType Leaf) {
    $compilerErrors = Select-String -LiteralPath $editorLog -Pattern 'error CS\d+|Scripts have compiler errors|Script compilation failed|executeMethod method .* not found'
}

$reports = @()
if (Test-Path -LiteralPath $Diagnostics) {
    $reports = Get-ChildItem -LiteralPath $Diagnostics -Filter 'UNITY_LAUNCHER_SMOKE_*.txt' -File |
        Where-Object { $_.LastWriteTime -ge $smokeStartedAt } |
        Sort-Object LastWriteTime -Descending
}
$smokeReport = $reports | Select-Object -First 1
Write-Host "Unity exit code: $($process.ExitCode)"
Write-Host "Editor log: $editorLog"
if ($smokeReport) { Write-Host "Smoke report: $($smokeReport.FullName)" }

if ($process.ExitCode -ne 0 -or $compilerErrors.Count -gt 0 -or -not $smokeReport) {
    Write-Host '[FAILED] Unity did not complete the Launcher smoke test.' -ForegroundColor Red
    $compilerErrors | Select-Object -First 80 | ForEach-Object { Write-Host $_.Line -ForegroundColor Red }
    exit 1
}

$reportText = Get-Content -LiteralPath $smokeReport.FullName -Raw
if ($reportText -notmatch '(?m)^RESULT: PASS\s*$') {
    Write-Host '[FAILED] Editor report did not contain RESULT: PASS.' -ForegroundColor Red
    Write-Host $reportText
    exit 1
}

Write-Host '[PASSED] Unity opened Launcher.unity and verified its required component set.' -ForegroundColor Green
Write-Host 'This does not verify Garena login or online gameplay.'
