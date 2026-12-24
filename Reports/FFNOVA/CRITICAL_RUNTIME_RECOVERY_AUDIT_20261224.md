# FFNOVA Critical Runtime Recovery Audit — 2026-12-24

## Scope
Target: Free Fire 1.62.2, Unity 2018.4.11f1, ARMv7 / IL2CPP metadata 24.1.
Repository: `seoryn-nova/ffnovaspace`, branch `main`.
Recovery workflow head: `d74461a6d1f38b7feda55d25edde96e3d16d48fa`.
Pinned MC2IL revision used by these runs: `e3a836b6664c80fd050de7f7470db410acdc523b`.

## Verified completed method groups

| Group | Workflow / job | Process exit | Generated CIL bodies | C# files | Source bytes | Artifact |
|---|---|---:|---:|---:|---:|---|
| Room / map rules | [51529224803](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51529224803) | 0 | 10 / 10 | 4 | 70,422 | [17745053191](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51529224803/artifacts/17745053191) |
| CSV loader | [51529827410](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51529827410) | 0 | 9 / 9 | 1 | 35,268 | [17744353329](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51529827410/artifacts/17744353329) |
| Skills runtime | [51529827410](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51529827410) | 0 | 5 / 5 | 1 | 7,221 | [17744084625](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51529827410/artifacts/17744084625) |

The room/map output files are:
- `COW/CSSharedItemDataManager.cs`
- `COW/GameConfig.cs`
- `COW/MapConfigData.cs`
- `COW/RoomCreateRuleDataManager.cs`

The CSV output is `GCommon/ConfigDataManager.cs`.
The skills output is `COW/GamePlay/ActSkillManager.cs`.

The room/map, CSV, and skills logs report zero empty/unavailable targeted bodies and zero analysis/codegen failures. This is a CIL-generation result only; it does not establish semantic correctness or compile readiness.

## Current fast recovery run

[FFNOVA Fast Critical Logic Recovery — run 51529827410](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51529827410)

At the latest status inspection:
- `csv_loader`: completed successfully.
- `skills_runtime`: completed successfully.
- `config_decrypt`: still in progress after MC2IL build succeeded.
- `weapon_runtime`: still in progress after MC2IL build succeeded.

The latter two groups had no finalized artifacts at that inspection. Do not mark either recovered until its job exits successfully and an artifact is available.

## C# output quality gate — NOT READY FOR UNITY

The emitted files are diagnostic recovery material, not replacement Unity scripts. Inspection found:
- Multiple `NotSupportedException("Method body excluded by --recover-only.")` placeholders for methods outside the selected selector list.
- Pointer-level and unsafe code, `nuint` and `TypedReference` signatures, unresolved generic/type information, and fields represented as unsupported `data()`.
- A malformed-looking recovered skills signature containing a bracketed/invalid parameter identifier.
- Some selected map/config method bodies reduce to default/constant values or contain invalid object/float placeholders.

Therefore:
1. Do not copy these artifacts directly into `Assets/Scripts`.
2. Do not claim the recovered gameplay systems compile or run.
3. Use the output as evidence for a second type-flow/operand recovery pass, then write clean Unity 2018-compatible C# and test against the original methods.

## Config archive evidence

Run [51529309125](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51529309125) completed successfully.
- `Assets/Resources/config.zip`: 8,630,146 bytes; SHA-256 `45f8655d2e2147a0a6424eac0e51ecd8fbbc729adbb8728628e8e8664957a5f0`.
- 1,511 files / 74 directories.
- 693 `.bytes` entries; 691 match the known 8-byte length/padding envelope; two use a different unwrapped binary structure.
- The payload extraction is structural only. The inner table payloads remain encrypted. No decryption key, working decryptor, or parsed CSV rows are claimed.
- Useful tables are present, including `WeaponTable.bytes`, `CSRank.bytes`, `CSRankingAward.bytes`, `RoomCreate_CSEco.bytes`, `RoomCreate_CSShop.bytes`, and `MapConfig.bytes`.

## Release blockers still confirmed

- Repository README confirms there is no tracked `Assets/Scripts/` source directory; only `Assets/Scripts.meta` exists.
- The generated `Assembly-CSharp.csproj` references 9,032 unavailable source paths (backup: 9,209); `FFNOVA.sln` declares zero projects.
- No separate standalone OBB archive or complete external OBB payload is present in the repository snapshot.
- The Go backend has lobby/matchmaking/session/protobuf scaffolding, but the repository does not establish wire compatibility with the original Free Fire client protocol.
- No Unity compile, Android APK build, scene/prefab binding validation, or two-client online Clash Squad test has passed.

## Immediate critical order

1. Finish and inspect `config_decrypt` and `weapon_runtime` from run 51529827410.
2. Recover the client network handshake, authentication, packet framing, and authoritative Clash Squad state flow from exact 1.62.2 methods before claiming backend compatibility.
3. Recover and decrypt the exact CS room/map/economy/weapon tables; preserve the raw encrypted files and hashes.
4. Reconstruct clean C# source, add Unity `.meta` GUIDs, compile against Unity 2018.4.11f1, then bind only verified components.
5. Run a client/server smoke test; distinguish a working FFNOVA-native protocol from genuine compatibility with the original client.

---
This report records verified repository/workflow evidence only. It intentionally does not convert generated-body counts into gameplay-completion percentages.


## Additional Clash Squad and backend findings — 2026-12-24 06:56 UTC

### Dedicated Clash Squad recovery job

A separate focused workflow is now running:
- Run: [51530826389](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51530826389)
- Workflow: `.github/workflows/ffnova-clash-squad-logic-recovery.yml`
- Selected methods:
  - `COW.UIModelCustomRoom::InitDefaultCSSettingFromConfig`
  - `COW.RoomCreateRuleDataManager::GetFirstMapConfig`
  - `COW.RoomCreateRuleDataManager::GetCSShopWeaponList`
  - `COW.TDMLikeShopConfigDataManager::GetTDMLikeConfigName`
  - `COW.TDMLikeShopConfigDataManager::GetShopConfigRes`
  - `COW.CSSharedItemDataManager::FindBattleFlagConfigDataByID`
  - `COW.CSSharedItemDataManager::FindBattleFlagConfigDataByLinkID`
- MC2IL revision is pinned to `e3a836b6664c80fd050de7f7470db410acdc523b`.
- At the latest check, APK/MC2IL checkout and revision verification had succeeded; MC2IL build was still in progress. No C# artifact had been finalized.
- The job is not counted as recovered until it finishes and the resulting methods are inspected.

### Backend compatibility review

Repository inspection confirms that the existing Go service is a custom FFNOVA protocol scaffold, not a demonstrated implementation of the original Free Fire wire protocol:
- `gateway.handleClientHello` creates a session token from the current timestamp and generates a synthetic account ID. Its own code comment says real authentication validation is a production TODO.
- The server uses a custom four-byte length-prefixed protobuf envelope on TCP; its WebSocket endpoint is explicitly described as diagnostic.
- Existing protocol serialization tests validate FFNOVA's own protobuf round trips; they do not compare packets against a real 1.62.2 client.
- The backend CI workflow `.github/workflows/ffnova-backend-ci.yml` already exists and covers Go module tests, vet, and build. A duplicate backend-validation workflow was briefly created and then removed to avoid redundant CI.

Consequences:
- Do not label this backend as authenticated or original-client compatible.
- A synthetic test-client handshake may be useful for internal smoke tests, but cannot establish a playable original-client connection.
- Recover original client handshake/authentication, framing, crypto, and server state transitions before making a compatibility claim.

### Current branch bookkeeping

- The handover file `DEADLINE.txt` has been updated with this recovery snapshot.
- The duplicate CI workflow was removed; keep the existing `ffnova-backend-ci.yml`.


## Latest CI checkpoint — 2026-12-24 06:59 UTC

### Workflow integrity
The latest integrity check for commit `adc7eb9311ebb60b60634b960f57e7f1cddd8562` passed:
- [Repository Integrity run 51531286457](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51531286457) — success.

### Active recovery jobs at this check
The following runs had no final outcome or downloadable artifacts yet:
- [Network crypto recovery 51531286747](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51531286747): MC2IL build in progress; targeted recovery not yet started at the last step inspection.
- [Decryption primitives recovery 51531213746](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51531213746): two independent jobs (ResDecryption and AES decrypt helpers); MC2IL builds in progress. This overlaps the config_decrypt group in run 51529827410, so treat the outputs as duplicate evidence rather than separate implementation progress.
- [Combat damage recovery 51531059963](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51531059963): MC2IL build succeeded; targeted recovery step for PlayerNetwork behavior/kinematics and PlayerReaper damage methods was running.
- [Clash Squad logic recovery 51530826389](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51530826389): MC2IL build succeeded; targeted room/shop/battle-rule recovery step was running.
- [Fast critical recovery 51529827410](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51529827410): csv_loader and skills_runtime completed with artifacts; config_decrypt and weapon_runtime still running without final artifacts.

No output from an in-progress job should be counted as recovered until its job completes and an artifact is inspected.

### Backend validation result
A short-lived duplicate backend validation workflow run [51530919657](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51530919657) produced:
- Protocol module tests: success.
- Server module tests: success.
- Default `go vet`: failure on the `copylocks` analyzer because generated Protobuf `Vector3` and `Quaternion` messages, which embed `protoimpl.MessageState` / a mutex, are copied or passed by value in gameplay code and tests.
- Race tests and final server build in that duplicate workflow were skipped after vet failed.
- The canonical `ffnova-backend-ci.yml` uses `go vet -copylocks=false`, so this particular duplicate run is not proof that the canonical workflow fails. The copy-by-value warning remains a real design concern: use pointer semantics or separate plain domain structs before treating the backend as production-ready.

### Current interpretation
- There are real successful recovery outputs for room/map, CSV loader, and skill selectors.
- No network crypto, decryption, weapon runtime, or dedicated Clash Squad artifact had been finalized at this checkpoint.
- No Unity compile, Android APK build, real authentication, original-client protocol compatibility, or two-client Clash Squad session is verified.


## Network transport type recovery — 2026-12-24 07:00 UTC

A new matrix workflow was added:
- Workflow: `.github/workflows/ffnova-network-transport-recovery.yml`
- Commit: `37672c0f48f0436be4eb58d27e67a2ffcf07dc53`
- Run: [51531624615](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51531624615)
- Three independent jobs are active:
  1. `tcp_session_transport`: NetworkClient, NetworkSession, NetworkByteStream, TCPSession.
  2. `message_dispatch`: NetworkMessageDispatcher, NetworkMessageHandlerPair, TCPClientMessageUtil, TCPMsgPacket.
  3. `udp_transport`: UDPSession, UDPMsgPacket, UDPMsgPacketResendInfo, UDPMsgPacketTrackingData.
- All three jobs entered the recovery step after setup/build; no artifacts were finalized at the last inspection.
- These class-level exports will likely include methods outside the release-critical flow; use them to inspect exact framing, dispatch, retries, session state and transport details, not as complete source replacements.

Current active recovery work therefore includes:
- config_decrypt / weapon_runtime (run 51529827410),
- dedicated Clash Squad room/shop/round methods (run 51530826389),
- combat/player-network methods (run 51531059963),
- AES/ResDecryption helpers (run 51531213746),
- network encryption/TEA/TCP/HTTP methods (run 51531286747),
- transport/message/UDP classes (run 51531624615).

No new group is complete merely because its workflow step is active. Final job status, artifact presence, file contents, method warnings and placeholder audit remain required.


## Backend gameplay-domain correction — 2026-12-24 07:01 UTC

A source correction was merged through [PR #1](https://github.com/seoryn-nova/ffnovaspace/pull/1):
- Merge commit: `6fb53f07eab14d2838a66a616d4c9a5208947a79`.
- Replaces generated Protobuf `Vector3` and `Quaternion` values held/copied inside gameplay state with small gameplay-owned structs; converts Protobuf values at handler boundaries.
- This directly addresses the prior `copylocks` vet findings caused by `protoimpl.MessageState` being copied by value.
- PR validation run [51531542623](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51531542623) completed SUCCESS, covering protocol/server tests, vet as configured in the then-current workflow, and builds.
- A post-merge run was superseded/cancelled when backend CI was tightened; do not count that cancelled run as a failure.

Backend CI was strengthened in commit `afe92c7fdb62bee181c9b667565834adcbd7a7c1`:
- `.github/workflows/ffnova-backend-ci.yml` now runs default `go vet ./...` (including copylocks) and `go test -race ./...` in addition to tests/build.
- Strict post-fix run [51531846607](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51531846607) is active; at last check it was still in Go setup and had not yet started protocol/server tests.

The source-level fix is merged, but strict post-merge vet, race tests, and final build remain pending. It improves the FFNOVA backend code quality; it does not establish original Free Fire client protocol compatibility or real authentication.


## Strict backend CI passed — 2026-12-24 07:02 UTC

The post-fix strict backend run completed successfully:
- Run: [51531846607](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51531846607)
- Workflow commit: `afe92c7fdb62bee181c9b667565834adcbd7a7c1`.
- Commands verified from job log:
  - `Backend/protocol`: `go test ./...`, `go vet ./...`.
  - `Backend/Server`: `go test ./...`, `go test -race ./...`, `go vet ./...`, `go build ./...`.
- Both protocol and server test packages passed; gameplay/matchmaking/session race tests passed; no default vet copylocks warnings; final server build completed.
- This closes the specific Protobuf-by-value/copylocks issue. It validates the Go backend build and unit/race tests only. It does not establish authentication, original Free Fire 1.62.2 wire compatibility, deployment, or live gameplay.


## Network message-dispatch output reviewed — 2026-12-24 07:03 UTC

The `message_dispatch` job of Network Transport Recovery completed:
- Run: [51531624615](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51531624615)
- Job: `Recover message_dispatch` — success.
- Artifact: [17746176207](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51531624615/artifacts/17746176207)
- Process exit code: 0.
- CIL generation: 14/14 bodies, 0 empty/unavailable, 0 analysis/codegen failures.
- Four emitted files, 23,603 total source bytes:
  - `GCommon/NetworkMessageDispatcher.cs` (12,872)
  - `GCommon/NetworkMessageHandlerPair.cs` (688)
  - `GCommon/TCPClientMessageUtil.cs` (6,435)
  - `GCommon/TCPMsgPacket.cs` (3,608)

Quality audit:
- Source contains many `nuint`/unsafe pointer constructs and 48 `TypedReference` uses in NetworkMessageDispatcher alone; TCP client utility has 131 `nuint` occurrences; TCPMsgPacket uses `TypedReference` for its header constants and Unserialize return.
- Logs repeatedly report unsupported IL2CPP type tag `0x1B` (FNPTR), mapped to `System.Object` as a placeholder.
- Several field initializers remain `Not supported: data()`; generated code contains invalid pointer dereferences, null placeholders, wrong numeric substitutions, and decompilation artifacts.
- TCPMsgPacket's field names `Cmd`, `Region`, `Length`, `Data` are visible, but its Serialize/Unserialize bodies are not trustworthy enough to define wire framing.
- TCPClientMessageUtil output shows both Protobuf stream serialization and JSON UTF-8 serialization branches, but the branch discriminator/metadata path is not reconstructed with enough confidence to implement a wire-compatible serializer.
- These outputs are diagnostic only; they cannot be imported or compiled in Unity 2018.4 as-is.

Remaining Network Transport groups:
- `tcp_session_transport` and `udp_transport` were still in progress at last check, with no artifacts.
- Network crypto and decryption jobs also remained in progress.


### Concrete compile blockers in message_dispatch output

A token-level audit over the four recovered files found:
- 263 occurrences of `nuint` (not supported by the Unity 2018 C# 7.3 compiler).
- 56 occurrences of `TypedReference`.
- 13 `unsafe` declarations.
- 5 unsupported `data()` placeholders.
- 33 suspicious literal `0f` occurrences in the low-level dispatcher body.
- Two `NetworkMessageHandler<void>` uses; `void` cannot be used as a generic type argument in C#.

Thus the 14/14 CIL success is not a C# compilation result. The output is visibly not compilable as Unity 2018 C# 7.3 and must remain a diagnostic artifact.


### Root cause isolated for the dispatcher FNPTR warnings

The enum value is not an arbitrary unknown tag:
- IL2CPP defines `IL2CPP_TYPE_FNPTR = 0x1B` and documents its payload as a full method signature.
- In the pinned MC2IL source, `Il2CppTypeEnum` includes `IL2CPP_TYPE_FNPTR`, but `Il2CppTypeToContext.ResolveIl2CppType` has no explicit FNPTR branch.
- Therefore FNPTR reaches the generic unsupported-type fallback, where it is emitted as `System.Object`.
- This loses the native function-pointer signature and can corrupt delegate / calli-related method signatures.

No unsafe guessed parser was added. The actual 1.62.2 encoding and how the FNPTR payload is represented in the ARMv7 runtime metadata still need to be established before implementing a faithful reader. A blanket IntPtr or Object fallback may keep analysis alive but cannot be described as a recovered function signature.


### FNPTR datapoint sanity check

A fresh count over the complete message-dispatch recovery log found:
- 143 warnings for `IL2CPP_TYPE_FNPTR (0x1B)`.
- All 143 report the exact same raw datapoint: `0x1F1F1F0C`.
- This value is outside the previously verified ARMv7 executable/text mapping ranges and does not resemble a valid mapped pointer in the input image.
- Therefore the current evidence does NOT establish that `Il2CppType.Data.Dummy` for these entries is a directly dereferenceable pointer to a method signature. It may be a sentinel, protected/encoded representation, or an artifact of how the type records are loaded.
- Do not dereference `0x1F1F1F0C` or implement a method-signature parser based on that value. A raw type-table diagnostic and cross-check against native image mappings is required first.


## Focused Clash Squad recovery matrix added — 2026-12-24 07:11 UTC

To avoid waiting on the broader six-method job alone, a narrower four-job workflow was added:
- Workflow: `.github/workflows/ffnova-cs-essential-methods.yml`
- Commit: `2d0dc205df8820d1cd71e93e4216c64064ac2a62`
- Run: [51533415726](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51533415726) — queued at the time this checkpoint was written.
- Isolated one-selector jobs:
  1. `COW.UIModelCustomRoom::InitDefaultCSSettingFromConfig`
  2. `COW.RoomCreateRuleDataManager::GetFirstMapConfig`
  3. `COW.RoomCreateRuleDataManager::GetCSShopWeaponList`
  4. `COW.CSSharedItemDataManager::FindBattleFlagConfigDataByID`
- Each job has a 25-minute method-recovery timeout, uses the exact pinned MC2IL commit, and uploads separate source/log artifacts.
- This duplicates a subset of the wider Clash Squad run `51530826389` intentionally, to isolate any slow/failing selector and retrieve the most critical methods first.
- No result is claimed until each job completes and its artifact passes source-quality inspection.


## Three simple RoomCreateRuleDataManager accessors reconstructed — 2026-12-24 07:13 UTC

Review of the earlier room_maps artifact identified three direct field getters whose bodies are high-confidence:
- `GetHPConfigList()` -> `return m_HPConfigList;` (native field offset 16).
- `GetRoundNumConfigList()` -> `return m_RoundNumConfigList;` (native field offset 40).
- `GetInitCoinConfigList()` -> `return m_InitCoinConfigList;` (native field offset 44).

Each emitted body is only an Unsafe.Read of a list at the listed ARMv7 instance offset; the class declares the corresponding field with the same generic element type. No control flow, constants, or method calls need reconstruction for these accessors.

Candidate source is documented separately at `Reports/FFNOVA/VERIFIED_SIMPLE_ROOM_RULE_ACCESSORS_20261224.md`, commit `62ced40c0c6e65477f88c5ffccb29295e9b99b9b`.

These three methods are accepted as source-level candidates only. They have not been merged into Unity source because no tracked `Assets/Scripts` tree/dependency set exists. Other nearby methods remain rejected as corrupted or unselected.


## LocalConfig loader candidate reconstructed — 2026-12-24 07:14 UTC

The older room_maps artifact also recovered most of the control flow for `GameConfig.ReadUrlFromLocalConfig()`:
- Builds `Application.persistentDataPath/localConfig.json`.
- Logs the path, checks `File.Exists`, reads with `File.ReadAllText`, calls `JsonUtility.FromJson<LocalConfig>`, and logs the JSON text.
- Missing-file branch logs a warning and returns null.
- `LocalConfig` carries endpoint/region fields including ServerAddr, CDNAddr, VerAddr, MajorServerAddr, LogServerAddr, NetworkLogServerAddr, AppStoreAddr, ClientIP and _Country.
- The decompiler loses the successful parse return, emitting `object result = default; return (LocalConfig)result;`.

A clean candidate returning `JsonUtility.FromJson<LocalConfig>(json)` is documented in `Reports/FFNOVA/LOCAL_CONFIG_LOADER_RECONSTRUCTION_CANDIDATE_20261224.md`, commit `49e01ee390fb6a502ace870341f4d8ee1e41f4ed`.

This candidate's file I/O and JSON path are directly visible, but its successful return value remains inferred until the original CIL stack/return flow is checked. It is not merged into Unity source or used as a production endpoint loader.


## Internal TCP Clash Squad integration test added — 2026-12-24 07:15 UTC

Added `Backend/Server/clash_squad_tcp_integration_test.go` in commit `a0862f57fcf5f1542a48e6f7b28c19651f94764c`.

The test uses eight independent `net.Pipe` TCP client/server connections with the real server `Session`, gateway, protobuf Envelope framing and matchmaking manager. It submits eight `clash_squad` requests and asserts:
- every client receives a successful MatchmakingResponse;
- all eight subsequently receive MatchPrepare with the same non-empty match ID;
- the scene name is non-empty and round time is 300 seconds;
- `RoundsToWin == 4`;
- exactly two teams are present, each with four members;
- all eight test account IDs appear exactly once in the combined roster.

CI runs triggered by this commit:
- [Repository Integrity 51534209043](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51534209043) — queued.
- [Backend Build and Tests 51534209017](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51534209017) — queued.

This is a server-internal compatibility test for FFNOVA's own 4-byte length-prefixed protobuf protocol. The test seeds test account IDs directly in session state and intentionally bypasses login/authentication. It does NOT prove original Free Fire client protocol compatibility or authenticated matchmaking. No test result is claimed until CI completes.


## Focused CS first-map selector rejected after source inspection — 2026-12-24 07:19 UTC

The first finished job from the focused matrix:
- Run: [51533415726](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51533415726)
- Job: `cs_first_map` — completed successfully as a process.
- Artifact: [17746693668](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51533415726/artifacts/17746693668)
- Process exit: 0; one C# file, 10,656 bytes; selected CIL body count 1/1, no analysis/codegen failure.

Manual inspection of `GetFirstMapConfig` rejects it as a valid recovered method:
- Signature was emitted as `TypedReference` instead of the expected room-type/map configuration types.
- Local dictionary becomes `Dictionary<TypedReference, List<TypedReference>>`.
- Method tests `ContainsKey(0f)`, and `get_Item(0f)`; float zero is not a trustworthy reconstruction of the original room-type key.
- Several native address expressions resolve from a null/default object, with explicit `*(uint*)null` reads and literal addresses represented as offsets from zero.
- Return is cast through `TypedReference`; the returned list element is not type-resolved.
- This is not safe code and does not reveal the CS map-selection rule. Keep the artifact as diagnostic evidence only.

Focused matrix at the latest check:
- `cs_room_defaults`: still in recovery.
- `cs_first_map`: completed with rejected/invalid C# output above.
- `cs_shop_weapon_list`: in recovery.
- `cs_battle_flag_lookup`: queued.

Other active recovery groups still have no new finalized artifacts at this checkpoint: TCP/UDP transport, network crypto, AES/ResDecryption, combat damage, config decrypt, and weapon runtime.

Backend integration test run [51534209017](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51534209017) remained queued; no result yet for the new eight-client TCP Clash Squad internal test.


## Focused CS shop selector rejected after inspection — 2026-12-24 07:23 UTC

The focused `cs_shop_weapon_list` job completed and uploaded artifact:
- Run: [51533415726](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51533415726)
- Artifact: [17746837587](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51533415726/artifacts/17746837587)
- Exit code 0; one C# file, 10,647 bytes; one targeted CIL body generated.

Manual inspection rejects `GetCSShopWeaponList` as a usable recovered method:
- Parameter type is `TypedReference`; the dictionary key is also emitted as `TypedReference`.
- The native list element fields are loaded at offsets +4 and +8, but MC2IL renders the comparisons as `num3 == (uint)(int)type` and `num5 == (uint)(int)type`; the original shop type semantics are not reconstructed.
- Fallback dictionary is emitted as `Dictionary<TypedReference, List<RoomCreateCSShopData>>`, then calls `get_Item(0f)`, which is a corrupted substitute for the real key.
- It contains an explicit `*(uint*)null` read, and the static/list pointer and native reads remain unresolved.
- It is not safe to use and does not establish which list corresponds to each CS shop type. Keep artifact as diagnostic only.

Focused CS matrix at this check:
- `cs_first_map`: complete but rejected (artifact 17746693668).
- `cs_shop_weapon_list`: complete but rejected (artifact 17746837587).
- `cs_room_defaults`: still in progress.
- `cs_battle_flag_lookup`: queued.

## FNPTR hypothesis corrected and bounded diagnostic launched

Earlier note that raw FNPTR datapoint `0x1F1F1F0C` was simply outside mapped ranges was incomplete. The pinned MC2IL code uses XOR key `0x1F1F1F1F` for confirmed ARMv7/metadata 24.1 index decoding. Therefore:
`0x1F1F1F0C ^ 0x1F1F1F1F = 0x13`.

MC2IL's existing `Il2CppBinary.GetIl2CppTypeFromPointer` already supports an XOR-decoded type-table index with a strict bounds check against `_types.Length`. This makes `0x13` a plausible type-table index, not a native executable pointer. It does NOT yet establish a full function-pointer signature.

A diagnostic-only branch was created in MC2IL:
- Branch: `ffnova-fnptr-type-index-probe`
- Probe commit: `143a7079494e5a55e81e53e3e9e6cf8f501b38e4`
- Code adds a bounded lookup into `context.Binary.AllTypes[decodedIndex]`; no raw pointer dereference and no change to the FNPTR fallback.
- Consumer workflow commit: `03ff9739ec8a5512c45be4f73f1f4c6c4945b3b4`
- Run: [51535263683](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51535263683) — queued at the last check.
- The output should tell whether index 0x13 resolves to a concrete type table entry. Keep all function-pointer signature semantics unclaimed until inspected.

Other active recovery tasks remain unfinalized; see the run list in DEADLINE.txt.


## Existing FNPTR native-pointer improvement (PR #29) verified — 2026-12-24 07:27 UTC

The repository already contains a separate, independently validated MC2IL branch/PR:
- [MC2IL-NOVA PR #29](https://github.com/seoryn-nova/MC2IL-NOVA/pull/29), branch `ffnova-fnptr-nativeint`, commit `c5e4c845333fb933f6ced08ea93b96a9354111e4`.
- MC2IL full solution build/tests: [run 51532602090](https://github.com/seoryn-nova/MC2IL-NOVA/actions/runs/51532602090) — success.
- FFNOVA validation: [run 51533347789](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51533347789) — success; artifact [17746836400](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51533347789/artifacts/17746836400), 6/6 CIL bodies, 0 analysis/codegen failures.
- It maps FNPTR to System.IntPtr (not Object), explicitly preserving the native-pointer evaluation-stack category without claiming the method signature is recovered.
- Against previous dispatcher output: TypedReference occurrences fell 48 -> 29; suspicious 0f placeholders 33 -> 24; raw null-pointer placeholders 14 -> 7. It is a bounded improvement; output remains unusable for Unity and protocol integration.
- PR #29 remains open and targets the recovery branch. It has not been merged into the pinned baseline.

The additional probe branch created in this session (`ffnova-fnptr-type-index-probe`, commit `143a7079494e5a55e81e53e3e9e6cf8f501b38e4`) logs the bounded XOR-decoded table entry for datapoint `0x1F1F1F0C -> 0x13` without changing fallback semantics. Consumer run [51535263683](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51535263683) reached the instrumented MC2IL build step; its type-table probe had not run yet at this checkpoint. Do not duplicate PR #29 or merge either branch without explicit review.

## AES text wrapper and option type evidence

Artifact [17745638919](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51532935566/artifacts/17745638919) confirms:
- `GCommon.AES.DecryptText(string encoded, AESOption option)` parses pairs of hex characters into bytes, then calls `AES.Decrypt(byte[] cipherText, AESOption option)`, which returns a string.
- This establishes a hex-text wrapper only; it does not establish AES mode, key, IV, salt usage, KDF, padding, or binary config-table decryption.
- `AESOption` is a nested class under `GCommon.AES`, with static private fields `Password` and `Salt`.
- The previous option attempt [51533806650](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51533806650) failed because its selector used the dotted nested-type name `GCommon.AES.AESOption::.ctor`, which was not found.
- Workflow `.github/workflows/ffnova-aes-option-recovery.yml` now uses the nested-type selector `GCommon.AES/AESOption::.ctor`; the corrected retry [51535642406](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51535642406) is queued.
- AES initialization run [51533582324](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51533582324) remains in progress, targeting TCPSession.CreateAes / constructors and HttpManager initialization.
- Config-decryption slices run [51532935566](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51532935566): aes_decrypt, resource_decryption, and resource_create_decryptor still in progress at this checkpoint; only aes_decrypt_text has a completed artifact.

Do not equate AES text wrapping with the encrypted binary config.zip payload; the resource path is separately handled by ResDecryption.


## Focused CS battle-flag lookup rejected after inspection — 2026-12-24 07:33 UTC

The `cs_battle_flag_lookup` job in run [51533415726](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51533415726) completed and uploaded artifact [17748135653](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51533415726/artifacts/17748135653).
- Exit 0, 1/1 CIL bodies; one output file `COW/CSSharedItemDataManager.cs`, 8,208 bytes.
- Structural evidence: `ItemType.BattleFlag = 14`; class has `m_dictIdToBattleFlagConfigData` and `m_dictLinkIdToBattleFlagConfigData` dictionaries.
- Rejected method body: `FindBattleFlagConfigDataByID` uses `TypedReference` ID/key, literal static addresses based at zero, `object result = 0`, `TryGetValue(0f, ref *(float*)id)`, and `*(uint*)null`; result return is not connected to dictionary output.
- No valid lookup logic or scalar key type recovered. Full audit at `Reports/FFNOVA/CS_BATTLE_FLAG_LOOKUP_RECOVERY_AUDIT_20261224.md`, commit `24116ae3706694bae32481e57d440a16e41d1be6`.

The focused CS matrix currently has three completed-but-rejected method bodies (first map, CS shop weapons, battle flag); `cs_room_defaults` remained in progress at last check. These outcomes are diagnostics, not implemented gameplay logic.

### Latest actual localhost TCP CI
- Test file has been changed from `net.Pipe` to real `net.Listen("tcp", "127.0.0.1:0")`, `net.DialTimeout`, and `Accept` (commit `d3b03c68855fdcaec6f1d376e5a9a955c15e5921`).
- Verbose focused CI step was temporarily added but workflow parsing failed on that intermediate edit; latest workflow repair commit `fae243a9e1cce121f134cdc799c5cee2ad3f1fed` restored the valid strict backend workflow.
- Current backend CI run [51536729429](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51536729429) checks the modified real-socket test via `go test ./...`, then race, vet and build. It was in Go setup at last check; not yet passed.
- Previous run [51534209017](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51534209017) was green but had used `net.Pipe`; it is not proof of actual localhost TCP after the new change.

### FNPTR probe state
- Previous bounded probe [51535263683](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51535263683) failed from recursive type-name formatting / stack overflow in the diagnostic path.
- Retry [51536316772](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51536316772) uses MC2IL commit `3077c7862bd5d93a990b9783252f3a986dbed7c3` and avoids calling type `ToString()`; it was still in the FNPTR probe step at last check. Do not claim table index 0x13 is identified until a completed run logs the raw index/type record without recursion.
- Separate MC2IL PR #29 (`FNPTR -> IntPtr`) remains open and validated but unmerged. Its output improvement is bounded only.

### AES current jobs
- `AES.DecryptText` artifact 17745638919 only proves hex-string-to-byte wrapper then calls `AES.Decrypt(bytes, option)`; not binary config ZIP decryption.
- Corrected AESOption selector retry [51535992802](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51535992802) was queued at last check.
- AES initialization run [51533582324](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51533582324) remained active in selected method recovery.
- Resource decrypt / AES decrypt run [51532935566](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51532935566) remained active; only AES DecryptText had a final artifact.


## Real localhost TCP 4v4 server test verified — 2026-12-24 07:34 UTC

- Test implementation changed from in-memory `net.Pipe` to eight real OS TCP connections using `net.Listen("tcp", "127.0.0.1:0")`, `net.DialTimeout`, and `Accept`. Commit: `d3b03c68855fdcaec6f1d376e5a9a955c15e5921`.
- The test implementation is included in the successful CI head because the ancestry is:
  `fae243a9e1cce121f134cdc799c5cee2ad3f1fed` -> `9b964a7a549b84412d411a76c8b6ede6f5462f08` -> `3a96727cd21a44cf189e932a4abb4415f07e23ef` -> `d3b03c68855fdcaec6f1d376e5a9a955c15e5921`.
- Final run: [51536729429](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51536729429) — SUCCESS.
- Job log confirms protocol tests/vet and server `go test ./...`, `go test -race ./...`, `go vet ./...`, and `go build ./...` succeeded.
- Server package passed; gameplay, matchmaking, and session race tests passed.
- This confirms FFNOVA's own four-byte big-endian length-prefixed protobuf gateway can queue eight local TCP clients and deliver identical 4v4 MatchPrepare state. Test seeds synthetic accounts directly in session memory and bypasses authentication; it is not evidence for original Free Fire 1.62.2 protocol compatibility.

## Focused BattleFlag lookup output rejected

- Job `cs_battle_flag_lookup` in run [51533415726](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51533415726) completed process success and artifact [17748135653](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51533415726/artifacts/17748135653).
- Structural evidence: `ItemType.BattleFlag = 14`; `m_dictIdToBattleFlagConfigData` and `m_dictLinkIdToBattleFlagConfigData` fields exist.
- `FindBattleFlagConfigDataByID` remains corrupt: `TypedReference` argument/key, `TryGetValue(0f,...)`, null pointer read, static addresses based at zero, result not connected to dictionary output.
- Full audit at `Reports/FFNOVA/CS_BATTLE_FLAG_LOOKUP_RECOVERY_AUDIT_20261224.md`, commit `24116ae3706694bae32481e57d440a16e41d1be6`. Do not import or infer the real lookup ID from it.

## FNPTR type-table probe advanced

Run [51536316772](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51536316772) SUCCESS; artifact [17747818630](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51536316772/artifacts/17747818630).
- 8/8 CIL bodies, no analysis/codegen failures.
- Raw `0x1F1F1F0C` XOR `0x1F1F1F1F` = type table index 19.
- `AllTypes[19]` is `IL2CPP_TYPE_GENERICINST (0x15)`, raw datapoint `0x03F770F4`, byref 0.
- This is a bounded type-table entry that then points to a generic class record; it is not proof of a fully decoded FNPTR signature.
- A deeper probe in MC2IL was added in commit `4c615d4cf8b78d15e3696ae2c86f9297cda08b77` to read GenericClass type definition name/token and generic argument counts. That attempt failed at MC2IL build because the diagnostic omitted `using System;` for `Exception`.
- The missing namespace import is fixed in MC2IL branch `ffnova-fnptr-type-index-probe`, commit `48abbc43aa4d08f2ff591fce3be7cde1d4f4ae0c`.
- Updated consumer workflow commit `2b330d1c8f2fc87b8bd6f35a048727dd264d2480`; retry [51537708549](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51537708549) queued. No generic class type name is claimed until its artifact/log is inspected.

## Latest state of other long-running jobs

At this update:
- AESOption recovery [51535992802](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51535992802) failed; it used CLR nested-type selector `GCommon.AES+AESOption::.ctor`, but no successful result confirmed yet. A newer retry [51537508650](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51537508650) was queued.
- AES initialization [51533582324](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51533582324) still in recovery.
- Resource/AES slices [51532935566](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51532935566): only `AES.DecryptText` finalized; `AES.Decrypt`, `ResDecryption.Decryption`, and `ResDecryption.CreateDecryptor` remain active.
- CS room defaults [51533415726] still in progress; first-map, shop-weapon and BattleFlag lookup completed but all failed source-quality review.
- No config tables decrypted or Unity-ready gameplay scripts produced at this checkpoint.


## Clash Squad server round lifecycle added and strict CI passed — 2026-12-24 07:52 UTC

### Implementation
Added `Backend/Server/matchmaking/clash_squad_rounds.go` and integrated runtime registration into `Manager.formMatch`.
- Registers authoritative in-memory match state for exactly eight players and two four-player teams.
- Exposes `StartClashSquadRound(matchID)`; starts the next round from Ready/RoundOver, resets alive state and round stats, and broadcasts `MatchStateUpdate`.
- Exposes `RecordClashSquadElimination(matchID, attackerID, victimID, damage)`; validates active round, player membership, opposing teams, living attacker/victim, and nonnegative damage; records kill/death/damage; determines round winner once all members of one team are eliminated; broadcasts `RoundResult`, updated state, and `MatchResult` when a team reaches four round wins.
- Rejects empty match registrations and invalid 4v4 rosters before broadcasting MatchPrepare.
- Added tests:
  - `TestClashSquadRoundLifecycleEndsAtFourRounds` — simulates four successive 4-player team eliminations and verifies four RoundResult messages plus one final MatchResult for all eight sessions.
  - `TestClashSquadRejectsFriendlyAndRepeatedEliminations` — verifies friendly kills and duplicate victim eliminations are rejected.
- Strict backend CI after these changes:
  - [Run 51539043900](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51539043900) — success.
  - [Run 51539429537](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51539429537) — success after the empty-roster guard.
  - Logs confirm protocol tests/vet, server tests, server race tests, default vet, and Go build passed; matchmaking package passed both normal and race tests.

### Important integration boundary
This is server-side domain logic initialized when the match is formed. It is NOT yet connected to a trusted gameplay-event pipeline or a client "round ready" message:
- no Gateway handler calls `StartClashSquadRound` automatically;
- no authenticated client identity is proven;
- no server hit validation / weapon damage simulation feeds `RecordClashSquadElimination`;
- no original-client protocol compatibility is established.

Do not describe this as a playable Clash Squad round loop yet. It is an internally tested server-side round-state foundation. The method must only receive eliminations already validated by a future authoritative combat path; never trust a client's raw Kill event.

## AESOption constructor attempt — no credential recovery

Run [51537639110](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51537639110) completed and produced artifact [17747229851](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51537639110/artifacts/17747229851).
- Constructor catalog does contain `GCommon.AES+AESOption::.ctor`.
- However, the selected C# output does not include an explicit constructor body or any assignments to Password/Salt; both static fields remain `Not supported: data()`.
- No matching `.cctor` was found in the constructor catalog for AES/AESOption.
- Thus no AES password, salt, IV, KDF, cipher mode, or binary config decryption result was recovered.
- The prior AES DecryptText artifact remains only a hex-string-to-byte wrapper.

## FNPTR generic-class detail — bounded evidence, unresolved meaning

The fixed diagnostic artifact from [run 51537708549](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51537708549), [artifact 17747209420](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51537708549/artifacts/17747209420), shows repeatedly:
- raw datapoint `0x1F1F1F0C`, XOR key `0x1F1F1F1F` -> index 19;
- `AllTypes[19]` = `IL2CPP_TYPE_GENERICINST`, generic class VA `0x03F770F4`;
- type definition index 13, namespace `System`, name `IEquatable`1`;
- class generic-inst pointer `0x03F28734`, method-inst pointer `0`.

This confirms the bounded XOR lookup resolves to a System.IEquatable generic-class record in the loaded type table. It does NOT establish that the FNPTR union payload semantically references this record as a function signature. The same raw datapoint repeats across many occurrences, so treat it as suspicious/possibly sentinel-like until matched against native metadata/runtime behavior. Do not implement a signature parser based only on this lookup.

## Focused CS/AES/decryption job updates
- `cs_room_defaults` in run [51533415726](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51533415726) ended with no generated C# files (summary: 0 files, null exit code); no room defaults recovery is established.
- Previous `GetFirstMapConfig`, `GetCSShopWeaponList`, and `FindBattleFlagConfigDataByID` artifacts remain rejected after source-quality inspection.
- AESOption attempt recovered no field values as above.
- Broad resource AES/ResDecryption attempts still have no usable C# outputs. Do not claim config.zip payloads are decrypted.
