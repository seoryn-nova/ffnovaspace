# Room / Map Method Recovery Audit — Free Fire 1.62.2

Date: 2026-12-24
Source workflow: [51529060876](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51529060876)
Artifact: `ffnova-room_maps-csharp-1-62-2` (ID `17745485582`)
MC2IL revision: `e3a836b6664c80fd050de7f7470db410acdc523b`

## Execution-level result

- Process exit code: 0.
- Generated CIL bodies: 10 / 10.
- Empty/unavailable bodies: 0.
- Analysis/codegen failures: 0.
- Generated C# files: 4 (70,422 source bytes).
- The C# files are scoped exports. Methods not selected in this run are emitted as explicit `NotSupportedException("Method body excluded by --recover-only.")` stubs; these are not recovered implementations.

## Source files emitted

- `COW/RoomCreateRuleDataManager.cs`
- `COW/MapConfigData.cs`
- `COW/GameConfig.cs`
- `COW/CSSharedItemDataManager.cs`

## Method-level quality review

| Selector | Observed output | Assessment |
|---|---|---|
| `RoomCreateRuleDataManager::GetHPConfigList` | Reads `List<HPConfigInfo>` from object field offset 16 | Clean-looking direct getter; verify field layout before binding |
| `RoomCreateRuleDataManager::GetRoundNumConfigList` | Reads `List<RoundNumConfigInfo>` from field offset 40 | Clean-looking direct getter |
| `RoomCreateRuleDataManager::GetInitCoinConfigList` | Reads `List<InitCoinConfigInfo>` from field offset 44 | Clean-looking direct getter |
| `RoomCreateRuleDataManager::GetMapConfigIDListByRoomType` | Decompiled dictionary lookup uses `0f`, contains null-pointer placeholder; parameter rendered as `TypedReference` | Not safe to integrate |
| `RoomCreateRuleDataManager::GetDropListConfigList` | Multiple `Expected Obj, but got I4/F4` CIL mismatch comments; `TypedReference` parameter | Not safe to integrate |
| `MapConfigData::MakeConfigID` | Returns a default `TypedReference` | Not recovered correctly |
| `MapConfigData::GetMapIDFromConfigID` | Returns constant `4294967` | Not recovered correctly |
| `MapConfigData::GetModeIDFromConfigID` | Returns a default `TypedReference` | Not recovered correctly |
| `GameConfig::ReadUrlFromLocalConfig` | Shows file path construction, `ReadAllText`, and `JsonUtility.FromJson`, but return is default/null-like and has invalid intermediate placeholders | Partial; not safe to integrate |
| `CSSharedItemDataManager::FindBattleFlagConfigDataByID` | Dictionary call uses `0f` and a `TypedReference` argument; invalid object placeholders | Not safe to integrate |

## Interpretation

This run proves that the metadata index fix and CIL-to-C# export path can produce files without the former PEReader crash. It does **not** prove that all ten recovered bodies are semantically correct.

The three simple collection getters are useful evidence of object field offsets. The more complex map/drop/config methods remain degraded and need a second logic/type-recovery pass before any Unity integration.

The run log also contains warnings for:
- missing `IL2CPP_TYPE_R4` metadata definition (the analyzer falls back to canonical `System.Single`);
- `IL2CPP_TYPE_FNPTR` (tag `0x1B`) being emitted through an `System.Object` placeholder.

Do not “repair” the suspicious methods by replacing `TypedReference`, `0f`, or null placeholders with guessed values. Recover their exact type flow and argument operands from the original ARM/CIL first.
