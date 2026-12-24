# ARMv7 FNPTR Type Recovery Validation — 2026-12-24

## Source revision and checks

MC2IL feature branch: `ffnova-fnptr-nativeint`
Commit: `c5e4c845333fb933f6ced08ea93b96a9354111e4`
Pull request: [MC2IL-NOVA #29](https://github.com/seoryn-nova/MC2IL-NOVA/pull/29)
Base branch: `ffnova-24.1-armv7-index-xor`

MC2IL full solution build and test run:
- [Run 51532602090](https://github.com/seoryn-nova/MC2IL-NOVA/actions/runs/51532602090) — success.

FFNOVA targeted validation:
- [Run 51533347789](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51533347789) — success.
- Artifact: `ffnova-network-dispatch-fnptr-validation-1-62-2`.
- Artifact ID: `17746836400`.
- Generated CIL bodies: 6/6; empty/unavailable 0; analysis/codegen failures 0.
- C# files: `NetworkMessageDispatcher.cs` and `TCPMsgPacket.cs`.

## Measured comparison against prior dispatch recovery

Compared the earlier dispatcher export from artifact `17746176207` with the new targeted export:

| Metric in NetworkMessageDispatcher.cs | Baseline | FNPTR mapping |
|---|---:|---:|
| `TypedReference` occurrences | 48 | 29 |
| `0f` placeholders | 33 | 24 |
| Raw `*(uint*)null` placeholders | 14 | 7 |
| `Expected Obj` CIL mismatch comments | 16 | 15 |
| `IntPtr` occurrences | 6 | 6 |

The source change now maps IL2CPP `FNPTR` storage to `System.IntPtr` with an explicit warning that the underlying delegate/function-pointer signature is not reconstructed.

## Assessment

This is a measurable, bounded improvement in the generated dispatcher body. The native-pointer storage category is better preserved than treating FNPTR as `System.Object`, but method signatures still contain `TypedReference`, an incorrect float delegate argument, dictionary key mismatches, and null/operand placeholders. `TCPMsgPacket` still has invalid TypedReference constants/return shape and pointer read placeholders.

**Do not integrate these emitted C# files into Unity or claim TCP protocol compatibility.** PR #29 remains open against the FFNOVA recovery branch; it is not merged into MC2IL's recovery baseline yet.
