# GCommon.BaseGameContext — recovered source evidence

**Target:** Free Fire 1.62.2, Unity 2018.4.11f1, IL2CPP metadata 24.1  
**Recovery run:** https://github.com/seoryn-nova/ffnovaspace/actions/runs/51981458780  
**Artifact:** `ffnova-launcher-type-base_game_context-1-62-2` (17925405996)  
**MC2IL:** `2ed29d59d562ebe511524f13f304eadf81b867a2`

## Validation

- CIL audit: `CIL_METHODS_CLEAR`, 7/7 metadata methods audited, 0 blocked.
- C# pattern audit: 0 stack-category mismatch comments, 0 unsafe reads, 0 null-pointer dereferences, 0 raw unsafe pointer expressions, 0 native-pointer fallbacks.
- Static screen status: `INSPECT_MANUALLY`; that label is not a runtime/Unity compile pass. The counters above are the actual screening findings.
- This file is staged under `Recovered/`, **not** `Assets/`; it is not integrated into the Unity build.

## Metadata identity

- Type: `GCommon.BaseGameContext`
- Token: `0x02002A47`
- Base type: `System.Object`
- No static constructor.
- Instance fields:
  - `m_HasInit`: `System.Boolean`, offset 8.
  - `<CurrentGame>k__BackingField`: `GCommon.BaseGame`, offset 12.
- Methods and native method pointers:
  - `.ctor()`: `0x01F49CC8`
  - `get_CurrentGame()`: `0x01F49CD0`
  - `set_CurrentGame(BaseGame)`: `0x01F481F8`
  - `Init()`: `0x01F48200`
  - `Destory()`: `0x01F49CD8`
  - `OnInit()`: `0x01F49D10`
  - `OnDestroy()`: `0x01F49D14`

## Blocking dependency

The property and backing field reference `GCommon.BaseGame`. That type is not present as usable source in `Assets/Scripts/GCommon`; its own current recovery is blocked by one unimplemented CIL instruction in `BaseGame.UnInit()` and additional unsafe decompiler output. Therefore this file must not yet be copied into `Assets/Scripts` or represented as Unity-integrated.
