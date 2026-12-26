# FFNOVA | Free Fire Nova Space

## Project baseline

- Game reference: Free Fire **1.62.2**.
- Unity editor version: **2018.4.11f1**.
- Target native architecture: Android ARMv7 / IL2CPP.
- Detected IL2CPP metadata version: **24.1**.

This repository contains the Unity project structure, the complete recovered/exported `Assets` tree, project settings and package manifest, selected original game-analysis inputs, backend/protocol source, analysis scripts, and reports.

## Uploaded source inventory

- Unity `Assets`: **85,812 files**, approximately **4.74 GB**.
- Extracted Free Fire package tree: **767 files**, approximately **189.5 MB**.
- APK: `free-fire-battlegrounds-1-62-2/com.dts.freefireth.apk`.
- ARMv7 native IL2CPP binary and metadata are included among the selected analysis inputs.

The Unity `Library` folder is a regenerable editor cache and is intentionally excluded. The local Ghidra installation is also excluded; it is not required to read the committed source tree.

## Important source boundary

No separate standalone OBB archive or complete OBB payload is present in this repository snapshot. The extracted APK tree is present, but it should not be treated as proof that every external game-data expansion file was uploaded. Add the exact 1.62.2 OBB input before relying on any analysis that requires it.

## Validation status

GitHub Actions currently provides repository-structure validation, config-archive inspection, and IL2CPP registration diagnostics. These checks do **not** establish that Unity has compiled the full project, that every recovered script is correctly bound to scenes/prefabs, or that online Clash Squad is playable.

The release-critical implementation target remains a working online Clash Squad client/server path. Backend presence and protocol definitions are groundwork, not proof of live server compatibility.

## Current source-recovery status (verified 2026-12-26)

A partial, version-aligned C# source closure is now tracked under `Assets/Scripts/`:
- **133 C# source files** and **133 matching .meta files** are currently tracked.
- The restored subset includes Unity-2018-compatible NGUI sources, Launcher SDK / startup components, localization sources, and the custom FFNOVA network initializer.
- This remains a dependency subset, not the complete original Unity source tree.
- `Assembly-CSharp.csproj` contains **9,049 unique Compile Include paths** under `Assets/Scripts`; exact path comparison shows **8,916 referenced source paths are still absent** from the current tracked source set. The project file must not be treated as proof of source completeness.
- The Launcher scene currently has **13 script component references / 11 unique non-null `m_Script` GUIDs**. All 11 unique GUIDs map to exactly one tracked C# source and `.meta` file, including `COW.FrontEndClickEffect` with its original GUID `f769e1854050a0e418cf1e783fc7147c`. The Repository Integrity workflow validates this mapping and rejects null or duplicate/missing script GUIDs.
- The focused Launcher-core CI harness now compiles **20 C# source files** (including managed MonoSingleton<T>, FrontEndClickEffect, TsiU.TSingleton<T>, and GCommon singleton-module reconstructions) against 31 recovered 1.62.2 reference assemblies using C# 7.3: **0 compiler errors, 2 warnings**. One warning is a test-only access stub; the other is CS0649 for the public Animator field, which is now assigned by the Launcher scene YAML and is checked separately. This is not a Unity Editor compile.
- Repository structure validation passed for the source-closure update.
- The full project has not yet been compiled by Unity 2018.4.11f1, and Launcher Play Mode, APK startup, and two-client online Clash Squad have not been verified.


The MonoSingleton<T>, COW.FrontEndClickEffect, TsiU.TSingleton<T>, and GCommon singleton-module sources are managed reconstructions rather than copied ILSpy output. Their generated C# contained unresolved stack categories and/or unsafe native-pointer reads. The click handler uses the recovered event-registration flow, first touch / mouse-down handling, and the current Animator depth for screen projection. Launcher.unity now serializes m_ClickEffect to the child UI_touchHint Animator (component fileID 26); its clip animates the Hint01 and Hint02 ripple tracks. Integrity run 51880981384 passed the hierarchy and field-binding checks. Runtime behavior still needs Unity Play Mode verification.

The earlier `Reports/FFNOVA/Phase2A/SCRIPT_GUID_REFERENCE_AUDIT.csv` remains unsuitable as a repair input: its header has 9 columns but its rows contain 8 fields, and the referenced-script column contains the literal `UNKNOWN_GUID`. Future repairs must parse Unity YAML `m_Script` GUIDs and match them to actual tracked `.cs.meta` files.

The current source-recovery pipeline targets confirmed Free Fire 1.62.2 types and methods. Recovered C# is not considered complete until its CIL audit is clear, its generated source passes static review, it is added under `Assets/Scripts` with the original Unity GUID, and the Launcher dependency closure compiles in the Unity Editor.

## Launcher gateway configuration note (verified 2026-12-26)

The Launcher scene contains a gateway endpoint of `10.21.248.113:39001`. The backend executable defaults to `127.0.0.1:7777`, so deployment must explicitly bind the backend to a reachable address and port matching the client configuration. The backend security check also requires TLS for any non-loopback listener. The Launcher scene's `NetworkInitializer` is therefore configured to use TLS; its blank TLS server name falls back to the configured IP, so the server certificate must include that IP as a SAN or the scene must be configured with the certificate's DNS name. Do not disable certificate validation to work around a mismatch.

Backend CI run [51877814243](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51877814243) also passed the raw TCP ClientHello / ServerHello / Heartbeat / HeartbeatAck round-trip integration test, server race tests, vet and build. This verifies only the custom FFNOVA backend session protocol, not native Garena login or live match replication.

The custom FFNOVA TCP handshake is an FFNOVA guest-session protocol, not Garena's original Free Fire 1.62.2 wire protocol. It does not establish native in-match movement, combat, or state replication.



## Latest whole-type recovery audit (verified 2026-12-26)

- Repository Integrity run [51879435462](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51879435462) passed. It validates the Launcher scene's 13 script component references / 11 unique non-null GUIDs against unique tracked source and metadata files.
- Whole-type recovery run 51879026148: AppsFlyerObject passed its 10-method CIL and generated-C# checks. SDKManager (24 methods) and MonoSingleton<T> (8 methods) had clear CIL audits but generated C# was rejected by static checks for unresolved stack categories / unsafe native reads. FrontEndClickEffect (9 methods) retains one blocked CIL method due to unrecovered input/projection operands.
- The managed MonoSingleton<T> reconstruction was corrected in commit 022cee26a2ef168d1aeceb790251d1cad1ccda7f: OnApplicationQuit clears the static singleton reference unconditionally, matching recovered control flow.
- Whole-type recovery artifacts for SingletonModule<T> (11 methods), SingletonModuleAppContext (4 methods), and ISingletonModule (2 interface methods) have been inspected. The first two have clear CIL method audits but unsafe/stack-inconsistent generated C#; managed reconstructions have now been added under Assets/Scripts/GCommon/ and included in the 20-source compile. The interface has no method bodies, as expected.
- TsiU.TSingleton<T> has 3 clear CIL methods; its generated C# is blocked by unsafe/native pointer patterns, so the managed lazy-instantiation reconstruction is retained.
- The broader legacy NGUI/reference harness run 51881361565 failed with 104 compile errors because the recovered reference assemblies omit Unity 2018 API surface used by NGUI (for example Mathf.PI, Profiler, and Collider2D.offset getters). Do not treat this incomplete reference set as the Unity Editor compiler or rewrite correct NGUI code to match stripped reference DLLs.
- Latest 20-source focused compile run 51881377244 passed: 0 errors, 2 warnings. The latest Repository Integrity run that checks the Animator Controller GUID is pending at the last update. No Unity Editor compile or Play Mode test has run; APK startup, native Garena login and online Clash Squad remain unverified.

## Local Unity Editor compile check

After closing any Unity Editor instance that has the project open, run this on
the Windows project machine:

```powershell
powershell -ExecutionPolicy Bypass -File C:\FFNOVA\FFNOVA_OPEN_UNITY.ps1 -BatchCompile
```

The batch mode runs Unity 2018.4.11f1 with batch import / script compilation,
writes a fresh Editor log and preflight report under C:\FFNOVA\FFNOVA_Diagnostics,
and returns a failing exit code if Unity exits unsuccessfully or C# compiler
errors are detected. This is a prepared local test path; it has not been run
on the user's Windows machine from this session. Review the generated log
before treating the project as compiled.

## Post-fix Launcher core compile (verified 2026-12-26)

The focused CI harness after the MonoSingleton correction is superseded by the expanded 20-source result below. The 17-source predecessor run 51878927672 passed with 0 errors and 2 warnings.

## Backend TCP handshake test (verified 2026-12-26)

Backend CI run 51877814243 passed:
- Protobuf protocol module tests and vet.
- Server tests, including the raw TCP ClientHello -> ServerHello ->
  Heartbeat -> HeartbeatAck round trip.
- Server race tests, vet, and build.

The test initializes a guest session with the FFNOVA backend's own custom
protocol. It does not prove Garena login, original Free Fire wire compatibility,
Unity-client reachability from the VPS, or live Clash Squad gameplay.

## GCommon module restoration and Launcher ripple binding (2026-12-26)

- Added managed implementations for ISingletonModule, SingletonModule<T>, and SingletonModuleAppContext. The registry preserves constructor-time registration order, interface-based Init/Cleanup dispatch, and the recovered init / partial-memory state flags. These are managed reconstructions from recovered 1.62.2 control flow, not copied unsafe ILSpy output.
- The original project manifest already referenced these three source paths; the missing source and unique Unity .meta files have now been restored.
- Focused compile run 51881377244 passed with 20 source files, 31 reference assemblies, C# 7.3, 0 errors and 2 warnings.
- Launcher.unity binds FrontEndClickEffect.m_ClickEffect to the existing child Animator on UI_touchHint (fileID 26). UI_touchHint.anim scales and fades the two ripple children Hint01 and Hint02, matching the click handler's recovered role. Integrity run 51880981384 passed the serialized-field and hierarchy checks.
- Integrity run [51882837827](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51882837827) passed Launcher and GCommon metadata checks: each source has a unique `.meta` GUID, the `touchHint.controller` GUID resolves uniquely, and its default state binds to `UI_touchHint.anim` (fileID 7400000).
- The 20-source compile does not load the scene or launch Unity. Play Mode, APK startup, native login and online Clash Squad remain unverified.
## GCommon lifecycle executable regression test (verified 2026-12-26)

- Added a standalone test project under `Tests/GCommonSingletonModules/` which links the actual three `Assets/Scripts/GCommon` source files; it does not duplicate their implementation.
- Workflow [51882632893](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51882632893) passed on .NET 8 using sparse checkout. It exercises lazy singleton creation, constructor-time registration, registration order, Init idempotence, Cleanup resetting the initialized flag, repeated unload dispatch, and reload only after unload.
- This is an executable regression test for the reconstructed managed behavior. It does not establish exact native equivalence or Unity runtime behavior.
- Source/recovery call-chain review confirms the soft-restart lifecycle: `GameStartup.Restart()` invokes `SingletonModuleAppContext.CleanupModules()` and opens the Launcher in restart mode; later `GameStartup.LaunchGame(true)` calls `m_MainEntry.Restart()`. The recovered `COW.COWGameEntry.Restart()` body calls `SingletonModuleAppContext.InitModules()`, then `RefreshConfigData()` and `EnterFrontEndGame()`. Evidence: MC2IL whole-type artifact 17886027309 from run 51879026148. The method is `GeneratedWithNotImplemented` (2 unimplemented ISIL instructions; no CIL stack-audit failure), so its complete body is not safe to restore as production C# yet; the specific lifecycle call is visible in the generated method body.
### Soft-restart lifecycle call-chain evidence

- `GameStartup.Restart()` performs login/session cleanup and calls `CleanupModules()` before `StartLauncher(true)`.
- `LaunchGame(true)` later calls `m_MainEntry.Restart()`.
- The recovered `COW.COWGameEntry.Restart()` body (artifact `17886027309` from recovery run `51879026148`) calls `InitModules()` before refreshing config and entering the front-end game.
- The GCommon test run [51882632893](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51882632893) passed, including cleanup followed by reinitialization.
- Recovery audit detail: `GameStartup.Restart()` is `Generated` (272 ISIL instructions, no warnings); `GameStartup.LaunchGame(bool)` is `GeneratedWithWarnings` (430 ISIL instructions, one stack-height-divergence warning); `COWGameEntry.Restart()` is `GeneratedWithNotImplemented` (113 ISIL instructions, 2 unimplemented instructions, no CIL stack-audit failure). These statuses come from MC2IL recovery run `51879026148` and its artifacts. The visible sequence is corroborated across the emitted method bodies, but `LaunchGame` and `COWGameEntry.Restart` are not fully audit-clean. We have not restored the full 109 KB COWGameEntry source because its whole-type audit also reports 306 stack-category mismatch comments, 22 `Unsafe.Read` calls, and 81 native-pointer fallbacks.
## COWGameEntry method-level ARMv7 forensic dump (2026-12-26)

- Added `Tools/RecoveryAudit/dump_armv7_method.py` to map an ELF32 little-endian ARM executable `PT_LOAD` segment and extract exact native method byte ranges by virtual address.
- Added unit tests for executable segment mapping, out-of-range rejection and ARM ELF validation.
- Added workflow `ffnova-gameentry-armv7-method-dump.yml`. It verifies the exact 1.62.2 `libil2cpp.so` SHA-256, runs the extractor tests, and emits both ARM-state and forced-Thumb disassemblies for `COWGameEntry.Awake`, `Start`, and `Restart`.
- Native ranges are taken from the MC2IL audit artifact generated against this same binary: Awake `0x00A11110` / 4724 bytes; Start `0x00A16648` / 2176 bytes; Restart `0x00A183A4` / 296 bytes.
- Workflow [51949656866](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51949656866) completed successfully on 2026-12-26. Its artifact was inspected; ARM-state decoding matches the prologue and call sequence, while forced-Thumb decoding was rejected as the wrong mode for this method.
- This is forensic extraction only. It does not modify game code or establish method semantics until the ARM/Thumb output is reviewed against the recovered CIL.
## COWGameEntry.Restart method-level reconstruction (verified 2026-12-26)

- The exact ARMv7 method bytes and instruction sequence were extracted from the SHA-256-pinned 1.62.2 `libil2cpp.so`. The 296-byte body calls `SingletonModuleAppContext.InitModules()` at VA `0x00A18410`, `RefreshConfigData()` at `0x00A18414`, performs a float-to-double static field transfer, and tail-branches to `EnterFrontEndGame()` at `0x00A184A8`.
- The formerly anonymous source/destination static fields are resolved by MC2IL metadata 24.1 and asserted by workflow [51950883215](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51950883215): `COW.GameVarDef.TcpBackgroundDeactiveTime_Android` (`System.Single`, static offset +1608) -> `GCommon.TCPParameters.BACKGROUND_DEACTIVE_TIME` (`System.Double`, static offset +8). The ARM instructions independently show `vldr s16`, `vcvt.f64.f32`, and `vstr d16` at the corresponding points.
- Preserved the recovered method body outside Unity's `Assets` tree at `Recovered/FreeFire-1.62.2/Methods/COWGameEntry.Restart.csfrag`, with a companion evidence report. This is a merge-ready method fragment, not a production integration: the containing `COWGameEntry` class remains unsafe to restore as a whole.
- The original unpatched MC2IL method audit reported two NotImplemented instructions (113 ISIL / 79 CIL). PR #34 adds VFP push/pop and PC-indexed dynamic-memory lowering; its exact 296-byte method fixture now lifts with zero NotImplemented instructions. The full `COWGameEntry` class remains unsafe to merge, and the startup `Awake`/`Start` paths are still unverified.
## ARMv7 VFP and COWGameEntry.Restart method recovery update (2026-12-26)

- The exact Free Fire 1.62.2 native body `COWGameEntry.Restart()` (ARMv7 VA `0x00A183A4`, 296 bytes) now has a passing regression fixture against the patched MC2IL lifter. It emits no `NotImplemented` ISIL nodes and checks the `d8` save/restore path and 8-byte stack adjustment.
- Root cause and MC2IL patch are preserved in [MC2IL-NOVA PR #34](https://github.com/seoryn-nova/MC2IL-NOVA/pull/34): ARMv7 `VPUSH`/`VPOP` register-list support plus preservation of dynamic register indices in PC-relative memory operands such as `ldr r0, [pc, r0]` and `strb r1, [pc, r0]`.
- The PR also hardens generic type graph traversal against cycles, exposed by the full test run. Its base is `ffnova-recovery-1.62.2`; its head is `2ed29d59d562ebe511524f13f304eadf81b867a2`.
- Validation on the exact PR head: workflow [51955311600](https://github.com/seoryn-nova/MC2IL-NOVA/actions/runs/51955311600) SUCCESS; `MC2IL.Core.Tests` 365 passed / 0 failed / 1 skipped; `LibMC2ILTests` 5 passed / 0 failed. The environment-dependent NEON probe is the one skip.
- The separate pull-request-triggered workflow was still pending when this README update was made. PR #34 is open and not merged. Do not describe the MC2IL fix as already present in the release recovery base until merge.
- The reconstructed method fragment remains at `Recovered/FreeFire-1.62.2/Methods/COWGameEntry.Restart.csfrag`; this PR changes MC2IL tooling and tests only, not Unity `Assets`. Full `COWGameEntry` class recovery, Unity import/compilation, Play Mode, APK launch, Garena login, and online Clash Squad remain unverified.
### PR #34 check completion

- Follow-up update: PR-triggered CI run [51955765813](https://github.com/seoryn-nova/MC2IL-NOVA/actions/runs/51955765813) completed SUCCESS on the PR head. Build and all tests passed.
- GitHub PR state is now `mergeable=true`, `mergeable_state=clean`. PR #34 remains OPEN and NOT MERGED pending review/merge; this distinction matters because the release recovery base still does not contain the patch.
## Targeted patched-MC2IL recovery run (2026-12-26)

- Added `.github/workflows/ffnova-cowgameentry-restart-patched-recovery.yml` to recover only `COW.COWGameEntry::Restart` with the CI-passing MC2IL PR #34 head `2ed29d59d562ebe511524f13f304eadf81b867a2`.
- The workflow verifies both original 1.62.2 input hashes and the exact MC2IL checkout SHA, rebuilds MC2IL, runs `--recover-only COW.COWGameEntry::Restart`, then requires zero NotImplemented instructions, a passing CIL stack audit, and no unrecovered call arguments before decompiling the type.
- Workflow [51956137621](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51956137621) completed the MC2IL build and one-method recovery successfully: 296 native bytes, 115 ISIL, 222 CIL, zero NotImplemented, zero stack-audit failures and no analysis warnings. The final C# quality audit is **BLOCKED** by 24 raw pointer dereferences and 8 native-static fallbacks; this is an intentional safety gate, not a lifter/build failure. The artifact contains the decompiled body and diagnostics. PR #34 remains open/unmerged. Detailed audit: [COWGameEntry.Restart.patched-mc2il-audit.md](Recovered/FreeFire-1.62.2/Methods/COWGameEntry.Restart.patched-mc2il-audit.md).

## COWGameEntry Restart semantic audit (2026-12-26)

- Corrected semantic probe [51958532901](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51958532901) passed using the validated IL2CPP 24.1 metadata reader revision `5a35682c647e82ddb1104e3c0f36912b987c0899`. MC2IL PR #34's tested head remains separately pinned for method lifting.
- Metadata confirms the exact pointers, signatures and static flags for `COWGameEntry.Awake`, `Start`, `Restart`, `RefreshConfigData`, `EnterFrontEndGame`, and `SingletonModuleAppContext.InitModules`. The first five are instance methods; `InitModules` is static.
- Metadata confirms both Restart static fields and exact offsets: source `GameVarDef.TcpBackgroundDeactiveTime_Android` is `System.Single` at +1608; destination `TCPParameters.BACKGROUND_DEACTIVE_TIME` is `System.Double` at +8.
- ELF inspection confirms the relevant TypeInfo indirection cells point to BSS/runtime class objects which are not present in the static ELF image. No type names are inferred from those missing bytes.
- The helper called at `0x00775150` has been saved and disassembled in ARM and forced-Thumb modes, but neither decode yet proves its semantics. Its function/unwind boundary remains to be determined.
- The caller sets `r0=0` before static `InitModules()`, then calls instance `RefreshConfigData()` without reloading saved `this`. This needs the callee epilogue and method body analysis before any C# rewrite.
- Dependency recovery workflow [51958998190](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51958998190) was added to recover `InitModules`, `RefreshConfigData`, and `EnterFrontEndGame` separately. Its build/recovery was still running at the time of this update.
- Repository integrity check [51958998188](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51958998188) passed.
- Evidence artifact [ffnova-cowgameentry-restart-semantic-probe](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51958532901/artifacts/17916262150) contains the field/method metadata, native reference map, raw helper bytes, and ARM disassemblies.
- No Unity Assets were changed. PR #34 remains open/unmerged. Unity compile, Play Mode, APK, Garena login, and live Clash Squad remain unverified.


## Restart closure and Room/Map recovery update (2026-12-26)

- Corrected `COWGameEntry.Restart` receiver analysis: `RefreshConfigData` is metadata-instance but the native prologue overwrites incoming `r0` before preserving/reading it, so the zero receiver is unused. The method remains blocked by 373 stack-category annotations, 80 Unsafe.Read, 46 null dereferences, 391 raw pointers and 104 static fallbacks.
- `EnterFrontEndGame` plus its closure were recovered together in a single CIL-backed DLL. The exact nested type, scene field offset, constructor and callback tokens/pointers are verified by metadata. The constructor checker classifies the suppressed no-op native constructor as `TRIVIAL_DEFAULT_CONSTRUCTOR` using exact evidence (8 bytes / 3 ISIL / 1 CIL / no NI / no warnings). The callback remains BLOCKED (1 stack-category mismatch, 1 Unsafe.Read, 12 raw pointers, 5 static fallbacks); the parent also remains BLOCKED (1 Unsafe.Read, 2 null dereferences, 10 raw pointers, 5 static fallbacks).
- Added detailed closure audit: [COWGameEntry.EnterFrontEndGame.closure.md](Recovered/FreeFire-1.62.2/Methods/COWGameEntry.EnterFrontEndGame.closure.md). Updated lifecycle report: [SingletonModuleAppContext.lifecycle.md](Recovered/FreeFire-1.62.2/Methods/SingletonModuleAppContext.lifecycle.md).
- Added evidence-gated constructor auditor and tests: `Tools/RecoveryAudit/audit_trivial_nested_constructor.py` and `Tests/RecoveryAudit/test_audit_trivial_nested_constructor.py`.
- The dependency workflow now uses linked combined closure C# audits and counts blocked reports accurately. Latest rerun: [51967500167](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51967500167) (in progress at the time of this note); prior run [51966643845](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51966643845) completed extraction and proved the constructor classification, but remained blocked on unsafe C# in other methods.
- Added `MapConfigData` config-ID source fragment and a standalone .NET test mirror outside Assets. Workflow [51965841718](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51965841718) passed boundary checks and 100,000 deterministic uint32 samples against unsigned division/modulo. Fragment: [MapConfigData.ConfigId.csfrag](Recovered/FreeFire-1.62.2/Methods/MapConfigData.ConfigId.csfrag). Full batch quality remains mixed: 6 of 10 room/map methods CLEAR_STATIC_SCREEN and 4 BLOCKED; see [RoomMaps.priority-audit.md](Recovered/FreeFire-1.62.2/Methods/RoomMaps.priority-audit.md).
- Singleton module lifecycle regression tests [51960415170](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51960415170) passed registration order, idempotent Init, Cleanup and re-Init. Unity structure / Launcher GUID integrity [51965031128](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51965031128) passed.
- PR #34 remains OPEN / NOT MERGED. No Unity Assets were changed in this round. No Unity Editor import/compile, Play Mode, APK, Garena authentication or online Clash Squad result is claimed.


## Launcher closure chain — UIBaseController recovery (2026-12-26)

- `GameStartup.instance` is a static COW.GameStartup field at offset +0; `GameStartup.CloseLauncher()` is an instance method at `0x010E9300` / token `0x0600DC1F`; its `m_LaucherController` field is `COW.UILauncherController` at offset +52.
- Metadata confirms `COW.UILauncherController` inherits `GCommon.UIBaseController`; it does not declare `Close()` itself. The inherited `GCommon.UIBaseController.Close()` is `0x01E815E0` / token `0x0600FF14`.
- `CloseLauncher` recovered to CIL. C# body confirms null-check, inherited `Close()`, and then nulling the controller field. Its C# audit is BLOCKED by 8 raw pointer dereferences and 4 static fallbacks.
- `UIBaseController.Close()` recovered: 1,220 native bytes / 575 ISIL / 693 CIL, zero NotImplemented, stack audit passed and no analysis warnings. C# audit remains BLOCKED by 1 stack-category mismatch, 5 Unsafe.Read, 51 raw pointers and 13 native static fallbacks.
- Its semantic flow removes root/parent links, closes child controllers recursively, calls OnUIClose, unparents the GameObject transform, sets IsClosed, calls OnUIDestory and OnUIDestroy, then destroys the GameObject. This is native-recovered flow; generated C# is not safe to integrate.
- Full dependency artifact: [workflow 51969794648](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51969794648), artifact `17920138684`, SHA-256 `62ee51bbd6a9d109bd7113d23e0e550a30846a422a323c149a0f00814a63199c`.
- Scene metadata confirms UnityEngine.SceneManagement.Scene is a 4-byte value type with m_Handle:int32 at offset 0. The callback stack annotation `Expected VT, got I4` remains blocked until the actual CIL stack category is reconciled.
- No Unity Assets changed; PR #34 remains open/unmerged; Unity compile, Play Mode, APK, login and online Clash Squad remain unverified.

## UIBaseController close dependency update (2026-12-26)

- Added five method recoveries to [dependency workflow 51971163914](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51971163914): UIBaseController.RemoveChild, OnUIClose, OnUIDestory, OnUIDestroy and UIBaseScene.RemoveRootController. All five produced CIL with 0 NotImplemented and passing stack audit.
- Three virtual lifecycle hooks are empty base bodies and passed the independent C# static screen: OnUIClose (0x01E82294), OnUIDestory (0x01E82298), OnUIDestroy (0x01E8229C), each 4 native bytes / 1 ISIL / 1 CIL. UILauncherController has no overrides for these names.
- RemoveChild (0x01E81B18) and RemoveRootController (0x01E81AA4) each implement List.Remove(controller), but C# screens remain BLOCKED with 1 null marker, 4 raw pointers and 3 static fallbacks per method.
- Parent Close() semantics are now mapped more accurately: unregister root; unlink from parent; clear child ParentController and remove first item before recursively closing each child; call empty lifecycle hooks; unparent transform; set IsClosed; destroy GameObject.
- Artifact: [ffnova-restart-dependency-methods-ui-lifecycle.zip](sandbox:/mnt/data/ffnova-restart-dependency-methods-ui-lifecycle.zip). Workflow artifact ID 17921267227, SHA-256 a70ba06670b502cc9c372f4584f02e4a6b50425fe541ead710baf10835a1d6c8.
- Dependency workflow remains BLOCKED at C# source gate (11 reports), while native body recovery for all selected methods succeeded. Unity structure / Launcher GUID integrity passed. PR #34 remains open/unmerged. No Unity Assets modified; no runtime or online match test performed.


## Unity Launcher readiness — 2026-12-26

- Launcher structure validation [51980093363](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51980093363) passed: 133 C# scripts / 133 matching metas / 133 unique GUIDs; 13 Launcher MonoBehaviours; 2,516 enabled build scenes; zero validator errors. The duplicate GameStartup component fileID 34 has been disabled; fileID 33 remains enabled.
- Startup source-closure preflight [51979874985](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51979874985) passed its four unit tests and produced a BLOCKED readiness report: 134 actual Assets C# files, 5 missing critical startup types (COWGameEntry, COWGameBase, UILauncherController, UIBaseController, UIBaseScene), and 8,916 missing project sources from 9,049 Assembly-CSharp.csproj includes. Launcher scene script GUID errors: 0.
- Added a Unity Editor scene-open smoke test at Assets/Editor/FFNOVAEditorLaunchSmokeTest.cs plus Windows runner FFNOVA_EDITOR_LAUNCH_SMOKE.ps1. It is not yet run: source compilation must pass first.
- Detailed evidence: [UNITY_STARTUP_READINESS_2026-12-26.md](Reports/UnityPreflight/UNITY_STARTUP_READINESS_2026-12-26.md). Preflight artifact ID 17924940667; Launcher structure artifact ID 17924107617.
- Static structure passes, but actual Unity compilation and game startup remain blocked. No placeholder classes were added. Unity Editor import/compile, Editor smoke test, Play Mode, APK, Garena login, backend handshake, and online Clash Squad are not verified.

