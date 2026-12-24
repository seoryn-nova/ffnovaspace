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

## Current source-recovery blocker (verified 2026-12-24)

The checked-in Unity project currently has `Assets/Scripts.meta` but **no tracked `Assets/Scripts/` directory**. The generated `Assembly-CSharp.csproj` references source paths under `Assets\\Scripts\\*.cs`, so its presence is not proof that those source files are present or compilable from this checkout. The original gameplay C# source must be recovered and committed before claiming a complete Unity source project. The generated `Assembly-CSharp.csproj` contains **9,032** `Compile Include` entries under `Assets\\Scripts`, all unavailable in this checkout; its backup contains 9,209 entries. Neither project file includes the 29 reported FFNOVA system scripts. `FFNOVA.sln` currently declares **zero** projects.

The older `Reports/FFNOVA/Phase2A/SCRIPT_GUID_REFERENCE_AUDIT.csv` must not be used as a repair input: its header has 9 columns but its rows contain 8 fields, and the referenced-script column contains the literal `UNKNOWN_GUID`. A fresh audit must parse the Unity YAML `m_Script` GUIDs and match them to actual `.cs.meta` files.

The recovery pipeline is now focused on confirmed Free Fire 1.62.2 method selectors for player weapons/network, skills, Clash Squad room/map rules, network encryption, and config/CSV decryption. Recovered sources are not considered complete until the workflow emits them, they are reviewed, and they are added to `Assets/Scripts` with matching Unity metadata.
