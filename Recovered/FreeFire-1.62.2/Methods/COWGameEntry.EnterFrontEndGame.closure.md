# COWGameEntry.EnterFrontEndGame — closure recovery and source audit

**Date:** 2026-12-26 (UTC+01)  
**Native input:** Free Fire 1.62.2 ARMv7, Unity 2018.4.11f1, IL2CPP metadata 24.1.  
**MC2IL revision:** 2ed29d59d562ebe511524f13f304eadf81b867a2 (PR #34 head; still open/unmerged).  
**Metadata reader:** 5a35682c647e82ddb1104e3c0f36912b987c0899.

## 1. Exact metadata identity

The metadata probe run [51964636224](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51964636224) succeeded and identified:

| Item | Metadata fact |
|---|---|
| Outer type | COW.COWGameEntry, token 0x020001AD |
| m_GameEngine | GCommon.GameEngine, instance field offset +12 |
| Paused backing field | System.Boolean, instance field offset +20 |
| Nested closure type | COW.COWGameEntry+<EnterFrontEndGame>c__AnonStorey0, token 0x020001AE |
| Closure field scene | UnityEngine.SceneManagement.Scene, instance offset +8 |
| Closure .ctor | 0x00A184CC, token 0x06000873, instance, no parameters |
| Closure callback <>m__0 | 0x00A184F0, token 0x06000874, instance, no parameters |
| GameEngine.LoadAndRun overload | 0x01E534E0, instance: LoadAndRun(BaseGameContext sharedData = null, Boolean useAdditiveLoading = false, Action onFinished = null) |

The callback type, method pointers, exact tokens and field types/offsets are from the original metadata, not guessed from generated C#.

## 2. Recovered native method bodies

The combined recovery workflow [51965631199](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51965631199) recovered EnterFrontEndGame and both nested methods together in one output DLL. The run completed CIL generation, decompilation, and all source audits; it correctly exited non-zero because unsafe source patterns remain.

| Method | Native VA | Native bytes | ISIL | CIL | NotImplemented | CIL stack audit |
|---|---:|---:|---:|---:|---:|---|
| COWGameEntry.EnterFrontEndGame | 0x00A16EC8 | 272 | 97 | 135 | 0 | pass |
| closure .ctor | 0x00A184CC | 8 | 3 | 1 | 0 | pass |
| closure <>m__0 | 0x00A184F0 | 184 | 76 | 117 | 0 | pass |

All three selected bodies were generated. No selected body contained NotImplemented instructions, and there were no analysis warnings.

## 3. Reconstructed control flow

The parent method's emitted body shows this sequence:

1. Runs a native class-initialization guard.
2. Allocates the compiler-generated closure object.
3. Reads the active Unity Scene using SceneManager.GetActiveScene().
4. Stores that Scene into closure field scene at offset +8.
5. Reads the GameEngine instance from COWGameEntry field offset +12.
6. Sets Paused to false at field offset +20.
7. Constructs an Action whose target is the closure instance and whose method pointer is <>m__0.
8. Calls GameEngine.LoadAndRun<T>(null, true, action).

The recovered callback body then:

1. Runs its own type-initialization guard.
2. Resolves the GameStartup singleton through native type/static references.
3. Calls GameStartup.CloseLauncher().
4. Calls SceneManager.UnloadSceneAsync() with the Scene captured in the closure's +8 field.

This is the semantic interpretation of the generated method body. It is not yet a clean, source-safe C# reconstruction because several native memory references remain unresolved.

## 4. C# audit result

The parent method is BLOCKED by:
- 1 Unsafe.Read
- 2 null-pointer dereferences emitted by the lifter
- 10 raw-pointer dereferences
- 5 native static-address fallbacks

The callback <>m__0 is BLOCKED by:
- 1 evaluation-stack category mismatch (Expected VT, got I4)
- 1 Unsafe.Read
- 12 raw-pointer dereferences
- 5 native static-address fallbacks
- 0 null-pointer dereferences reported by the checker

The constructor is an 8-byte native method with 3 ISIL instructions and one CIL instruction. ILSpy suppresses the explicit parameterless constructor when it is equivalent to an implicit default constructor in C#. A dedicated evidence-gated check was added: it only accepts this suppression if the nested type exists, no explicit constructor body is present, and the native recovery record exactly matches pointer 0x00A184CC, 8 bytes, 3 ISIL, 1 CIL, no NotImplemented, no stack-audit failure, and no analysis warnings.

The latest dependency workflow is rerunning this dedicated constructor check. Until it passes, the constructor's C# audit is marked as pending specialized verification rather than clean.

## 5. Why the combined DLL matters

Recovering the nested callback alone produced a DLL in which the parent method no longer referenced the nested closure type. ILSpy consequently omitted the unreferenced nested type from the decompiled C# output. The combined selector recovers the parent method, closure constructor and callback together so the compiler-generated type remains linked through the delegate creation. ILSpy is also invoked with --no-dead-code.

This fixed the source audit for <>m__0: the nested class and the actual callback body now appear in COW.COWGameEntry.decompiled.cs.

## 6. Remaining blockers

1. Resolve the 10 parent-method raw pointers and 5 native static fallbacks.
2. Resolve the callback's 12 raw pointers, 5 native static fallbacks and VT/I4 mismatch.
3. Verify the GameStartup singleton/static references and confirm the resolved object is correct at runtime.
4. Preserve the captured Scene semantics and verify SceneManager.UnloadSceneAsync in Unity 2018.4.11f1.
5. Only after those steps consider merging a clean source fragment into the Unity project and wiring it to the actual scene/prefab hierarchy.

**No Unity Assets were modified.** No Unity Editor compile, Play Mode, APK, Garena login or online Clash Squad test is claimed.


## 7. Callback dependency mapping — GameStartup / SceneManager

The metadata probe workflow [51967897449](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51967897449) resolved the exact callback targets:

- COW.GameStartup, token 0x0200279A, HasCctor=true.
- Static field GameStartup.instance: type COW.GameStartup, offset +0.
- GameStartup.CloseLauncher(): instance System.Void, VA 0x010E9300, token 0x0600DC1F.
- UnityEngine.SceneManagement.SceneManager.UnloadSceneAsync(Scene): static AsyncOperation, VA 0x029E6598, token 0x060009A2.
- Other overloads were separately enumerated: UnloadSceneAsync(string) at 0x029E6564 and UnloadSceneAsync(string, UnloadSceneOptions) at 0x029E65BC. The callback uses the Scene overload.

The checked-in managed reconstruction at Assets/Scripts/COW/GameStartup.cs contains this implementation:

```csharp
public void CloseLauncher()
{
    if (m_LaucherController == null)
        return;

    m_LaucherController.Close();
    m_LaucherController = null;
}
```

This source body is a plausible match to the named native method and the field metadata identifies m_LaucherController at offset +52. The original method body has now been added to the targeted dependency recovery workflow using selector COW.GameStartup::CloseLauncher; its CIL/C# audit result is pending. Do not treat the managed reconstruction as natively confirmed until that recovered body is compared.


## 8. Scene value-type layout and callback stack note

The later metadata probe [51968704058](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51968704058) confirms UnityEngine.SceneManagement.Scene is a value type with native size 4 bytes. Its only instance field is m_Handle (System.Int32) at offset 0. It also confirms SceneManager.UnloadSceneAsync(Scene) is a static overload returning AsyncOperation at VA 0x029E6598; the string overload is a different method at 0x029E6564.

The callback CIL audit annotation `Expected VT, but got I4` may be related to Scene's 4-byte integer-handle representation, but this is not sufficient proof that the CIL stack category is safe. The callback remains BLOCKED until the actual CIL evaluation-stack type and native argument passing are reconciled; the source gate is not relaxed.


## 9. GameStartup.CloseLauncher and inherited UI close dependency

Metadata probe workflow [51969242170](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51969242170) verified:

- COW.GameStartup has metadata token 0x0200279A and HasCctor=true.
- GameStartup.instance is a static COW.GameStartup field at offset +0.
- GameStartup.m_LaucherController is an instance COW.UILauncherController field at offset +52.
- GameStartup.CloseLauncher() is an instance System.Void method at 0x010E9300, token 0x0600DC1F.
- COW.UILauncherController has token 0x0200279F and its metadata base type is GCommon.UIBaseController. It does not declare its own Close method.
- GCommon.UIBaseController.Close() is the inherited instance System.Void method at 0x01E815E0, token 0x0600FF14.

The independent C# body for GameStartup.CloseLauncher is straightforward: return if m_LaucherController is null; otherwise call m_LaucherController.Close(), then set the field to null. Its source-quality report is BLOCKED only by 8 raw pointer expressions and 4 native static fallbacks (no Unsafe.Read, no null-pointer dereference, and no stack-category mismatch). Thus its managed semantics are clear, but its raw address dependencies are not yet source-audit-clean.

Metadata confirms COW.UILauncherController (token 0x0200279F) derives from GCommon.UIBaseController. UILauncherController has no declared Close override; the inherited GCommon.UIBaseController.Close() is an instance System.Void method at 0x01E815E0, token 0x0600FF14. The callback dependency workflow now recovers this inherited Close method separately to compare its native body against the current managed base-controller implementation.


The standalone COW.GameStartup.CloseLauncher recovery (0x010E9300, token 0x0600DC1F) generated CIL and decompiled C#. Its source body confirms null-check → inherited Close() → clear m_LaucherController. The separate C# source screen remains BLOCKED only by 8 raw pointer dereferences and 4 native static fallbacks; it has no stack-category mismatch, Unsafe.Read, or null-pointer dereference. The current Assets managed body follows the same high-level sequence, but native base Close behavior must still be inspected.


## 10. Inherited UIBaseController.Close recovery

The follow-up dependency workflow [51969794648](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51969794648) recovered the inherited GCommon.UIBaseController.Close() body from its exact native method:

- Native VA: 0x01E815E0.
- Metadata token: 0x0600FF14.
- Native size: 1,220 bytes.
- ISIL: 575 instructions.
- CIL: 693 instructions.
- Status: Generated; NotImplemented=0; CIL stack audit passed; no analysis warnings.

The decompiled control flow indicates that Close() is idempotent (returns if IsClosed), removes a root controller from UIBaseScene when applicable, detaches itself from its parent controller, recursively closes child controllers, calls OnUIClose(), detaches its GameObject transform from its parent, sets IsClosed=true, calls OnUIDestory() and OnUIDestroy(), then destroys the GameObject.

The independent source audit remains BLOCKED:
- 1 evaluation-stack category mismatch (Expected Obj, got I4).
- 5 Unsafe.Read calls.
- 51 raw-pointer dereferences.
- 13 native static fallbacks.
- 0 null-pointer dereferences.

The combined dependency artifact is run 51969794648, artifact 17920138684, SHA-256 62ee51bbd6a9d109bd7113d23e0e550a30846a422a323c149a0f00814a63199c. No Unity source file was created or replaced for UIBaseController. The base close behavior is now semantically mapped but is NOT safe to integrate from generated C#.


## 11. Close() list dependencies and empty lifecycle hooks

The additional UI lifecycle recovery workflow [51971163914](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51971163914) recovered five dependencies:

| Method | VA | Native bytes | ISIL / CIL | C# audit |
|---|---:|---:|---:|---|
| UIBaseController.RemoveChild | 0x01E81B18 | 116 | 54 / 51 | BLOCKED |
| UIBaseController.OnUIClose | 0x01E82294 | 4 | 1 / 1 | CLEAR_STATIC_SCREEN |
| UIBaseController.OnUIDestory | 0x01E82298 | 4 | 1 / 1 | CLEAR_STATIC_SCREEN |
| UIBaseController.OnUIDestroy | 0x01E8229C | 4 | 1 / 1 | CLEAR_STATIC_SCREEN |
| UIBaseScene.RemoveRootController | 0x01E81AA4 | 116 | 54 / 51 | BLOCKED |

All five native bodies generated with zero NotImplemented, no analysis warnings and a passing CIL stack audit. Metadata confirms m_ChildControllers is List<UIBaseController> at offset +20 and m_RootControllers is List<UIBaseController> at offset +8. The two removal bodies implement List.Remove(controller), but their C# audits remain blocked by one emitted null-pointer marker, four raw pointers and three static fallbacks apiece.

The base implementations of OnUIClose, OnUIDestory (original spelling), and OnUIDestroy are empty method bodies. The three emitted C# method-scoped audits are CLEAR_STATIC_SCREEN. The UILauncherController metadata has no overrides with these names, so its Close() path invokes the empty base hooks.

This clarifies the parent Close order: unregister root controller; remove from parent list; repeatedly clear each child's ParentController, remove the first child from the list, and recursively Close() it; invoke OnUIClose; unparent the GameObject transform; set IsClosed; invoke OnUIDestory and OnUIDestroy; then UnityEngine.Object.Destroy(gameObject).

Detailed report: [UIBaseController.Close.dependencies.md](UIBaseController.Close.dependencies.md). The combined C# quality workflow remained BLOCKED with 11 reports after three base lifecycle hooks passed; this is expected and does not mean native CIL recovery failed. No Unity Assets were modified.
