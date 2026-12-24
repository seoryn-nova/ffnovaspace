# FFNOVA Recovery Artifact Quality Audit — 2026-12-24

Target: Free Fire 1.62.2, Unity 2018.4.11f1, ARMv7, IL2CPP metadata 24.1.

## Scope and evidence

This audit reviews the actual C# and logs downloaded from three GitHub Actions artifacts:

| Workflow | Run | Artifact | Result |
|---|---:|---:|---|
| Network Dispatch FNPTR Validation | 51574743776 | 17764320608 | Process exit 0; 2 C# files |
| Priority Method Recovery Matrix / room_maps | 51574752406 | 17762104550 | Process exit 0; 4 C# files |
| Clash Squad Logic Recovery | 51574760288 | 17765148454 | Failed; zero C# files |

Artifacts were downloaded and inspected locally. This report is based on summary.json, run.log, and generated source files, not solely on workflow conclusions.

## Network dispatcher / TCP packet output

- Files: NetworkMessageDispatcher.cs, TCPMsgPacket.cs
- Source size: 13,189 bytes
- MC2IL reported 6/6 selected CIL bodies generated, 0 analysis/codegen failures.
- Static audit findings:
  - 2 invalid NetworkMessageHandler<void> generic type arguments.
  - 21 generic usages involving TypedReference.
  - 26 CIL stack-category mismatch comments.
  - 12 Unsafe.Read<T> operations.
  - 14 null-pointer dereference expressions.
  - 5 method bodies explicitly excluded by the selector scope.
- Examples include Dictionary<TypedReference, ...>, TryGetValue(0f, ...), unsafe pointer reads and a dispatcher delegate generic instantiated with void.
- Decision: BLOCKED — do not integrate this output into Unity or the backend. The 6/6 body count indicates the generator emitted bodies; it does not demonstrate that their types or behavior are correct.

## Room maps / room configuration output

- Files: GameConfig.cs, RoomCreateRuleDataManager.cs, MapConfigData.cs, CSSharedItemDataManager.cs
- Source size: 70,422 bytes
- MC2IL reported 10/10 selected CIL bodies generated, 0 analysis/codegen failures.
- Static audit findings:
  - 20 generic usages involving TypedReference.
  - 2 TypedReference field declarations.
  - 10 CIL stack-category mismatch comments.
  - 7 Unsafe.Read<T> operations.
  - 6 null-pointer dereference expressions.
  - 235 Not supported: data() static-data placeholders.
  - 257 method bodies explicitly excluded by selector scope.
- Examples include Dictionary<TypedReference, ...>, List<TypedReference>, a numeric literal converted to TypedReference, and GetMapConfigIDListByRoomType containing mismatched float/object/value-type stack comments and pointer reads.
- Decision: BLOCKED — use only as metadata/name/signature leads, not executable game logic. Most static data and non-selected methods are intentionally absent; many selected statements still fail basic type consistency checks.

## Clash Squad multi-method output

- Workflow 51574760288 failed after the 40-minute recovery stage.
- Artifact contains run.log and summary.json only.
- process_exit_code is null; 0 C# files were emitted.
- Decision: no recovered Clash Squad method body from this run.

## Common upstream warnings

The successful room/network runs reported:
- FFNOVA ARMv7 XOR registration indices decoded: 271,420, key 0x1F1F1F1F.
- Missing primitive metadata records: BOOLEAN, I1, I2, U4, I8 and U8.
- Array descriptor 0x1F1F1F0E fell back to Type[17] and assumed rank 1; original rank was not verified.
- A function-pointer signature at datapoint 0x1F1F1F0C was not reconstructed and fell back to System.IntPtr.
- Generic method parameter K (MVAR index 0) repeatedly had no matching method-instantiation argument and was preserved open.
- System.Core.dll and Mono.Security.dll reference images were skipped because reported sizes exceeded PEReader limits (6,265,610,908 and 7,832,053,144 bytes).

These warnings point to unresolved type/array/FNPTR/generic-context handling. The warning-deduplication patch reduces repeated logging only; it does not resolve these semantic issues.

## Gate decision

No recovered source from these three artifacts is approved for Unity integration. Next work should isolate Clash Squad selectors one method per job, retain the quality report with each artifact, and fix metadata/type resolution at the MC2IL layer before using generated code.

A future artifact may pass the static screening gate and still require IL-level review and Unity compilation; the gate is not a behavioral-equivalence proof.
