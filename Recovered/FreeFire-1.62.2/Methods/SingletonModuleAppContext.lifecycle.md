# Free Fire 1.62.2 — Singleton module lifecycle and Restart dependency audit

**Checkpoint date:** 2026-12-26 (UTC+01)  
**Native inputs:** ARMv7 `libil2cpp.so` + `global-metadata.dat`, Unity 2018.4.11f1, metadata 24.1.  
**MC2IL recovery revision:** `2ed29d59d562ebe511524f13f304eadf81b867a2` (PR #34 head; open/unmerged).  
**Metadata reader revision:** `5a35682c647e82ddb1104e3c0f36912b987c0899` (field offset decoding validated for this 24.1 input).

## 1. Evidence-backed lifecycle model

The native and metadata evidence supports this source-level lifecycle model:

```csharp
internal static void RegisterModule(ISingletonModule module)
{
    Modules.Add(module);
}

public static void InitModules()
{
    foreach (ISingletonModule module in Modules)
        module.Init();
}

public static void CleanupModules()
{
    foreach (ISingletonModule module in Modules)
        module.Cleanup();
}

static SingletonModuleAppContext()
{
    Modules = new List<ISingletonModule>();
}
```

This is a semantic reconstruction, not a verbatim copy of MC2IL's emitted unsafe C#. It is independently implemented in `Assets/Scripts/GCommon/SingletonModuleAppContext.cs` and covered by the lifecycle regression test.

### Metadata facts

- `GCommon.ISingletonModule` is a metadata interface (token `0x02002A22`).
- Its metadata method order is exactly:
  - index/slot 0: `Init()`, token `0x0600F030`.
  - index/slot 1: `Cleanup()`, token `0x0600F031`.
- `GCommon.SingletonModuleAppContext` (token `0x02002A24`) has:
  - static `Modules : List<ISingletonModule>`.
  - `.cctor` at `0x01E68E74`.
  - `RegisterModule(ISingletonModule)` at `0x01E689A0`.
  - `InitModules()` at `0x01E68A5C`.
  - `CleanupModules()` at `0x01E68C68`.
  - `HasCctor=true`.

### Native execution facts

- `InitModules` is 524 bytes. It creates a `List<ISingletonModule>.Enumerator`, loops using `MoveNext`/Current, resolves the interface implementation and performs indirect dispatch with `BLX r2` at `0x01E68BC8`. The selected interface implementation address is computed from the first vtable slot (base offset +192 / +0xC0), matching metadata slot 0 = `Init`.
- `CleanupModules` is also 524 bytes. Its corresponding interface dispatch uses base offset +200 / +0xC8, matching metadata slot 1 = `Cleanup`.
- Both methods include enumerator disposal and exception/finally paths. The current managed reconstruction uses `foreach`, which preserves enumeration order and disposal.
- `RegisterModule` reads the static `Modules` field and invokes `List<ISingletonModule>.Add(module)`.
- `.cctor` allocates a new `List<ISingletonModule>` and writes the reference into the static field.

### Recovery metrics

| Method | Native VA | Native bytes | ISIL | CIL | NotImplemented | CIL stack audit |
|---|---:|---:|---:|---:|---:|---|
| RegisterModule | `0x01E689A0` | 188 | 76 | 116 | 0 | pass |
| InitModules | `0x01E68A5C` | 524 | 186 | 300 | 0 | pass |
| CleanupModules | `0x01E68C68` | 524 | 186 | 300 | 0 | pass |
| SingletonModuleAppContext .cctor | `0x01E68E74` | 144 | 46 | 75 | 0 | pass |

MC2IL reports one generated body for each targeted method. No selected method emitted a `NotImplemented` instruction, and the CIL stack audit did not fail.

The independent C# source screen still marks the emitted bodies BLOCKED. It reports raw pointers/static fallbacks and, for Init/Cleanup, 7 evaluation-stack category annotations. This is why the source-level reconstruction is documented separately instead of copying those unsafe decompiler bodies into `Assets`.

## 2. Existing managed implementation tests

The lifecycle regression project compiles the actual checked-in source files:

- `Assets/Scripts/GCommon/ISingletonModule.cs`
- `Assets/Scripts/GCommon/SingletonModule.cs`
- `Assets/Scripts/GCommon/SingletonModuleAppContext.cs`

Workflow [51960415170](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51960415170) passed. The test verifies registration order, initial static registry construction, that a second `InitModules` does not re-run already initialized module instances, cleanup dispatch, and subsequent reinitialization.

Repository structure / Launcher integrity workflow [51960415210](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51960415210) also passed.

These are .NET C# 7.3 regression tests; they are not Unity Editor compilation, Play Mode, Android APK, or runtime game tests.

## 3. Restart dependency methods

The targeted recoveries show:

| Method | Native VA | Bytes | ISIL | CIL | Recovery status |
|---|---:|---:|---:|---:|---|
| `COWGameEntry.Restart` | `0x00A183A4` | 296 | 115 | 222 | Generated |
| `COWGameEntry.RefreshConfigData` | `0x00A12384` | 16,296 | 5,648 | 10,015 | GeneratedWithWarnings |
| `COWGameEntry.EnterFrontEndGame` | `0x00A16EC8` | 272 | 97 | 135 | Generated |
| `EnterFrontEndGame` closure constructor | `0x00A184CC` | 8 | pending separate selector | pending | now in recovery scope |
| `EnterFrontEndGame` callback `<>m__0` | `0x00A184F0` | 184 | pending separate selector | pending | now in recovery scope |

### RefreshConfigData — receiver resolved, method still blocked

Metadata says `RefreshConfigData()` is an instance method. The caller's ARM sequence sets `r0=0` for static `InitModules`, then calls `RefreshConfigData` without restoring the saved `this` register. The native callee prologue at `0x00A12384` immediately overwrites incoming `r0` with its class-initialization guard address before preserving or reading a receiver. The generated body does not use `this`; its only analyzer warning is `'this' local not found (operand: r0)`. The null receiver is therefore unused by this native method body; this receiver concern is resolved.

The 16,296-byte method remains unsafe to integrate. Its independent source audit found 373 stack-category annotations, 80 `Unsafe.Read` calls, 46 null-pointer dereferences, 391 raw-pointer dereferences and 104 native static fallbacks.

### EnterFrontEndGame — parent method and closure

A combined recover-only selector recovers the parent method, closure constructor and callback into one DLL. The nested type is preserved in the same C# file as the parent. Workflow [51965631199](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51965631199) confirmed generation of all three native bodies.

Metadata for the nested type is exact:
- Type: `COW.COWGameEntry+<EnterFrontEndGame>c__AnonStorey0`, token `0x020001AE`.
- Captured field: `scene`, type `UnityEngine.SceneManagement.Scene`, offset +8.
- Constructor: `0x00A184CC`, token `0x06000873`, 8 native bytes, 3 ISIL, 1 CIL.
- Callback: `<>m__0`, `0x00A184F0`, token `0x06000874`, 184 native bytes, 76 ISIL, 117 CIL.
- Parent fields: `m_GameEngine` at +12 and `<Paused>k__BackingField` at +20.

The parent body captures the active Unity Scene, reads GameEngine, clears Paused, creates an Action targeting `<>m__0`, and calls `GameEngine.LoadAndRun<T>(null, true, action)`. The callback invokes `GameStartup.CloseLauncher()` and then `SceneManager.UnloadSceneAsync(scene)`.

The parent C# audit is BLOCKED by 1 Unsafe.Read, 2 null-pointer dereferences, 10 raw-pointer dereferences and 5 native-static fallbacks. The callback audit is BLOCKED by 1 stack-category mismatch (Expected VT, got I4), 1 Unsafe.Read, 12 raw-pointer dereferences and 5 native-static fallbacks. Neither is safe to integrate yet.

ILSpy suppresses the explicit parameterless closure constructor from C# output because it is equivalent to a default constructor. The dedicated native-evidence-gated checker now verifies the exact nested type, absence of an explicit C# body, and native record (pointer `0x00A184CC`, 8 bytes, 3 ISIL, 1 CIL, 0 NotImplemented, no stack failure, no warnings). It returns `TRIVIAL_DEFAULT_CONSTRUCTOR` only when all evidence matches. Workflow [51966643845](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51966643845) verified that result.

## 4. Remaining blockers

1. Resolve parent/callback IL2CPP runtime static and raw-pointer operations before integrating either method.
2. Resolve the callback's VT/I4 evaluation-stack mismatch and verify the GameStartup singleton reference.
3. Keep `Restart` C# quality gate blocked until its 24 raw pointer expressions and 8 native-static fallbacks are resolved.
4. Recover `COWGameEntry.Awake` and `Start` independently; neither is validated as integrated.
5. Run Unity 2018.4.11f1 import/compile, Launcher Play Mode, Android build and device startup only after source/scene bindings have been validated.

**No Unity Assets were changed in this audit.** PR #34 remains open/unmerged. No claim is made that the game currently boots, authenticates with Garena, or completes online Clash Squad.


## UIBaseController close chain (2026-12-26)

`COW.UILauncherController` inherits `GCommon.UIBaseController` and does not override `OnUIClose`, `OnUIDestory`, or `OnUIDestroy`. The base bodies for these three hooks were recovered from the native binary; each is 4 bytes / 1 ISIL / 1 CIL and passed the independent C# static screen with no unsafe constructs. The close path first removes root/parent/child list links and recursively closes child controllers, then invokes the empty base hooks, unparents the GameObject, sets IsClosed, and destroys the object. `UIBaseController.RemoveChild` (0x01E81B18) and `UIBaseScene.RemoveRootController` (0x01E81AA4) both reduce to List.Remove(controller), but C# audits remain blocked by raw pointer/static address fallbacks. Full details: [UIBaseController.Close.dependencies.md](UIBaseController.Close.dependencies.md).
