# FFNOVA 1.62.2 — Battle Flag Lookup Recovery Audit

Date: 2026-12-24
Workflow: [FFNOVA Clash Squad Essential Methods](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51533415726)
Job: `cs_battle_flag_lookup`
Artifact: [17748135653](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51533415726/artifacts/17748135653)

## Execution
- Process exit code: 0.
- Generated CIL bodies: 1 / 1.
- Empty/unavailable bodies: 0.
- Analysis/codegen failures: 0.
- File: `COW/CSSharedItemDataManager.cs` (8,208 bytes).

## Useful structural evidence
- `ItemType.BattleFlag = 14`.
- The class declares `m_dictIdToBattleFlagConfigData` as a dictionary from the item identifier to `UIWrapContentExtend`; MC2IL incorrectly emits the key as `TypedReference`.
- The sibling dictionary `m_dictLinkIdToBattleFlagConfigData` also exists but the separate `FindBattleFlagConfigDataByLinkID` body was not included in this artifact.
- The getter `FindBattleFlagConfigDataByID` has one selected body emitted, but its signature/operand recovery is corrupt.

## Quality gate — FAIL
The emitted method:
- accepts `TypedReference id` instead of the original scalar identifier type;
- reads static fields through literal addresses based at zero;
- creates an `object result = 0` placeholder;
- treats dictionary key as `TypedReference`;
- calls `TryGetValue(0f, ref *(float*)id)`, substituting a float zero for the real key;
- includes `uint num2 = *(uint*)null`;
- returns a cast from the placeholder result rather than the retrieved value.

Do not import the method or infer a usable battle flag lookup key from this output. The enum value and field names/types are structural evidence only. Recover the dictionary population method and exact ID field type before reconstructing this lookup.
