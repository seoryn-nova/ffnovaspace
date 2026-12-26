# UIBaseController.Close semantic fragment — evidence and limits

**Date:** 2026-12-26 (UTC+01)  
**Fragment:** `UIBaseController.Close.lifecycle.csfrag`

## Native identity

| Member | VA / field offset | Token / type |
|---|---:|---|
| UIBaseController.Close | 0x01E815E0 | 0x0600FF14 |
| UIBaseController.RemoveChild | 0x01E81B18 | 0x0600FF1C |
| UIBaseScene.RemoveRootController | 0x01E81AA4 | 0x0600FF79 |
| UIBaseScene.Instance | static +8 | GCommon.UIBaseScene |
| UIBaseScene.m_RootControllers | instance +8 | List<UIBaseController> |
| UIBaseController.ParentController | instance +12 | UIBaseController |
| UIBaseController.IsClosed | instance +18 | Boolean |
| UIBaseController.IsRootController | instance +19 | Boolean |
| UIBaseController.m_ChildControllers | instance +20 | List<UIBaseController> |

## Confirmed behavior

- `RemoveChild(controller)` and `RemoveRootController(controller)` both perform `List.Remove(controller)`.
- `OnUIClose()`, `OnUIDestory()`, and `OnUIDestroy()` are empty native base methods. Each has 4 native bytes / 1 ISIL / 1 CIL and passed the independent C# static screen. UILauncherController declares no overrides for these method names.
- `Close()` checks `IsClosed`, unlinks a root controller, unlinks itself from its parent, repeatedly removes child index zero, clears that child's parent reference, recursively closes the child, calls `OnUIClose`, detaches its transform, sets `IsClosed`, calls `OnUIDestory` then `OnUIDestroy`, then invokes Unity object destruction.
- The order of clearing ParentController and removing the child before recursively calling Close is directly visible in the generated C# body.

## Important limits

This fragment is a semantic source reconstruction based on metadata and the recovered control flow. It is not a verbatim safe replacement for the missing Unity source. The source audit for the actual generated `Close()` remains BLOCKED by 1 evaluation-stack category mismatch, 5 Unsafe.Read calls, 51 raw pointers and 13 static fallbacks. The two removal helpers also remain blocked by raw-pointer/static references. No source class, MonoScript GUID, prefab or scene reference has been created or changed.

Use this fragment only as a reference for the missing source closure. It must not be placed into `Assets` until the actual project type layout, inheritance, serialization, scene dependencies and remaining pointer semantics are validated.
