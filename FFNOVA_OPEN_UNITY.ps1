[CmdletBinding()]
param(
    [string]$ProjectPath = 'C:\FFNOVA',
    [string]$UnityExe = 'C:\Program Files\Unity\Hub\Editor\2018.4.11f1\Editor\Unity.exe',
    [switch]$BatchCompile
)

$ErrorActionPreference = 'Stop'
$ExpectedVersion = '2018.4.11f1'
$RequiredPaths = @(
    'Assets',
    'ProjectSettings',
    'Packages',
    'ProjectSettings\ProjectVersion.txt',
    'ProjectSettings\EditorBuildSettings.asset',
    'Packages\manifest.json',
    'Assets\Scenes\Launcher.unity',
    'Assets\Scenes\Game\Loading.unity',
    'Assets\Scenes\Game\FrontEnd.unity',
    'Assets\Scenes\Game\PVP_Paradise_Mode_CS.unity'
)

Write-Host '============================================================' -ForegroundColor Cyan
Write-Host ' FFNOVA | UNITY OPEN + PREFLIGHT' -ForegroundColor Cyan
Write-Host '============================================================' -ForegroundColor Cyan
Write-Host "Project: $ProjectPath"
Write-Host "Expected Unity: $ExpectedVersion"

if (-not (Test-Path -LiteralPath $ProjectPath -PathType Container)) {
    throw "Project folder not found: $ProjectPath`nSet -ProjectPath to the folder that directly contains Assets, Packages, and ProjectSettings."
}

$missing = @()
foreach ($relative in $RequiredPaths) {
    $full = Join-Path $ProjectPath $relative
    if (Test-Path -LiteralPath $full) {
        Write-Host "[OK]      $relative" -ForegroundColor Green
    } else {
        Write-Host "[MISSING] $relative" -ForegroundColor Red
        $missing += $relative
    }
}

$versionFile = Join-Path $ProjectPath 'ProjectSettings\ProjectVersion.txt'
$actualVersion = ''
if (Test-Path -LiteralPath $versionFile) {
    $versionMatch = Select-String -LiteralPath $versionFile -Pattern '^m_EditorVersion:\s*(.+)$' | Select-Object -First 1
    if ($versionMatch) { $actualVersion = $versionMatch.Matches[0].Groups[1].Value.Trim() }
}
if ($actualVersion) {
    if ($actualVersion -eq $ExpectedVersion) {
        Write-Host "[OK]      Project version matches $ExpectedVersion" -ForegroundColor Green
    } else {
        Write-Warning "Project declares Unity $actualVersion, not $ExpectedVersion. Use the declared version unless the project owner approves migration."
    }
}

$manifestPath = Join-Path $ProjectPath 'Packages\manifest.json'
if (Test-Path -LiteralPath $manifestPath) {
    try {
        $null = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
        Write-Host '[OK]      Packages/manifest.json is valid JSON' -ForegroundColor Green
    } catch {
        Write-Host '[ERROR]   Packages/manifest.json is invalid JSON' -ForegroundColor Red
        $missing += 'Packages/manifest.json (invalid JSON)'
    }
}

$buildSettings = Join-Path $ProjectPath 'ProjectSettings\EditorBuildSettings.asset'
$scenePaths = @()
if (Test-Path -LiteralPath $buildSettings) {
    $rawSettings = Get-Content -LiteralPath $buildSettings -Raw
    $scenePaths = [regex]::Matches($rawSettings, '(?m)^\s*path:\s*(Assets/[^\r\n]+)') | ForEach-Object {
        $_.Groups[1].Value.Trim() -replace '/', '\'
    } | Select-Object -Unique
}
$missingBuildScenes = @()
foreach ($scene in $scenePaths) {
    if (-not (Test-Path -LiteralPath (Join-Path $ProjectPath $scene))) {
        $missingBuildScenes += $scene
    }
}
Write-Host "Build-settings scene paths found: $($scenePaths.Count)"
if ($missingBuildScenes.Count -eq 0) {
    Write-Host '[OK]      Every non-empty scene path in EditorBuildSettings exists' -ForegroundColor Green
} else {
    Write-Host "[WARN]    Missing build-settings scenes: $($missingBuildScenes.Count)" -ForegroundColor Yellow
    $missingBuildScenes | Select-Object -First 30 | ForEach-Object { Write-Host "          $_" -ForegroundColor Yellow }
}

if (-not (Test-Path -LiteralPath $UnityExe -PathType Leaf)) {
    $candidate = 'C:\Program Files\Unity\Hub\Editor\2018.4.11f1\Editor\Unity.exe'
    if (Test-Path -LiteralPath $candidate -PathType Leaf) { $UnityExe = $candidate }
    else { throw "Unity Editor not found: $UnityExe`nInstall/open Unity $ExpectedVersion or pass -UnityExe with the correct Unity.exe path." }
}

$logsDir = Join-Path $ProjectPath 'FFNOVA_Diagnostics'
New-Item -ItemType Directory -Force -Path $logsDir | Out-Null
$stamp = Get-Date -Format 'yyyyMMdd_HHmmss'
$reportPath = Join-Path $logsDir "UNITY_PREFLIGHT_$stamp.txt"
$editorLog = Join-Path $logsDir "UNITY_EDITOR_$stamp.log"

$report = @(
    'FFNOVA UNITY PREFLIGHT',
    "Timestamp: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss K')",
    "Computer: $env:COMPUTERNAME",
    "ProjectPath: $ProjectPath",
    "UnityExe: $UnityExe",
    "ExpectedUnity: $ExpectedVersion",
    "ProjectVersion: $actualVersion",
    "RequiredPathFailures: $($missing.Count)",
    ($missing -join "`r`n"),
    "BuildSettingsScenePaths: $($scenePaths.Count)",
    "MissingBuildScenes: $($missingBuildScenes.Count)",
    ($missingBuildScenes -join "`r`n"),
    "EditorLog: $editorLog"
) -join "`r`n"
Set-Content -LiteralPath $reportPath -Value $report -Encoding UTF8
Write-Host "Preflight report: $reportPath" -ForegroundColor Cyan

if ($missing.Count -gt 0) {
    Write-Warning 'Some required project files are missing or invalid. Unity will still be launched so the Editor log can reveal the next blocker.'
}

if ($BatchCompile) {
    $normalizedProjectPath = [IO.Path]::GetFullPath($ProjectPath).TrimEnd('\')
    $runningEditor = Get-CimInstance Win32_Process -Filter "Name = 'Unity.exe'" |
        Where-Object {
            $_.CommandLine -and
            $_.CommandLine.IndexOf($normalizedProjectPath, [StringComparison]::OrdinalIgnoreCase) -ge 0
        } |
        Select-Object -First 1

    if ($runningEditor) {
        throw "Unity already has this project open (PID $($runningEditor.ProcessId)). Close that Editor instance before using -BatchCompile."
    }

    $batchArguments = "-batchmode -nographics -quit -projectPath `"$ProjectPath`" -logFile `"$editorLog`""
    Write-Host 'Running Unity batch import and script compilation...' -ForegroundColor Cyan
    $batchProcess = Start-Process -FilePath $UnityExe -ArgumentList $batchArguments -Wait -PassThru

    $compileErrors = @()
    if (Test-Path -LiteralPath $editorLog -PathType Leaf) {
        $compileErrors = Select-String -LiteralPath $editorLog -Pattern 'error CS\d+|error BC\d+|Scripts have compiler errors|Script compilation failed'
    }

    $batchResult = @(
        "BatchCompile: True",
        "UnityExitCode: $($batchProcess.ExitCode)",
        "CSharpCompilerErrorMatches: $($compileErrors.Count)",
        "EditorLog: $editorLog"
    ) -join "`r`n"
    Add-Content -LiteralPath $reportPath -Value ("`r`n" + $batchResult) -Encoding UTF8

    if ($batchProcess.ExitCode -ne 0 -or $compileErrors.Count -gt 0) {
        Write-Host "[FAILED] Unity batch compile did not pass." -ForegroundColor Red
        $compileErrors | Select-Object -First 80 | ForEach-Object { Write-Host $_.Line -ForegroundColor Red }
        Write-Host "Full Editor log: $editorLog" -ForegroundColor Yellow
        exit 1
    }

    Write-Host '[PASSED] Unity batch import completed with no C# compiler errors detected.' -ForegroundColor Green
    Write-Host "Editor log: $editorLog" -ForegroundColor Cyan
    Write-Host "Preflight report: $reportPath" -ForegroundColor Cyan
    exit 0
}

$arguments = "-projectPath `"$ProjectPath`" -logFile `"$editorLog`""
Write-Host "Launching Unity Editor..." -ForegroundColor Cyan
$process = Start-Process -FilePath $UnityExe -ArgumentList $arguments -PassThru
Write-Host "[LAUNCHED] Unity process ID: $($process.Id)" -ForegroundColor Green
Write-Host "Editor log: $editorLog" -ForegroundColor Cyan
Write-Host ''
Write-Host 'NEXT IN UNITY:' -ForegroundColor Yellow
Write-Host '1. In the Project window open Assets > Scenes.'
Write-Host '2. Double-click Launcher.unity.'
Write-Host '3. Wait for import/compilation to finish, then press Play once.'
Write-Host '4. If the Editor fails or shows errors, send UNITY_EDITOR_*.log and UNITY_PREFLIGHT_*.txt from FFNOVA_Diagnostics.'
Write-Host ''
Write-Host 'This script only preflights and launches the Editor; it does not claim that gameplay has passed.' -ForegroundColor Yellow
