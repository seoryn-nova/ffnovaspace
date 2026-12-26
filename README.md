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
- **127 C# source files** and **127 matching .meta files** are currently tracked.
- The restored subset includes Unity-2018-compatible NGUI sources, Launcher SDK / startup components, localization sources, and the custom FFNOVA network initializer.
- This remains a dependency subset, not the complete original Unity source tree.
- `Assembly-CSharp.csproj` contains **9,049 unique Compile Include paths** under `Assets/Scripts`; exact path comparison shows **8,922 referenced source paths are still absent** from the current tracked source set. The project file must not be treated as proof of source completeness.
- The Launcher scene currently has 11 non-empty `m_Script` GUID references. Ten have matching tracked script metadata. The remaining unresolved reference is `COW.FrontEndClickEffect` with GUID `f769e1854050a0e418cf1e783fc7147c`; its source is pending complete recovery and audit.
- A focused CI harness compiled 14 Launcher-core / FFNOVA transport source files against 31 recovered 1.62.2 reference assemblies using C# 7.3: **0 compiler errors, 1 warning**. The warning is in a test-only access stub. This is not a Unity Editor compile.
- Repository structure validation passed for the source-closure update.
- The full project has not yet been compiled by Unity 2018.4.11f1, and Launcher Play Mode, APK startup, and two-client online Clash Squad have not been verified.

The earlier `Reports/FFNOVA/Phase2A/SCRIPT_GUID_REFERENCE_AUDIT.csv` remains unsuitable as a repair input: its header has 9 columns but its rows contain 8 fields, and the referenced-script column contains the literal `UNKNOWN_GUID`. Future repairs must parse Unity YAML `m_Script` GUIDs and match them to actual tracked `.cs.meta` files.

The current source-recovery pipeline targets confirmed Free Fire 1.62.2 types and methods. Recovered C# is not considered complete until its CIL audit is clear, its generated source passes static review, it is added under `Assets/Scripts` with the original Unity GUID, and the Launcher dependency closure compiles in the Unity Editor.

## Launcher gateway configuration note (verified 2026-12-26)

The Launcher scene contains a gateway endpoint of `10.21.248.113:39001`. The backend executable defaults to `127.0.0.1:7777`, so deployment must explicitly bind the backend to a reachable address and port matching the client configuration. The backend security check also requires TLS for any non-loopback listener. The Launcher scene's `NetworkInitializer` is therefore configured to use TLS; its blank TLS server name falls back to the configured IP, so the server certificate must include that IP as a SAN or the scene must be configured with the certificate's DNS name. Do not disable certificate validation to work around a mismatch.

The custom FFNOVA TCP handshake is an FFNOVA guest-session protocol, not Garena's original Free Fire 1.62.2 wire protocol. It does not establish native in-match movement, combat, or state replication.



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

## Backend TCP handshake test (verified 2026-12-26)

Backend CI run 51877814243 passed:
- Protobuf protocol module tests and vet.
- Server tests, including the raw TCP ClientHello -> ServerHello ->
  Heartbeat -> HeartbeatAck round trip.
- Server race tests, vet, and build.

The test initializes a guest session with the FFNOVA backend's own custom
protocol. It does not prove Garena login, original Free Fire wire compatibility,
Unity-client reachability from the VPS, or live Clash Squad gameplay.
