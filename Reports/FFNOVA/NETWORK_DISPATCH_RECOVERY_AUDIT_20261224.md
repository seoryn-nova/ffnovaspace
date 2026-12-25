# Network Message Dispatch Recovery Audit — 2026-12-24

Workflow:
- Run: [51531624615](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51531624615)
- Job: `message_dispatch`
- Artifact: `ffnova-network-message_dispatch-1-62-2`
- Artifact ID: `17746176207`
- MC2IL pin: `e3a836b6664c80fd050de7f7470db410acdc523b`

## Execution result

- Process exit code: 0.
- Generated CIL bodies: 14 / 14.
- Empty/unavailable bodies: 0.
- Analysis/codegen failures: 0.
- Four C# files emitted:
  - `GCommon/NetworkMessageDispatcher.cs`
  - `GCommon/NetworkMessageHandlerPair.cs`
  - `GCommon/TCPClientMessageUtil.cs`
  - `GCommon/TCPMsgPacket.cs`
- Output source bytes: 23,603.

The resolver emitted warnings for two referenced images that exceed PEReader's supported image size:
- `System.Core.dll`: 6,265,610,908 bytes.
- `Mono.Security.dll`: 7,832,053,144 bytes.
The guarded resolver skipped these references and completed C# output. This is an explicit unresolved-reference warning, not a silent successful resolution.

## Method/source quality gate — FAIL

### `NetworkMessageDispatcher.cs`
The emitted source includes:
- `Dictionary<TypedReference, NetworkMessageHandlerPair>` and `Dictionary<TypedReference, string>` fields.
- `RegisterHandler<T>`, `UnregisterHandlers`, `GetCmdType`, and `Invoke` signatures involving `TypedReference`.
- multiple `Expected Obj, but got Ref/I4/F4` CIL stack diagnostics.
- placeholder expressions including `0f`, null dictionary receivers, and dereferences of null pointers.
- one unsupported IL2CPP function-pointer tag `0x1B` emitted as a `System.Object` placeholder; the datapoint was `0x1F1F1F0C`.
These signatures and operations must not be treated as correct command dispatch logic.

### `TCPMsgPacket.cs`
- Header-size constants were emitted as unsupported `TypedReference` defaults.
- `Unserialize` contains object/int/value-type stack mismatches and null placeholders.
- `Serialize` contains pointer-level field reads and incorrectly named members produced by type resolution.
- The output does show a call to `IPAddress.NetworkToHostOrder` and a length-like result `num13 + 5`, but these details alone are not enough to infer packet framing or implement a compatible parser.

### `TCPClientMessageUtil.cs`
The source uses `JsonMapper.ToJson`, UTF-8 encoding, and JSON-like string conversion in a branch, but the surrounding buffer/return flow is partial and includes unresolved placeholders. This is not sufficient to claim that packet payload encoding has been reconstructed.

## Interpretation

The CIL generation stage completed 14/14 bodies without analyzer/codegen exceptions, but the generated source is still substantially degraded. The failure is now at type/signature/operand reconstruction, not method body extraction or C# resolver crashing.

Do not copy these files into Unity and do not use them as an authoritative TCP protocol implementation.

## Next focused inspection

Prioritize the exact ARM/CIL of:
- `TCPMsgPacket::Unserialize`
- `TCPMsgPacket::Serialize`
- `TCPClientMessageUtil::Serialize` / the actual overloads present in metadata
- `NetworkMessageDispatcher::RegisterHandler`
- `NetworkMessageDispatcher::Invoke`

Before rewriting source, resolve the actual command key type, header size constants, message length byte order, and payload serializer behavior. A single hard-coded guess for the length prefix or command width is unsafe.
