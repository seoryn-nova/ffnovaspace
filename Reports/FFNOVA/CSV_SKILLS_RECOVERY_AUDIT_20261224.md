# FFNOVA Critical CSV and Skill Recovery Audit — 2026-12-24

MC2IL pin: `e3a836b6664c80fd050de7f7470db410acdc523b`
Workflow: [FFNOVA Fast Critical Logic Recovery — run 51529827410](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51529827410)

## CSV loader group

Artifact:
- Name: `ffnova-fast-csv_loader-1-62-2`
- ID: `17744353329`
- Local artifact: `ffnova-csv_loader.zip`
- Process exit code: 0
- CIL generation: 9 / 9; empty/unavailable: 0; analysis/codegen failures: 0
- Exported C# file: `GCommon/ConfigDataManager.cs` (35,268 bytes)

Confirmed flow from `LoadCsvText`:
1. Retrieves a Unity `TextAsset` and reads its `bytes`.
2. One branch calls `ResDecryption.Decryption(bytes, out decryptionBytes)`.
3. Another branch caches an `ICryptoTransform` from `ResDecryption.CreateDecryptor(out blockSize)`.
4. The cached branch calls `ResDecryption.Decryption(decryptor, blockSize, fileBytes, ref sharedBuffer)`.
5. The resulting byte buffer is wrapped in `MemoryStream`, resized to the returned byte count, then consumed through `StreamReader(..., Encoding.UTF8)`.

Observed private fields/constants:
- `DecryptionBufferSize = 2,662,400`
- `m_DecryptionBuffer : byte[]`
- `m_DecryptorBlockSize : int`
- `m_Decryptor : ICryptoTransform`

Method quality:
- `ReleaseCsvDecryptionCache` appears to clear cached transform/buffer fields at offsets 32 and 24.
- `LoadCsvText` has an identifiable high-level control-flow and API call sequence, but contains numerous object/integer/reference type mismatch comments and null/zero placeholders. It is not production-safe.
- `InitCsvDecryptionCache` is substantially degraded.
- `ParseCSV` overloads use `CsvReader` and field headers in the emitted source, but generic object construction, enumerator values and dictionaries contain invalid placeholders/type mismatches. Not safe to integrate.
- Most non-selected methods in the generated file are intentional `NotSupportedException("Method body excluded by --recover-only.")` stubs.

## Skills runtime group

Artifact:
- Name: `ffnova-fast-skills_runtime-1-62-2`
- ID: `17744084625`
- Local artifact: `ffnova-skills_runtime.zip`
- Process exit code: 0
- CIL generation: 5 / 5; empty/unavailable: 0; analysis/codegen failures: 0
- Exported C# file: `COW/GamePlay/ActSkillManager.cs` (7,221 bytes)

Method quality:
- `FinishSkill` recovered cleanly as a call to `OnSkillFinished()`.
- `UpdateSkill` preserves a branch involving `m_columns`, the current skill index and `OnSkillFinished()`, but its signature and some control flow are generic/partial.
- `InitSkill`, `TryToCastSkillByIndex`, and `CheckSkillCanCast` contain invalid identifiers, null pointer placeholders, and object/integer/float mismatches. Not safe to integrate.
- Non-selected methods remain intentional recovery stubs.

## Key conclusion

The CIL generator is producing bodies for these small groups and CSharp export is no longer crashing on the oversized reference DLLs. However, **successful CIL generation is not the same as semantically correct source**. CSV decryption is now traceable to two concrete `ResDecryption` overload paths; the actual `AES/ResDecryption` method implementations remain the next critical target.

Do not implement a speculative decoder from payload entropy or buffer sizes. Wait for the dedicated `config_decrypt` method group and audit those bodies against the byte archive before decrypting tables.
