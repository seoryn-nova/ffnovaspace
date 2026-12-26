# Free Fire 1.62.2 — Room / Map priority recovery audit

**Date:** 2026-12-26  
**Input:** Exact Free Fire 1.62.2 ARMv7 native image and global metadata, Unity 2018.4.11f1, metadata v24.1.  
**Recovery method:** MC2IL CIL-backed DLL output; ILSpy C# decompilation; independent method-scoped source audit.

## Recovery batch outcome

Workflow [51963172649](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51963172649) recovered 10 selected methods to C# source (4 files, 67,918 source bytes). The C# recovery process exited 0, but the aggregate source-quality result was **BLOCKED**.

| Method | Source audit | Key blockers |
|---|---|---|
| COW.MapConfigData::MakeConfigID | CLEAR_STATIC_SCREEN | None reported |
| COW.MapConfigData::GetMapIDFromConfigID | CLEAR_STATIC_SCREEN | None reported |
| COW.MapConfigData::GetModeIDFromConfigID | CLEAR_STATIC_SCREEN | None reported |
| COW.RoomCreateRuleDataManager::GetHPConfigList | CLEAR_STATIC_SCREEN | None reported |
| COW.RoomCreateRuleDataManager::GetInitCoinConfigList | CLEAR_STATIC_SCREEN | None reported |
| COW.RoomCreateRuleDataManager::GetRoundNumConfigList | CLEAR_STATIC_SCREEN | None reported |
| COW.CSSharedItemDataManager::FindBattleFlagConfigDataByID | BLOCKED | 1 stack-category annotation, 1 null pointer, 5 raw pointers, 3 native-static fallbacks |
| COW.GameConfig::ReadUrlFromLocalConfig | BLOCKED | 1 null pointer, 30 raw pointers, 10 native-static fallbacks |
| COW.RoomCreateRuleDataManager::GetDropListConfigList | BLOCKED | 4 stack-category annotations, 1 Unsafe.Read, 3 null pointers, 11 raw pointers, 5 native-static fallbacks |
| COW.RoomCreateRuleDataManager::GetMapConfigIDListByRoomType | BLOCKED | 1 stack-category annotation, 1 null pointer, 4 raw pointers, 3 native-static fallbacks |

A clear static screen means the selected decompiled body has none of the audited unsafe constructs. It is not proof of native equivalence, correct project wiring, Unity compilation, or runtime behavior.

## Clean config-ID arithmetic recovered

The emitted methods are direct, deterministic unsigned arithmetic:

- MakeConfigID(map_id, mode_id) returns unchecked map_id * 1000u + mode_id.
- GetMapIDFromConfigID(configID) is the native compiler's magic-constant implementation of unsigned division by 1000.
- GetModeIDFromConfigID(configID) computes the remainder by subtracting quotient × 1000.

The recovered C# for division/remainder uses 274877907uL and a 38-bit shift. The test harness compares its result against C# unsigned division and remainder for boundary values and 100,000 deterministic samples across the uint32 domain.

The source fragment is stored at:
Recovered/FreeFire-1.62.2/Methods/MapConfigData.ConfigId.csfrag

The executable test mirror is deliberately outside Assets:
Tests/RecoveryAudit/MapConfigId/

It does not yet modify the Unity MapConfigData MonoScript. The source file path, original class declaration, GUID, scene/prefab references and type integration were not validated in this audit.

## Simple configuration-list getters

The following getters also passed the method-scoped static screen and returned their corresponding private list fields:

- GetHPConfigList() → m_HPConfigList
- GetInitCoinConfigList() → m_InitCoinConfigList
- GetRoundNumConfigList() → m_RoundNumConfigList

The source-level getters are simple, but their Unity data population, serialized references, lifecycle timing and actual contents remain unverified. No Assets were modified.

## Clash Squad relevance and remaining work

The batch contains useful underlying room/map configuration functions, not a recovered online Clash Squad flow. The battle-flag lookup and per-room configuration paths remain blocked. Additional Clash Squad methods in the separate FFNOVA Clash Squad logic recovery matrix also emitted CIL but failed the independent source gate; those are not included in the 10-method room/map table above.

Next safe actions:
1. Run the dedicated unsigned arithmetic regression workflow.
2. Resolve source paths and MonoScript GUIDs before considering any Unity integration.
3. Resolve pointer/static fallbacks for the blocked battle-flag, game-config and drop-list methods.
4. Continue with the priority Clash Squad methods only after their dependencies and data sources are mapped.

**No Unity Assets were modified by this room/map recovery batch.**
