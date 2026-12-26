# COWGameEntry.Restart — method-level recovery evidence

**Status:** high-confidence reconstructed C# method body; not yet integrated into `Assets`.

## Reconstructed method body

```csharp
public void Restart()
{
    SingletonModuleAppContext.InitModules();
    RefreshConfigData();
    TCPParameters.BACKGROUND_DEACTIVE_TIME =
        GameVarDef.TcpBackgroundDeactiveTime_Android;
    EnterFrontEndGame();
}
```

## Independent native evidence

The exact ARMv7 method range is VA `0x00A183A4`, length 296 bytes, extracted from the 1.62.2 `libil2cpp.so` after SHA-256 verification:

`a7adebb15848da7fcb90f8a5ae758fb6ded58772a126c3b1a0b10458cb6921b2`

Key instructions and call targets:

| ARM VA | Native operation |
|---|---|
| `0x00A18410` | call `SingletonModuleAppContext.InitModules()` at `0x01E68A5C` |
| `0x00A18414` | call `COWGameEntry.RefreshConfigData()` at `0x00A12384` |
| `0x00A18464` | load `float32` from source class static fields +1608 |
| `0x00A18490` | convert `float32` to `float64` |
| `0x00A18498` | store `float64` into destination class static fields +8 |
| `0x00A184A8` | tail-branch to `EnterFrontEndGame()` at `0x00A16EC8` |

## Field identity from the matching 1.62.2 metadata

The MC2IL reader was pinned to revision `5a35682c647e82ddb1104e3c0f36912b987c0899`. It parsed metadata 24.1 and verified the exact static fields by declaring type, name, type, and field offset:

| Declaring type | Field | Type | Static offset |
|---|---|---|---|
| `COW.GameVarDef` | `TcpBackgroundDeactiveTime_Android` | `System.Single` | 1608 |
| `GCommon.TCPParameters` | `BACKGROUND_DEACTIVE_TIME` | `System.Double` | 8 |

The strict diagnostic asserts both rows and exits non-zero if the type, field name, field type, or offset changes. Workflow: [51950883215](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51950883215).

## Recovery limitations

- The whole `COWGameEntry` class is still not safe to restore. Its full-type audit contains 306 stack-category mismatch comments, 22 `Unsafe.Read` calls, and 81 native-pointer fallbacks.
- Method audit: `GeneratedWithNotImplemented`, 113 ISIL instructions, 79 CIL instructions, two NotImplemented instructions, no CIL stack-audit failure and no method-level analysis warnings.
- ARM disassembly and metadata prove the high-level sequence and float-to-double transfer, but this fragment remains outside `Assets` until the surrounding type, serialized Unity identity, and initial cold-start flow are independently recovered.
- Native class pointers at the two TypeInfo slots point into runtime `.bss` and are not file-backed in the static ELF image. Their declaring types were instead resolved by exact static field layout and the recovered method body; no claim is made that the TypeInfo pointer names were read directly from the file.

## Source provenance

- ARM disassembly artifact: workflow `51949656866`, artifact `17912960754`.
- TypeInfo / static-field workflow: `51950883215`.
- Whole-type MC2IL recovery artifact: workflow `51879026148`, artifact `17886027309`.
