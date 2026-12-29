# FFNOVA Investor Lobby Preview

An isolated, minimal Unity 2018.4.11f1 project for a first investor-facing boot demonstration.

## What it does

- Opens directly into a landscape 3D lobby shell.
- Shows a rotatable character stand-in, staging platform, profile/status cards, navigation tabs and mode selection.
- Includes a visible build and scope disclosure in the running app.
- Provides Unity menu commands to prepare the scene and build an Android ARMv7 APK with the Mono backend.

## Important scope disclosure

This is an investor lobby-shell preview, not the restored original Free Fire 1.62.2 runtime. It does not implement Garena login, the original Free Fire network protocol, matchmaking, live player data, or entering a real match. Interactive mode buttons explicitly report that matchmaking is not connected. The original Assets/Scenes/Game/FrontEnd.unity scene and its UMA/controller startup dependencies remain separate integration work.

## Build an APK

1. Open this InvestorLobbyPreview folder as a project in Unity 2018.4.11f1 with Android Build Support installed.
2. Allow Unity to import this small project.
3. Double-click BUILD_INVESTOR_LOBBY.bat. It uses the saved Unity 2018.4.11f1 path by default; set UNITY_EDITOR if Unity is installed elsewhere.
4. The script runs Unity twice when necessary: once to switch to Android, then again to build the APK.
5. The output is Builds/FFNOVA-Investor-Lobby.apk (ARMv7, landscape). You can also use the FFNOVA > Investor Preview menu from inside Unity.

To preview inside the Editor, select FFNOVA > Investor Preview > Prepare Preview Scene, then press Play.

The build utility uses a one-scene build and restores the prior PlayerSettings and EditorBuildSettings after the build attempt.
