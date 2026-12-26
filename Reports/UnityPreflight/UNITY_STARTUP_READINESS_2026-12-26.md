# FFNOVA Unity Launcher Readiness — 2026-12-26

## Executive status

**Status: BLOCKED — Unity Editor compile and Launcher smoke test have not passed.**

The Launcher scene and its serialized asset references are structurally valid. The immediate blocker is the missing game source closure, not a missing scene file or a broken scene GUID.

## Verified results

### Static Launcher structure

Workflow [51980093363](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51980093363) completed successfully.

- Unity project version: 2018.4.11f1.
- C# scripts under Assets/Scripts: 133.
- Matching .cs.meta files: 133.
- Unique script GUIDs: 133.
- Launcher.unity MonoBehaviour components: 13, using 11 unique script GUIDs.
- Build Settings scenes: 2,516 enabled; all scene files exist and each GUID matches its .meta.
- Structure validator errors: 0.
- The second GameStartup component (fileID 34) is now disabled; fileID 33 remains the single enabled instance. No component/fileID was deleted.

Structure artifact: [ffnova-unity-launcher-structure.zip](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51980093363/artifacts/17924107617), artifact ID 17924107617.

### Startup source closure

Workflow [51979874985](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51979874985) completed the auditor unit tests successfully (4/4) and generated the report. The final readiness gate correctly returned BLOCKED.

- Actual C# source files under all of Assets: 134 (133 under Assets/Scripts plus the Editor smoke-test source).
- Critical source files missing from the Launcher startup path:
  - Assets/Scripts/COW/COWGameEntry.cs
  - Assets/Scripts/COW/COWGameBase.cs
  - Assets/Scripts/COW/UILauncherController.cs
  - Assets/Scripts/GCommon/UIBaseController.cs
  - Assets/Scripts/GCommon/UIBaseScene.cs
- Assembly-CSharp.csproj contains 9,049 source includes; 8,916 of those source paths do not exist in this checkout.
- Launcher scene script GUID references unresolved: 0.
- Active duplicate scripts on the Launcher GameStartup object: 0.
- Build Settings scene entries missing: 0.

Preflight artifact: [ffnova-unity-startup-preflight.zip](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51979874985/artifacts/17924940667), artifact ID 17924940667.

## Changes made

1. Disabled duplicate GameStartup component fileID 34 in Assets/Scenes/Launcher.unity while preserving its fileID and serialized record. Existing component fileID 33 remains enabled.
2. Added Tools/UnityPreflight/audit_unity_startup.py and unit tests to identify missing startup source files, invalid script references, duplicate active startup components, missing scene paths, and missing project source includes.
3. Added Tools/RecoveryAudit/validate_unity_launcher_structure.py and path-normalization tests. The structure workflow now passes with zero scene/GUID errors.
4. Added a real Unity Editor test at Assets/Editor/FFNOVAEditorLaunchSmokeTest.cs and local Windows runner FFNOVA_EDITOR_LAUNCH_SMOKE.ps1. The smoke test opens the real Launcher scene in Unity 2018.4.11f1, checks required GameObjects/components and missing MonoBehaviours, and exits non-zero on failure. It now also requires exactly one enabled GameStartup component; the PowerShell runner only accepts a report generated during the current run.
5. No empty stubs were created for missing core types. Doing that would only hide compiler errors and would not restore real game startup behavior.

## What remains before the Editor can pass

1. Recover and integrate verified implementations for the five missing startup types above, including original Unity MonoScript GUIDs and exact serialized field layouts.
2. Restore the broader missing C# closure. Do not generate thousands of empty placeholder classes. Recover the original sources or rebuild usable code from the exact Free Fire 1.62.2 metadata and native binary, then validate dependencies.
3. Run Unity 2018.4.11f1 batch import/compile on the complete local project.
4. Run the Launcher Editor smoke test.
5. Only after those pass, enter Play Mode, verify GameStartup → Launcher controller → Main/GameEntry, then test FrontEnd and Clash Squad dependencies.

## Commands for the local Windows project

From PowerShell in the repository root, after the missing source closure has been restored:

    powershell -ExecutionPolicy Bypass -File .\FFNOVA_OPEN_UNITY.ps1 -ProjectPath C:\FFNOVA -BatchCompile
    powershell -ExecutionPolicy Bypass -File .\FFNOVA_EDITOR_LAUNCH_SMOKE.ps1 -ProjectPath C:\FFNOVA

The first command performs Unity's batch import/compile and records its Editor log. Run the second only after the first passes; it opens Launcher.unity inside the actual Unity Editor process and checks required serialized components. These commands have not been run on the user's local PC in this session.

## Explicit non-claims

No successful Unity Editor compile, Launcher scene-open smoke test, Play Mode, Android APK launch, Garena authentication, backend handshake, or online Clash Squad match is claimed. The static project structure passes; game startup remains blocked by missing code.
