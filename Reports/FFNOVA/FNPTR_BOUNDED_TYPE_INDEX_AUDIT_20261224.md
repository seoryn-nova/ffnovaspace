# FNPTR Bounded Type-Index Probe — 2026-12-24

Workflow:
- [FFNOVA FNPTR Bounded Type-Index Probe — run 51536316772](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51536316772)
- Artifact: `ffnova-fnptr-bounded-type-index-probe`
- Artifact ID: `17747818630`
- Instrumented MC2IL source commit: `3077c7862bd5d93a990b9783252f3a986dbed7c3`
- Process exit code: 0.
- Generated CIL bodies: 8 / 8; empty/unavailable 0; analysis/codegen failures 0.

## Confirmed raw values

The repeated FNPTR datapoint:
`0x1F1F1F0C`

Conditional XOR key:
`0x1F1F1F1F`

Decoded value:
`0x00000013` = decimal 19.

The diagnostic bounds-checks this value against `Binary.NumTypes`, then inspects `AllTypes[19]`. It does **not** dereference the raw untrusted value as a native pointer.

Observed entry:
- Type tag: `0x15` = `IL2CPP_TYPE_GENERICINST`.
- Datapoint: `0x03F770F4`.
- Byref: 0.

This proves that, for the observed FFNOVA ARMv7 metadata 24.1 FNPTR values, the raw datapoint decodes to an index in the loaded IL2CPP type table, and the indexed record is a generic-instance type. It does not yet prove which generic type definition or generic arguments represent the function-pointer signature.

The record was observed repeatedly across the selected NetworkMessageDispatcher methods. The many repeated lines are one recurring type-reference pattern, not separate distinct types.

## Important correction to the earlier FNPTR assumption

Mapping FNPTR directly to `System.IntPtr` preserves a native-pointer-like evaluation category and measurably reduced some bad placeholders in emitted source, but this probe demonstrates additional encoded type metadata is available at the decoded index. Therefore the IntPtr mapping must remain a conservative fallback, not the final semantic reconstruction.

## Next probe

The next diagnostic resolves `AllTypes[19].GetGenericClass()` and logs only non-recursive raw fields:
- generic type definition namespace/name/token;
- raw type definition index;
- field and method counts;
- class-instantiation and method-instantiation argument counts.

No `ToString()` or recursive type formatter is used, because that caused a StackOverflow in the first diagnostic attempt.
