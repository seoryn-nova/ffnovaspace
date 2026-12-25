# FFNOVA 1.62.2 — Verified Simple Room-Rule Accessors

Date: 2026-12-24
Target: Unity 2018.4.11f1 / ARMv7 / IL2CPP 24.1
Evidence artifact: room_maps recovery output from run 51529224803, artifact 17745053191.

## Three high-confidence methods reconstructed

The generated C# for these methods contains only a direct native field read, with no branches, arithmetic, calls, or container operations:

| Method | Recovered managed type | ARMv7 instance offset | Matching declared field |
|---|---|---:|---|
| `RoomCreateRuleDataManager.GetHPConfigList()` | `List<HPConfigInfo>` | 16 | `m_HPConfigList` |
| `RoomCreateRuleDataManager.GetRoundNumConfigList()` | `List<RoundNumConfigInfo>` | 40 | `m_RoundNumConfigList` |
| `RoomCreateRuleDataManager.GetInitCoinConfigList()` | `List<InitCoinConfigInfo>` | 44 | `m_InitCoinConfigList` |

The corresponding emitted bodies are:
- `Unsafe.Read<List<HPConfigInfo>>((void*)((nuint)this + 16u))`
- `Unsafe.Read<List<RoundNumConfigInfo>>((void*)((nuint)this + 40u))`
- `Unsafe.Read<List<InitCoinConfigInfo>>((void*)((nuint)this + 44u))`

Each address matches the existing same-class field with the same generic list element type and field declaration order. The generated implementation can therefore be expressed in normal C# as:

```csharp
public List<HPConfigInfo> GetHPConfigList()
{
    return m_HPConfigList;
}

public List<RoundNumConfigInfo> GetRoundNumConfigList()
{
    return m_RoundNumConfigList;
}

public List<InitCoinConfigInfo> GetInitCoinConfigList()
{
    return m_InitCoinConfigList;
}
```

## Important boundary

These three methods are safe, simple source-level reconstructions. They do not make the containing generated `RoomCreateRuleDataManager.cs` file Unity-ready. The rest of that file still contains unsupported stubs, invalid `TypedReference` types, corrupted operands, and methods whose selected bodies were not recovered.

Other nearby methods are explicitly NOT accepted:
- `GetMapConfigIDListByRoomType` contains a broken `0f` dictionary key and unresolved pointer/typed-reference operations.
- `GetFirstMapConfig` and `GetCSShopWeaponList` were not among the ten selectors in the old room_maps run and remain for the focused recovery jobs.
- `MapConfigData.GetMapIDFromConfigID` emits a suspicious constant return.
- `MapConfigData.MakeConfigID` and `GetModeIDFromConfigID` emit default values, not trustworthy recovered behavior.
- `CSSharedItemDataManager.FindBattleFlagConfigDataByID` is type/operand-corrupted and not accepted.

## Integration status

The reconstructed code above is a verified candidate patch only. It has not been placed into `Assets/Scripts`, because the repository has no tracked `Assets/Scripts` source tree and the containing dependencies have not been reconstructed/compiled. Compile against Unity 2018.4.11f1 after the project source structure is restored.
