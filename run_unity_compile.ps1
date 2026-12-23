$unityPath = "C:\Program Files\Unity\Hub\Editor\2018.4.11f1\Editor\Unity.exe"
$projectPath = "C:\FFNOVA"
$logFile = "C:\FFNOVA\unity_compile.log"

& $unityPath -batchmode -projectPath $projectPath -logFile $logFile -quit
$exitCode = $LASTEXITCODE
Write-Host "Unity exit code: $exitCode"
if ($exitCode -ne 0) {
    Write-Host "Unity compilation failed with exit code $exitCode"
}
Write-Host "Log file: $logFile"