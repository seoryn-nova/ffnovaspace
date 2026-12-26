# FFNOVA | Free Fire Nova Space

## Project baseline

- Game reference: Free Fire **1.62.2**.
- Unity editor version: **2018.4.11f1**.
- Target native architecture: Android ARMv7 / IL2CPP.
- Detected IL2CPP metadata version: **24.1**.

This repository contains the Unity project structure, the complete recovered/exported `Assets` tree, project settings and package manifest, selected original game-analysis inputs, backend/protocol source, analysis scripts, and reports.

## Uploaded source inventory

- Unity `Assets`: **85,812 files**, approximately **4.74 GB**.
- Extracted Free Fire package tree: **767 files**, approximately **189.5 MB**.
- APK: `free-fire-battlegrounds-1-62-2/com.dts.freefireth.apk`.
- ARMv7 native IL2CPP binary and metadata are included among the selected analysis inputs.

The Unity `Library` folder is a regenerable editor cache and is intentionally excluded. The local Ghidra installation is also excluded; it is not required to read the committed source tree.

## Important source boundary

No separate standalone OBB archive or complete OBB payload is present in this repository snapshot. The extracted APK tree is present, but it should not be treated as proof that every external game-data expansion file was uploaded. Add the exact 1.62.2 OBB input before relying on any analysis that requires it.

## Validation status

GitHub Actions currently provides repository-structure validation, config-archive inspection, and IL2CPP registration diagnostics. These checks do **not** establish that Unity has compiled the full project, that every recovered script is correctly bound to scenes/prefabs, or that online Clash Squad is playable.

The release-critical implementation target remains a working online Clash Squad client/server path. Backend presence and protocol definitions are groundwork, not proof of live server compatibility.

## Current source-recovery status (verified 2026-12-26)

A partial, version-aligned C# source closure is now tracked under `Assets/Scripts/`:
- **130 C# source files** and **130 matching .meta files** are currently tracked.
- The restored subset includes Unity-2018-compatible NGUI sources, Launcher SDK / startup components, localization sources, and the custom FFNOVA network initializer.
- This remains a dependency subset, not the complete original Unity source tree.
- `Assembly-CSharp.csproj` contains **9,049 unique Compile Include paths** under `Assets/Scripts`; exact path comparison shows **8,919 referenced source paths are still absent** from the current tracked source set. The project file must not be treated as proof of source completeness.
- The Launcher scene currently has 11 non-empty `m_Script` GUID references. **All 11 now map to exactly one tracked C# source and `.meta` file**, including `COW.FrontEndClickEffect` with its original GUID `f769e1854050a0e418cf1e783fc7147c`. The Repository Integrity workflow now checks this complete mapping and rejects null script references or duplicate/missing GUID metadata.
- A focused CI harness compiled 17 Launcher-core / FFNOVA transport source files (including managed MonoSingleton<T>, FrontEndClickEffect and TsiU.TSingleton<T> reconstructions) against 31 recovered 1.62.2 reference assemblies using C# 7.3: **0 compiler errors, 2 warnings**. One warning is in a test-only access stub; the other is the unassigned Animator field in the Launcher scene. This is not a Unity Editor compile.
- Repository structure validation passed for the source-closure update.
- The full project has not yet been compiled by Unity 2018.4.11f1, and Launcher Play Mode, APK startup, and two-client online Clash Squad have not been verified.


The MonoSingleton<T> and COW.FrontEndClickEffect sources are managed reconstructions rather than copied ILSpy output: the native singleton CIL had no blocked methods but the generated C# failed static review due pointer reads and stack mismatches; the click handler's touch-position and screen-projection operands were not fully recovered. The implementation uses the recovered control flow, typed delegate add/remove, TouchPhase.Began, and the current Animator depth for projection. Runtime behavior still needs Unity Play Mode verification.

The earlier `Reports/FFNOVA/Phase2A/SCRIPT_GUID_REFERENCE_AUDIT.csv` remains unsuitable as a repair input: its header has 9 columns but its rows contain 8 fields, and the referenced-script column contains the literal `UNKNOWN_GUID`. Future repairs must parse Unity YAML `m_Script` GUIDs and match them to actual tracked `.cs.meta` files.

The current source-recovery pipeline targets confirmed Free Fire 1.62.2 types and methods. Recovered C# is not considered complete until its CIL audit is clear, its generated source passes static review, it is added under `Assets/Scripts` with the original Unity GUID, and the Launcher dependency closure compiles in the Unity Editor.

## Launcher gateway configuration note (verified 2026-12-26)

The Launcher scene contains a gateway endpoint of `10.21.248.113:39001`. The backend executable defaults to `127.0.0.1:7777`, so deployment must explicitly bind the backend to a reachable address and port matching the client configuration. The backend security check also requires TLS for any non-loopback listener. The Launcher scene's `NetworkInitializer` is therefore configured to use TLS; its blank TLS server name falls back to the configured IP, so the server certificate must include that IP as a SAN or the scene must be configured with the certificate's DNS name. Do not disable certificate validation to work around a mismatch.

Backend CI run [51877814243](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51877814243) also passed the raw TCP ClientHello / ServerHello / Heartbeat / HeartbeatAck round-trip integration test, server race tests, vet and build. This verifies only the custom FFNOVA backend session protocol, not native Garena login or live match replication.

The custom FFNOVA TCP handshake is an FFNOVA guest-session protocol, not Garena's original Free Fire 1.62.2 wire protocol. It does not establish native in-match movement, combat, or state replication.



## Latest whole-type recovery audit (verified 2026-12-26)

- Repository Integrity run [51879435462](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51879435462) passed. It validates the Launcher scene's 13 script component references / 11 unique non-null GUIDs against unique tracked source and metadata files.
- Whole-type recovery run 51879026148: AppsFlyerObject passed its 10-method CIL and generated-C# checks. SDKManager (24 methods) and MonoSingleton<T> (8 methods) had clear CIL audits but generated C# was rejected by static checks for unresolved stack categories / unsafe native reads. FrontEndClickEffect (9 methods) retains one blocked CIL method due to unrecovered input/projection operands.
- The managed MonoSingleton<T> reconstruction was corrected in commit 022cee26a2ef168d1aeceb790251d1cad1ccda7f: OnApplicationQuit now clears the static singleton reference unconditionally, matching the recovered method's control flow. A fresh 17-source compile after this correction is still pending.
- SingletonModule<T>, ISingletonModule and SingletonModuleAppContext artifacts were still queued at the last check. No lifecycle implementation is claimed.
- None of these checks is a Unity Editor compile or Play Mode test. Unity 2018.4.11f1 compilation, Launcher runtime, APK startup, native Garena login and online Clash Squad remain unverified.

## Local Unity Editor compile check

After closing any Unity Editor instance that has the project open, run this on
the Windows project machine:

```powershell
powershell -ExecutionPolicy Bypass -File C:\FFNOVA\FFNOVA_OPEN_UNITY.ps1 -BatchCompile
```

The batch mode runs Unity 2018.4.11f1 with batch import / script compilation,
writes a fresh Editor log and preflight report under C:\FFNOVA\FFNOVA_Diagnostics,
and returns a failing exit code if Unity exits unsuccessfully or C# compiler
errors are detected. This is a prepared local test path; it has not been run
on the user's Windows machine from this session. Review the generated log
before treating the project as compiled.

## Post-fix Launcher core compile (verified 2026-12-26)

The focused CI harness was rerun after the latest MonoSingleton.cs correction: [workflow run 51878927672](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51878927672), rerun job **160398278023** — **SUCCESS**. It explicitly checked out current `main` and compiled 17 C# files against 31 recovered Free Fire 1.62.2 reference assemblies with C# 7.3: **0 errors, 2 warnings**. The warnings are the unassigned `FrontEndClickEffect.m_ClickEffect` scene field and a test-only `HttpRequestMonitor.LoginTime` stub field. This is a focused source harness, not a Unity Editor compile or Play Mode test.

## Backend TCP handshake test (verified 2026-12-26)

Backend CI run 51877814243 passed:
- Protobuf protocol module tests and vet.
- Server tests, including the raw TCP ClientHello -> ServerHello ->
  Heartbeat -> HeartbeatAck round trip.
- Server race tests, vet, and build.

The test initializes a guest session with the FFNOVA backend's own custom
protocol. It does not prove Garena login, original Free Fire wire compatibility,
Unity-client reachability from the VPS, or live Clash Squad gameplay.
