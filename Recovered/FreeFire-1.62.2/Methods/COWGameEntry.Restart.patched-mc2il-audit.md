# COWGameEntry.Restart — patched MC2IL regeneration audit

**Date:** 2026-12-26 (Africa/Algiers, UTC+01)  
**Status:** Method-level recovery passed; C# source-quality gate remains blocked.  
**No Unity Assets were modified.**

## Exact inputs and revisions

- FFNOVA workflow: [51956137621](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51956137621)
- FFNOVA workflow head: `c4fcf8559e6b51d93244d6bb43cc50bc177b2812`
- MC2IL source: [PR #34](https://github.com/seoryn-nova/MC2IL-NOVA/pull/34)
- MC2IL checked-out revision: `2ed29d59d562ebe511524f13f304eadf81b867a2`
- Native method: `COW.COWGameEntry::Restart`, ARMv7 VA `0x00A183A4`, 296 bytes.
- `libil2cpp.so` SHA-256: `a7adebb15848da7fcb90f8a5ae758fb6ded58772a126c3b1a0b10458cb6921b2`
- `global-metadata.dat` SHA-256: `072B7CE38B12A6D6F5AFD6CCCA0CC7740C565EE3CF3172DB9FDB9C34571BFD69`

Both native input hash checks and the exact MC2IL commit check passed. The tested MC2IL revision built successfully. Recovery was restricted to the one Restart selector.

## Method-level result

The following gates passed:

- Selector resolved exactly once.
- Native pointer matched `0x00A183A4`.
- Native body length matched 296 bytes.
- MC2IL status: `Generated`.
- ISIL instructions: 115.
- CIL instructions: 222.
- `NotImplemented` ISIL instructions: 0.
- CIL stack audit: passed.
- Analysis warnings: none.
- Unrecovered call-argument warnings: none.
- Generated C# file exists and contains the Restart body.

This proves that the patched lifter can convert the exact native Restart body into CIL without the former unsupported instructions. It does **not** by itself prove that the emitted C# is suitable for Unity integration.

## C# quality audit — BLOCKED

The independent source-quality audit returned `BLOCKED` and the workflow correctly ended with exit code 2.

| Audit | Count |
|---|---:|
| Raw pointer dereferences | 24 |
| Native static fallbacks | 8 |
| `Unsafe.Read` calls | 0 |
| `Unsafe.Write` calls | 0 |
| Stack-category mismatches | 0 |
| Null-pointer dereferences identified by the checker | 0 |
| `NotImplemented` markers | 0 |
| Missing static-data placeholders | 0 |

Blocking reason: generated source still depends on raw pointers/static addresses whose IL2CPP layout must be resolved.

The emitted C# uses these native addresses (hex values derived from the emitted decimal constants):

- `0x04134C60`
- `0x040560E8`
- `0x040560EC`
- `0x0404C3D8`
- `0x04055D6C`

The last two addresses were already identified as source/destination TypeInfo candidates by the earlier lookup. That lookup did **not** resolve the slots themselves to global type names. Separately, the matching metadata and native field transfer prove the semantic field identities:

- `COW.GameVarDef.TcpBackgroundDeactiveTime_Android`: `System.Single`, static offset +1608.
- `GCommon.TCPParameters.BACKGROUND_DEACTIVE_TIME`: `System.Double`, static offset +8.

The field identity proof does not automatically resolve every TypeInfo/global slot in the emitted C#.

## Semantic issues to resolve before integration

1. The generated C# contains empty conditional blocks around the repeated native helper at `0x00775150`. Do not assume these guards are redundant until their runtime class-initialization semantics are mapped.
2. Metadata confirms `RefreshConfigData()` is an instance method, while the caller invokes it after `InitModules` with `r0=0` and does not restore the saved `this` register. The native callee prologue at `0x00A12384` immediately overwrites incoming `r0` with a PC-relative class-init guard address; it does not save or read the incoming receiver before that overwrite. The generated body contains no use of `this`, and the only MC2IL warning is `'this' local not found (operand: r0)`. This resolves the receiver question: the null receiver is unused by this native method body. It does **not** make the method source-ready; its raw-pointer and stack-category blockers remain.
3. The generated body retains raw native static addresses. These must be replaced by type-safe field/type references or otherwise proven against the exact IL2CPP layout.

## Artifacts

The workflow uploaded artifact `ffnova-cowgameentry-restart-patched-mc2il-1-62-2` (artifact ID `17914494877`, SHA-256 `db9a45658cfdebe6b4c8c3e54612ec650582dc3894340935820e85a4a5285bff`). It contains the generated `Assembly-CSharp.dll`, decompiled `COW.COWGameEntry`, `restart-method-quality.json`, the full recovery audit, and the run log.

The workflow's nonzero result is intentional: method-level CIL recovery passed, but the C# quality gate correctly prevented unsafe integration. Do not mark this workflow as a full success or relax the pointer gate just to turn it green.

## Next actions

1. Resolve the five raw static/TypeInfo addresses above against exact metadata, registration, and reference sites.
2. Determine what `0x00775150` does and whether its class-initialization side effects are represented in the clean C# method.
3. Receiver semantics are now resolved: native `RefreshConfigData` ignores incoming `r0`. Keep the method blocked until pointer/static fallbacks are mapped.
4. Regenerate the method and rerun the source-quality audit; only then consider moving the cleaned fragment toward Unity source integration.
5. Recover `Awake` and `Start` independently; do not copy the type emitted by this recover-only run into `Assets`, because all unselected methods are deliberately excluded.

Full Unity import/compile, Launcher Play Mode, APK launch, Garena login, and online Clash Squad remain unverified.
