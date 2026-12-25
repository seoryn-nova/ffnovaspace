# FFNOVA Repository Completeness and Recovery Audit

**Audit date:** 2026-12-23 (Africa/Algiers)
**Repository:** `seoryn-nova/ffnovaspace`
**Unity target:** 2018.4.11f1 / Free Fire 1.62.2 analysis target

## Verified repository content

| Area | Verified state |
|---|---|
| Unity Assets | 85,812 files; 4,736,980,002 bytes (4.412 GB); all top-level Asset directories independently counted from GitHub trees |
| Unity metadata | `.meta` files are included; preserve GUIDs and serialized references |
| Project settings | `ProjectSettings/ProjectVersion.txt` and `Packages/manifest.json` are present |
| Backend/protocol | Go source and protocol files are present |
| APK input | Extracted APK subtree contains 767 files / 189,504,410 bytes; APK itself is 44,780,497 bytes |
| Native input | ARMv7 `libil2cpp.so` (68,578,004 bytes), `libunity.so`, and `global-metadata.dat` (15,392,528 bytes) are present |
| Unity Library cache | Excluded; regenerable cache |
| Ghidra installation | Excluded; external application installation |

## Critical source-code gap

- `Assembly-CSharp.csproj` contains **9,032** `<Compile Include="Assets\\Scripts\\...cs">` entries.
- The current GitHub tree does not contain `Assets/Scripts`; only the `Assets/Scripts.meta` directory metadata entry is present.
- The local recursive Assets inventory supplied on 2026-12-23 reported **zero `.cs` files** under `Assets`.
- Therefore the repository contains serialized Unity assets and project metadata, but not the C# source files expected by the generated `Assembly-CSharp.csproj`. A successful repository integrity workflow is not a Unity compile result.
- The class inventory lists missing recovery targets including `GCommon.ResDecryption`, `GCommon.ConfigDataManager`, `GCommon.CsvDataIndexedReading`, `COW.GameVarDef`, `COW.ActiveSkillData`, `COW.WeaponData`, and `COW.PetConfigDataManager`.

## Config archive audit

- `Assets/Resources/config.zip`: 8,630,146 bytes; SHA-256 `45f8655d2e2147a0a6424eac0e51ecd8fbbc729adbb8728628e8e8664957a5f0`.
- ZIP contains 1,585 entries (1,511 files plus 74 directory entries), 8,840,776 bytes uncompressed.
- Contains 693 `.bytes` tables, 20 JSON files, 792 `.meta` files, 2 `.asset` files, and 4 `.txt` files.
- 691 `.bytes` files use an 8-byte little-endian length envelope followed by a payload padded to an 8-byte boundary. The two exceptions are `config/pvp_neoparadise/ScenePrefabTextureInfo.bytes` and `config/pvp_neoparadise/ScenePrefabTextureInfoIOS.bytes`; their binary prefixes contain serialized texture field names.
- Priority tables confirmed present: `ActiveSkill`, `AvatarSkill`, `AvatarSkillSlot`, `BuffData`, `BuffBehaviorData`, `BuffPreconditionData`, `WeaponTable`, `AttachmentTable`, `GrenadeTable`, `GameVar`, `DoubleJumpTable`, `CSRank`, `CSRankingAward`, `RoomCreate_CSEco`, `RoomCreate_CSShop`, `Pet`, `PetSkillInfo`, `PetSkillLevel`, `WeaponTablePVE`, and `MapConfig`.
- The read-only audit groups the first eight payload bytes for analysis. Those prefixes are fingerprints only; they are not proven encryption keys or IVs. High entropy in the payload alone does not prove a particular cipher.
- `FFNOVA Config Archive Audit` run **51466669217** completed successfully and uploaded artifact `ffnova-config-archive-audit`: https://github.com/seoryn-nova/ffnovaspace/actions/runs/51466669217.

## APK / OBB boundary

- The uploaded `free-fire-battlegrounds-1-62-2` subtree contains the extracted APK and its files, but GitHub's tree for that subtree contains no `.obb` file.
- The APK's `assets/bin/Data` subtree is not the full OBB data set; do not treat it as evidence that the original OBB sharedassets payload was uploaded.

## Active recovery work

- `.github/workflows/ffnova-targeted-csharp-recovery.yml` builds `seoryn-nova/MC2IL-NOVA` from branch `ffnova-recovery-1.62.2` with .NET 10.
- It targets `GCommon.ResDecryption`, `GCommon.ConfigDataManager`, `GCommon.CsvDataIndexedReading`, `COW.GameVarDef`, `COW.ActiveSkillData`, `COW.WeaponData`, `COW.PetConfigDataManager`, `COW.MapConfigData`, `COW.GameConfig`, and `proto.WeaponTableDesc`.
- The workflow checks out only the APK as its FFNOVA input, builds MC2IL, emits C# source for the selected types, and uploads the output as an Actions artifact rather than committing unreviewed generated code.
- Run **51466862530** is the active targeted recovery attempt at the time of this report. Do not claim source recovery until the run finishes and its artifact is inspected: https://github.com/seoryn-nova/ffnovaspace/actions/runs/51466862530.

## Next work sequence

1. Inspect the MC2IL artifact and verify whether the decryption/config-loader method bodies were recovered.
2. Reconstruct the config `.bytes` container decoder only after reading `ResDecryption` and the actual call path from `ConfigDataManager` / `CsvDataIndexedReading`.
3. Build a test harness against the 691 standard-envelope tables and the two nonstandard scene metadata files.
4. Verify `config.zip` version provenance before using its rows as Free Fire 1.62.2 balance values; folder names such as NeoParadise, Sonoran, Skeld Werewolves, and Tsukiyomi alone do not prove version compatibility.
5. Recover missing Unity C# source files and reconcile the 9,032 project-file references before claiming that Unity can rebuild from the repository.
