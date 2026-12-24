# FFNOVA — Recovery Sprint Update (2026-12-24 13:18 UTC)

Target: Free Fire 1.62.2 / Unity 2018.4.11f1 / Android ARMv7 / IL2CPP metadata 24.1.

## Verified MC2IL recovery improvement

PR #31 is open against the FFNOVA recovery branch:
https://github.com/seoryn-nova/MC2IL-NOVA/pull/31

Head branch: `ffnova-armv7-multiply-accumulate-current-20261224`
Head commit: `12d3392b48ab632b68dd215169d9a768720567f3`
Base branch: `ffnova-24.1-armv7-index-xor`
MC2IL CI: https://github.com/seoryn-nova/MC2IL-NOVA/actions/runs/51592043305

Validation for this exact head:
- Build succeeded with 0 errors.
- LibMC2ILTests: 13 passed, 0 failed.
- MC2IL.Core.Tests: 369 passed, 0 failed, 1 skipped.
- Total: 382 passed, 0 failed, 1 skipped.

Changes include warning de-duplication, ARMv7 MLA/MLS/UMULL lifting, and explicit unsigned UInt64-to-UInt32 conversion (`U32WrapU64` -> CIL `conv.u4`). Tests include exact instruction encodings and native MapConfigData function bodies.

## Target-native MapConfigData recovery

Native bodies from the uploaded 1.62.2 APK were confirmed at:
- `COW.MapConfigData::MakeConfigID` — `0x01026914`, 12 bytes.
- `COW.MapConfigData::GetMapIDFromConfigID` — `0x01026920`, 20 bytes.
- `COW.MapConfigData::GetModeIDFromConfigID` — `0x01026934`, 28 bytes.

With the tested ARMv7 support, the FFNOVA priority CIL audit (run 51591267060; artifact 17770561471) confirmed these three bodies are:
- Status: Generated.
- NotImplemented instructions: 0.
- Analysis warnings: 0.
- CIL stack audit failed: false.

Equivalent unsigned semantics:
- `MakeConfigID(map, mode) = map * 1000u + mode`.
- `GetMapIDFromConfigID(id) = id / 1000u`.
- `GetModeIDFromConfigID(id) = id % 1000u`.

The same 19-method priority audit reported 20 generated metadata method bodies overall, zero CIL stack-audit failures, one method with one NotImplemented instruction (`TCPMsgPacket::Serialize`), and three methods with analysis warnings. Clean selected methods included the room map/config methods, `UIModelCustomRoom::InitDefaultCSSettingFromConfig`, and network dispatcher registration/unregistration/GetCmdType. `NetworkMessageDispatcher::Invoke` remains flagged for a non-empty evaluation stack; two TDM shop methods have missing-this-local warnings.

## Type decompilation

Priority ILSpy run 51591790306 completed successfully and uploaded artifact 17771445578. The workflow now decompiles target types by full type name instead of using original metadata tokens against a rebuilt DLL (those tokens are remapped).

Inspected files:
- `COW.MapConfigData.decompiled.cs`
- `COW.RoomCreateRuleDataManager.decompiled.cs`
- `COW.UIModelCustomRoom.decompiled.cs`
- `COW.TDMLikeShopConfigDataManager.decompiled.cs`
- `GCommon.NetworkMessageDispatcher.decompiled.cs`
- `GCommon.TCPMsgPacket.decompiled.cs`

The MapConfig source matches the unsigned multiply/divide implementation for MakeConfigID and GetMapIDFromConfigID. However, ILSpy annotates GetModeIDFromConfigID at IL_004b with `Expected Obj, but got I4` and emits a suspicious object cast. Do not copy this C# implementation into Unity until the new raw IL dump is inspected. The workflow has now been extended to output raw IL for MapConfigData and RoomCreateRuleDataManager using documented ILSpy `--ilcode` support.

## FFNOVA workflows now pinned to the tested MC2IL head

The following main-branch workflows now pin `12d3392b48ab632b68dd215169d9a768720567f3`:
- `.github/workflows/ffnova-priority-method-il-audit.yml`
- `.github/workflows/ffnova-network-dispatch-fnptr-validation.yml`
- `.github/workflows/ffnova-priority-method-matrix.yml`
- `.github/workflows/ffnova-clash-squad-logic-recovery.yml`
- `.github/workflows/ffnova-targeted-csharp-recovery.yml`

They have launched new runs:
- Priority CIL audit: 51592900485.
- Network FNPTR validation: 51592909844.
- Priority method matrix: 51592917990.
- Clash Squad isolated methods: 51592926951 (pending/queued).
- Targeted CSharp recovery: 51592935073.

At checkpoint time, the four created jobs were still at build or pending stages; their new recovery results were not yet available.

## Current release truth

- The three MapConfigData arithmetic functions are recovered at CIL level with no unsupported instruction or stack-audit failure.
- Other room/network/CS methods have mixed status; selected CIL bodies can be generated, but some method warnings remain.
- Whole type C# files are not approved for integration wholesale. They contain excluded method stubs, pointer operations, static-data placeholders, and in some methods stack-category warnings.
- No playable APK is verified, no Unity integration/runtime test is confirmed, and no real 1.62.2 online Clash Squad session is confirmed.
- Backend is still a custom prototype and not proven compatible with the original client protocol.

## Next actions

1. Inspect raw `MapConfigData.il` from the newest audit and resolve the `GetModeIDFromConfigID` ILSpy type warning directly against actual IL.
2. Inspect selected methods only, not entire type files. Preserve clean CIL bodies and quarantine methods with warnings.
3. Review new priority/network/Clash Squad artifacts from runs 51592900485, 51592909844, 51592917990 and 51592926951.
4. For each clean method, compare CIL/ILSpy output with native disassembly and then map it into the correct Unity class and data fields; compilation alone is not enough.
5. Keep PR #31 open until review. Do not merge to the tool's default branch without a controlled recovery-branch integration.

END OF CHECKPOINT
