# FFNOVA ARMv7 Arithmetic Recovery — 2026-12-24

Target verified in the audit: Free Fire 1.62.2, Unity 2018.4.11f1, IL2CPP metadata 24.1, ARMv7.

## MC2IL changes

A dedicated MC2IL branch was tested before use:
- Branch: `ffnova-armv7-multiply-accumulate-20261224`
- Commit: `343290095cc40280ae9b628f809c6398b7cdc073`
- CI: https://github.com/seoryn-nova/MC2IL-NOVA/actions/runs/51590572287
- Build: success, 0 errors.
- Tests: LibMC2ILTests 19 passed; MC2IL.Core.Tests 369 passed, 1 skipped; 0 failures (388 total passed).
- Added ARMv7 lifting for MLA and MLS (32-bit multiply-accumulate/subtract) and UMULL (unsigned 32x32 -> 64-bit product).
- Added an explicit UInt64-to-UInt32 conversion represented in ISIL as U32WrapU64 and emitted as CIL `conv.u4`, so the two UMULL halves keep unsigned semantics.
- Tests include exact native instruction encodings for MLA, MLS, UMULL and the three exact MapConfigData bodies.

## Native target evidence

The native ISIL dump from the original game input records:
- `COW.MapConfigData::MakeConfigID(uint map_id, uint mode_id)` at `0x01026914`, 12 bytes:
  `mov r2, #1000; mla r0, r0, r2, r1; bx lr`
- `COW.MapConfigData::GetMapIDFromConfigID(uint configID)` at `0x01026920`, 20 bytes:
  `movw/movt r1, 0x10624DD3; umull r0, r1, r0, r1; lsr r0, r1, #6; bx lr`
- `COW.MapConfigData::GetModeIDFromConfigID(uint configID)` at `0x01026934`, 28 bytes:
  `movw/movt r1, 0x10624DD3; umull r1, r2, r0, r1; lsr r1, r2, #6; mov r2, #1000; mls r0, r1, r2, r0; bx lr`

The resulting unsigned logic is consistent with:
- `MakeConfigID(map, mode) = map * 1000u + mode` (32-bit unsigned arithmetic).
- `GetMapIDFromConfigID(id) = id / 1000u`.
- `GetModeIDFromConfigID(id) = id % 1000u`.

## FFNOVA CIL audit after the ARMv7 fix

Workflow: https://github.com/seoryn-nova/ffnovaspace/actions/runs/51591267060
Artifact: `ffnova-priority-method-il-audit-1-62-2` (artifact ID 17770561471).

Verified summary:
- Target: Unity 2018.4.11f1 / metadata 24.1 / ARMv7.
- Metadata methods expected/audited: 86,752 / 86,752; missing audit entries: 0.
- Selected/generated CIL bodies: 20.
- Methods with CIL stack-audit failures: 0.
- Methods with NotImplemented instructions: 1 (one instruction total).
- Methods with analysis warnings: 3.
- Total raw machine code bytes analyzed for the full image: 33,563,232.
- Total selected ISIL instructions: 2,798.
- Total selected CIL instructions: 244,719.

The three MapConfigData methods above are now all status `Generated`, with 0 NotImplemented instructions, 0 warnings and no CIL stack-audit failure:
- MakeConfigID: 4 ISIL / 12 CIL.
- GetMapIDFromConfigID: 12 ISIL / 24 CIL.
- GetModeIDFromConfigID: 15 ISIL / 36 CIL.

Other clean selected methods include:
- RoomCreateRuleDataManager: GetDropListConfigList, GetHPConfigList, GetInitCoinConfigList, GetCSShopWeaponList, GetMapConfigIDListByRoomType, GetFirstMapConfig, GetRoundNumConfigList.
- UIModelCustomRoom::InitDefaultCSSettingFromConfig.
- NetworkMessageDispatcher: GetCmdType, RegisterHandler, UnregisterHandlers.
- TCPMsgPacket::Unserialize.

Remaining selected-method warnings:
- TDMLikeShopConfigDataManager::GetShopConfigRes and GetTDMLikeConfigName: `this` local not found at r0.
- NetworkMessageDispatcher::Invoke: analysis warns method ends with a non-empty evaluation stack (-10); output may be wrong.
- TCPMsgPacket::Serialize: one ARMv7 instruction remains NotImplemented.
These are not approved for direct integration until inspected separately.

## Current decompilation caveat

The first ILSpy per-token attempt used original metadata tokens against a rebuilt DLL whose metadata tokens had been remapped; ILSpy therefore selected unrelated members. That method is invalid. A follow-up workflow now decompiles the six target types by full type name instead, after removing oversized reference PE images, then runs the static C# quality gate. Do not treat the old per-token C# artifact as valid source.

## Integration decision

The three MapConfigData arithmetic bodies are now recovered at the CIL level and pass the CIL stack audit. They are not yet integrated into Unity scripts or runtime-tested inside the game. The wider system remains incomplete: no playable APK, no verified network session, and no server/client protocol equivalence have been established.

Next: finish type-name ILSpy decompilation from the same audited DLL, inspect the relevant methods in context, then continue with the Clash Squad setup/shop and network dispatcher slices. Keep TCPMsgPacket::Serialize and NetworkMessageDispatcher::Invoke quarantined until their unresolved CIL warnings are corrected.
