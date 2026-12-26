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

### RefreshConfigData — explicit blocker

Metadata says `RefreshConfigData()` is an instance method, but the generated body has no recovered `this` local and its only analyzer warning is `'this' local not found (operand: r0)`. The caller's ARM sequence sets `r0=0` for static `InitModules`, then immediately branches to `RefreshConfigData` without reloading the saved `this` register. This is not yet a proven safe call convention. The callee does not use `this` in the generated C# body, but its 16,296-byte body still has major static-screen blockers: 373 stack-category annotations, 80 `Unsafe.Read` calls, 46 null-pointer dereferences, 391 raw-pointer dereferences and 104 native static fallbacks. Do not integrate this method yet.

### EnterFrontEndGame — closure dependency

The emitted body creates a closure carrying the active `Scene`, reads the `GameEngine` field, clears the pause flag, builds an `Action` targeting `<EnterFrontEndGame>c__AnonStorey0.<>m__0`, and passes that delegate to `GameEngine.LoadAndRun<T>`. The closure constructor and callback were intentionally excluded by the earlier single-method recovery. They are now added as separate recovery selectors in the dependency workflow.

The C# auditor has also been corrected to understand IL2CPP nested type names using `+` and compiler-generated method names beginning with `<` (such as `<>m__0`). This prevents false `NO_SOURCE` results for nested closure methods.

## 4. Remaining blockers

1. Recover and audit the closure constructor and `<>m__0`; do not treat `EnterFrontEndGame` as self-contained until the callback is understood.
2. Resolve IL2CPP runtime static/type references and raw-pointer operations before integrating recovered methods.
3. Resolve the `RefreshConfigData` receiver / `r0` call convention against both native caller and callee behavior.
4. Keep `Restart` C# quality gate blocked until all 24 raw pointer expressions and 8 native-static fallbacks are resolved.
5. Recover `COWGameEntry.Awake` and `Start` independently; neither is validated as integrated.
6. Run Unity 2018.4.11f1 import/compile, Launcher Play Mode, Android build and device startup only after the source/scene bindings have been validated.

**No Unity Assets were changed in this audit.** PR #34 remains open/unmerged. No claim is made that the game currently boots, authenticates with Garena, or completes online Clash Squad.
