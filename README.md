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
