# Clash Squad First Map Method Audit — 2026-12-24

Workflow:
- [FFNOVA Clash Squad Essential Methods — run 51533415726](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51533415726)
- Job: `cs_first_map`
- Artifact: `ffnova-cs-first-map-1-62-2`
- Artifact ID: `17746693668`
- MC2IL pin: `e3a836b6664c80fd050de7f7470db410acdc523b`

## Execution result

- Process exit code: 0.
- Generated CIL bodies: 1 / 1.
- Empty/unavailable bodies: 0.
- Analysis/codegen failures: 0.
- One C# file emitted: `COW/RoomCreateRuleDataManager.cs` (10,656 bytes).

## Selector
`COW.RoomCreateRuleDataManager::GetFirstMapConfig`

## Quality gate — FAIL

The output is heavily degraded:
- Parameter is emitted as `TypedReference` rather than a verified room-type enum/value.
- Dictionary key is emitted as `TypedReference`.
- Dictionary lookup and return path use `0f` placeholders.
- A dictionary value is incorrectly treated as `float` before a cast to `List<TypedReference>`.
- A raw `*(uint*)null` placeholder appears in the body.
- CIL diagnostics include `Expected VT, but got I4`, `Expected Obj, but got F4`, and `Expected VT, but got F4`.
- The class-level `MapConfigInfo` layout is also degraded (`TypedReference[]` fields and an implausible struct size).

## Interpretation

The method body was extracted and emitted, but its key, dictionary value type, and return semantics were not reconstructed. It cannot safely determine or return the first Clash Squad map configuration. Do not integrate it into Unity or hard-code the returned map ID from this export.

Next recovery should improve type/operand propagation for the function-pointer / generic-reference path, then rerun this single selector and verify that the actual room-type key and map-config list element type are restored.
