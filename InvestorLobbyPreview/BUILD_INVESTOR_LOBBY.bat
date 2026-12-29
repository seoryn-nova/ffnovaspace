@echo off
setlocal
set "UNITY_EDITOR=%UNITY_EDITOR%"
if not defined UNITY_EDITOR set "UNITY_EDITOR=C:\Program Files\Unity\Hub\Editor\2018.4.11f1\Editor\Unity.exe"

if not exist "%UNITY_EDITOR%" (
  echo [ERROR] Unity 2018.4.11f1 was not found:
  echo %UNITY_EDITOR%
  echo Set UNITY_EDITOR to the full path of Unity.exe and run again.
  exit /b 2
)

if not exist "%~dp0Builds" mkdir "%~dp0Builds"
if exist "%~dp0Builds\FFNOVA-Investor-Lobby.apk" del /q "%~dp0Builds\FFNOVA-Investor-Lobby.apk"

echo.
echo FFNOVA - INVESTOR LOBBY PREVIEW
echo Unity: %UNITY_EDITOR%
echo.

for %%N in (1 2) do (
  echo [%%N/2] Preparing Android target and building the preview...
  "%UNITY_EDITOR%" -batchmode -quit -projectPath "%~dp0" -executeMethod FFNOVAInvestorLobbyBuild.BuildAndroidApk -logFile "%~dp0Builds\FFNOVA-build-%%N.log"
  if exist "%~dp0Builds\FFNOVA-Investor-Lobby.apk" goto success
)

echo.
echo [FAILED] APK was not created.
echo Check Builds\FFNOVA-build-1.log and Builds\FFNOVA-build-2.log.
echo Ensure Android Build Support, Android SDK and OpenJDK are installed for Unity 2018.4.11f1.
exit /b 1

:success
echo.
echo [SUCCESS] APK created:
echo %~dp0Builds\FFNOVA-Investor-Lobby.apk
exit /b 0
