# UIBaseController.Close — dependency method audit

**Date:** 2026-12-26 (UTC+01)  
**Native source:** Free Fire 1.62.2 ARMv7, Unity 2018.4.11f1, IL2CPP metadata 24.1.  
**MC2IL revision:** 2ed29d59d562ebe511524f13f304eadf81b867a2 (PR #34 head; open/unmerged).

## Batch result

Workflow [51971163914](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51971163914) successfully built MC2IL and recovered all five additional dependencies. Every selector produced one CIL body, zero NotImplemented instructions, no analysis warnings, and passed the CIL stack audit.

| Method | Native VA | Bytes | ISIL | CIL | C# source audit |
|---|---:|---:|---:|---:|---|
| UIBaseController.RemoveChild | 0x01E81B18 | 116 | 54 | 51 | BLOCKED |
| UIBaseController.OnUIClose | 0x01E82294 | 4 | 1 | 1 | CLEAR_STATIC_SCREEN |
| UIBaseController.OnUIDestory | 0x01E82298 | 4 | 1 | 1 | CLEAR_STATIC_SCREEN |
| UIBaseController.OnUIDestroy | 0x01E8229C | 4 | 1 | 1 | CLEAR_STATIC_SCREEN |
| UIBaseScene.RemoveRootController | 0x01E81AA4 | 116 | 54 | 51 | BLOCKED |

## Exact behavior recovered

The two list mutation methods are simple:

- `UIBaseController.RemoveChild(controller)` removes `controller` from `m_ChildControllers`.
- `UIBaseScene.RemoveRootController(uiController)` removes `uiController` from `m_RootControllers`.

Metadata confirms the fields:
- `UIBaseController.m_ChildControllers`: `List<UIBaseController>`, instance offset +20.
- `UIBaseScene.m_RootControllers`: `List<UIBaseController>`, instance offset +8.

However, the independent C# audit blocks both generated methods because their output contains one null-pointer marker, four raw pointer dereferences and three native static fallbacks each. The high-level `List.Remove` semantics are evident, but raw address expressions are not safe to paste into the Unity project without layout/runtime resolution.

The three lifecycle hooks are genuinely empty base implementations in this 1.62.2 binary:
- `OnUIClose()`: 4 native bytes, 1 ISIL / 1 CIL.
- `OnUIDestory()`: 4 native bytes, 1 ISIL / 1 CIL.
- `OnUIDestroy()`: 4 native bytes, 1 ISIL / 1 CIL.

All three generated bodies contain only the empty method body; their independent static source screens reported `CLEAR_STATIC_SCREEN`. The `UILauncherController` metadata contains no overrides for these three names, so the Launcher path uses these empty base hooks.

## What this proves about Close()

The native Close lifecycle can now be described more precisely:

1. Return immediately if `IsClosed`.
2. If `IsRootController`, get the active `UIBaseScene` and call `RemoveRootController(this)`.
3. If `ParentController` is non-null, call `ParentController.RemoveChild(this)`.
4. While `m_ChildControllers` is non-empty, take index 0, clear the child's parent reference, remove index 0, and recursively call the child's `Close()`.
5. Call the virtual `OnUIClose()` hook (empty base body for UILauncherController).
6. Unparent this controller's GameObject transform.
7. Set `IsClosed = true`.
8. Call `OnUIDestory()`, then `OnUIDestroy()` (both empty base bodies for UILauncherController).
9. If the GameObject still exists, invoke Unity `Object.Destroy(gameObject)`.

The parent/child relationship changes happen before recursive Close; this order prevents a child from remaining attached to the parent list while it is closing.

## Remaining blockers

- `UIBaseController.Close` remains BLOCKED by 1 stack-category mismatch, 5 Unsafe.Read calls, 51 raw pointers and 13 native-static fallbacks.
- `RemoveChild` and `RemoveRootController` remain BLOCKED by 1 null-pointer marker, 4 raw pointers and 3 static fallbacks each.
- `GameStartup.CloseLauncher` remains BLOCKED by 8 raw pointers and 4 static fallbacks.
- The inherited UIBaseController base class has not been restored as a Unity source file; no source stub was added.
- No Unity Assets were modified. Unity Editor import/compile, Play Mode, APK launch, Garena login and online Clash Squad are still unverified.

## Artifact

Workflow artifact: `ffnova-restart-dependency-methods-1-62-2`  
Run: [51971163914](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51971163914)  
Artifact ID: `17921267227`  
SHA-256: `a70ba06670b502cc9c372f4584f02e4a6b50425fe541ead710baf10835a1d6c8`
