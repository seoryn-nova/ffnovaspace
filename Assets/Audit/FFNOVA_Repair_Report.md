# FFNOVA 1.62.2 - Interim repair report (static, NOT compiled)

Source log: Editor.log (Unity 2018.4.11f1, 3,229 `error CS`). No compiler, Unity or reference assemblies were available in the repair environment, so nothing below was build-tested.

## Errors in log by root cause
| Count | Code | Root cause | Status |
|---|---|---|---|
| 1941 | CS2001 | Unity's compile list names files that are NOT in the Ready zip (System/, UnityEngine/, Mono/, message/ old names, `[?..` mangled names). Stale import: log predates the Ready zip. | Not code; re-import cleanly (see below) |
| 638 | CS1644 | Project compiles as C# 4.0 (Scripting Runtime = .NET 3.5). Files use `=> default` / expression-bodied members (C# 6/7.1). | Project setting: Player > Other Settings > Scripting Runtime Version = .NET 4.x, Api Compatibility = .NET 4.x (gives C# 7.3) |
| 340 | CS0073 | Events dumped as `add;`/`remove;` | Fixed: 45 events -> field-like events |
| 124 | CS0102 | Compiler-generated backing field has same name as event | Fixed: 31 backing fields removed |
| 98 | CS0101 | Several obfuscated types dumped with the same name (`_`, `q`, `f`) in one namespace | Fixed: 35 types renamed `<name>_TD<TypeDefIndex>` (Audit/Duplicate_Type_Renames.csv) |
| 76 | CS1520 | Finalizers dumped as `_u007E_Name()` | Fixed: 19 -> `~Name()` |
| 4 | CS0531 | Interface property with bodies | Fixed (IIndexString) |
| 4 | CS0589 | Parser crash from bodiless events in interface (ISkeletonAnimation) | Fixed via event fix |
| 4 | CS0542 | Nested type named like outer (`_._`) | Expected resolved by rename; verify |

Files modified: 68 (list: Audit/Changed_Files.txt).

## Caveats
- Renamed `_`/`q`/`f` types: other files that referenced them by the identical name cannot be resolved by name; expect CS0246/CS0104 next round. The original names are not recoverable from the dump; the DLLs (dummy Assembly-CSharp.dll) may disambiguate by TypeDefIndex.
- Finalizers keep the placeholder `throw`; a throwing finalizer will crash on GC if ever run. Method bodies remain unrestored (see Audit/Missing_Method_Bodies.csv, 60,662 entries).
- Errors after the parse stage (CS0246, CS0234, CS0535 ...) are not visible yet because the compiler stopped at syntax errors. The error count after repair is unknown until recompiled.
- v2: CS1001 in `Gz}lno.cs: SingletonModule<COW.GamePlay.> had an unprintable type name; replaced by the type itself (CRTP pattern used by all SingletonModule subclasses).

# v3 - second round (from 14,324 unique errors in Editor.log, Unity 2018.4.11f1)
| Errors | Code | Cause | Action |
|---|---|---|---|
| 2010 + 21 | CS0433 / CS1704 | Engine/framework DLLs (mscorlib, System, System.Core, System.Xml, UnityEngine*.dll) were imported into the project, duplicating Unity's own | USER ACTION: remove them from Assets (see chat) |
| 7220 + 3396 | CS1729 / CS7036 | Il2CppInspector prints attributes without arguments (`[ProtoMember]`, `[AddComponentMenu]`, `[RequireComponent]`...). Arguments are not stored in IL2CPP metadata | 1,682 `[DebuggerBrowsable]` -> `(DebuggerBrowsableState.Never)` (standard for compiler-generated fields). 8,934 other attributes commented out (NOT invented); list with the member each applied to: Audit/Attributes_Missing_Arguments.csv. ProtoMember tag numbers are NOT recoverable here: network serialization needs them restored from the original binary |
| 657 | CS0501 | Compiler-generated/nested/generic methods had no body | 657 placeholders `throw NotImplementedException` (same convention as scaffold) |
| 578 -> 572 | CS0535 / CS0738 | The earlier identifier normalization had mangled explicit interface members (`IEnumerator_u003C_T_u003E__u002E_Current`) | Decoded back to `IEnumerator<T>.Current` etc. (578 lines); explicit property accessors given throw bodies |
| 138 | CS8051 / CS8080 | `{ set; }`-only / override auto-properties | throw bodies |
| 177 | CS0052 | `private struct _ArrayType_N` used by internal fields | made internal (25 types) |
| 25 | CS0579 / CS0122 | Duplicate / internal-only attributes | commented out |

## Not fixed yet (need info)
- CS0246 / CS0103 / CS0104 (~103): references to types dumped as `_`, `f`, `q`, `Y`... (duplicate obfuscated names). Which `_` is meant cannot be told from the name; needs TypeDefIndex-level info.
- CS0538 / CS0234 `COW.GamePlay.ILevelMusicBeat` does not exist in the dump (LevelPartyMusicBeatZone).
- CS0115 (8): overrides whose obfuscated name differs from the base member.
- CS0540 JsonData / CS0737 MetaType: likely side effects of the duplicate-assembly errors; re-check after removing the DLLs. Do not compile ProtoBuf source together with protobuf-net.dll.
- CS0426 `Application.AdvertisingIdentifierCallback` and similar: the game may use a different Unity version than 2018.4.11f1.

# v4 - third round (Editor.log: 14,324 -> 1,185 unique errors)
Remaining by cause and action:
- CS1729/CS7036 (965): `[DefaultValue]`, `[Browsable]`, `[GeneratedCode]` without arguments -> commented out (Audit/Attributes_Missing_Arguments.csv).
- CS0433 (31) Task/Tuple: Unity.Tasks.dll and Unity.Compat.dll redefine System types -> USER ACTION (remove them from Assets, or keep only if Firebase DLLs require them).
- CS1704 (21): UnityEngine*.dll still present in Assets -> USER ACTION (delete all of them; Unity supplies its own). CS0426 for Application.AdvertisingIdentifierCallback / ParticleSystem.MinMaxCurve are expected to disappear with it.
- Type names dumped identically: `f` (36 sites), `q` (4), `Y` (3) resolved by usage (Audit/Inferred_Type_Mappings.csv - inferred, please review); `_` as base class of g__kUkD and v_ms_ resolved by override coverage. Missing explicit interfaces IAttackableEntity/ILevelMusicBeat mapped to the only obfuscated interface in the class base list (u0081_oGdwC, R_T__Rw).
- STILL UNRESOLVED (~52): references to `_` as field/parameter/return types and Vehicle's base `_` - see Audit/Unresolved_Type_References.csv. The name does not identify the type, and method bodies are not available to infer from.

# v5 - Editor.log 3733bee7: 131 unique errors left
- CS1704 (21) + CS0426 (3): UnityEngine*.dll still in Assets/Plugins (log: "Assembly 'Assets/Plugins/UnityEngine.*.dll' will not be loaded") -> delete from Plugins.
- CS0539 (9): explicit interface members renamed to the interface member with identical signature (AttackableEntity.gameObject -> _u007C_YJAnla, LevelObjectSpawnedAttackable, 3 members of LevelPartyMusicBeatZone). 4 members of LevelPartyMusicBeatZone have no signature match and remain.
- CS0535 (36): interface members the dump never shows an implementation for (e.g. u0081_oGdwC.eInUyBA/eDPRdo]) - not invented; needs the implementing member from the original binary.
- CS0115 (4) and CS0246 `_` (58): depend on resolving the duplicate `_` types (Audit/Unresolved_Type_References.csv).
