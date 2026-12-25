# FFNOVA Config Payload Audit — 2026-12-24

## Source and extraction

- Source archive: `Assets/Resources/config.zip`
- Archive SHA-256: `45f8655d2e2147a0a6424eac0e51ecd8fbbc729adbb8728628e8e8664957a5f0`
- Archive size: 8,630,146 bytes
- GitHub Actions run: [51529309125](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51529309125) — success
- Payload artifact: `ffnova-config-table-payloads` (16,698,932 bytes; retained 14 days)

The audit/export produced:
- 719 data files in the manifest: 693 `.bytes`, 20 `.json`, 4 `.txt`, 2 `.asset`.
- 691 of 693 `.bytes` files match the 8-byte envelope: two little-endian uint32 values (declared payload length and padded length), followed by the padded payload.
- For each recognized envelope, the artifact contains both the exact raw file and the payload slice `raw[8 : 8 + declared_length]`; padding is not included in the payload view.
- A manifest records SHA-256 hashes, lengths, envelope validity and payload prefixes.

## Two files using a different structure — not corrupt

The following have identical SHA-256 and identical contents:
- `config/pvp_neoparadise/ScenePrefabTextureInfo.bytes`
- `config/pvp_neoparadise/ScenePrefabTextureInfoIOS.bytes`

SHA-256:
`7caafd911af7a04dd6f042ece232c76616e9dfe38b815761994af160067112fa`

Their first bytes are:
`01 00 C7 00 0E 00 0A 00 08 00 5F 4D 61 69 6E 54 65 78 0E 00 5F 4E 6F 72 6D 61 6C 53 70 65 63 4D 61 70 ...`

This is a different unwrapped binary structure with visible field-name strings such as `_MainTex`, `_NormalSpecMap`, `_Bump`, and `_Specular`. These files must be classified separately, not treated as damaged copies of the standard envelope.

## Payload observations

The stripped `.bytes` payloads are high-entropy binary data. Several repeated 8-byte prefixes cluster by table family. Examples from the sample set:
- `WeaponTable.bytes`: prefix `fa59e93825a3234a`
- `AttachmentTable.bytes`: prefix `fa59e93825a3234a`
- `GameVar.bytes`: prefix `3d415c21eb2474e3`
- `CSRank.bytes`: prefix `dbc8cd61893a433a`
- `RoomCreate_CSShop.bytes`: prefix `8ab3ebb5b6dc75ef`
- `ActiveSkill.bytes`: prefix `237b4468c91e541e`
- `AvatarSkill.bytes`: prefix `25b4063b1efaf799`
- `BuffData.bytes`: prefix `fa3677f7af1380f7`

These fingerprints suggest table families or distinct payload wrappers. They do not prove a specific cipher or key. Payload length modulo 8 and modulo 16 is distributed across all remainders, so the outer 8-byte envelope's padding must not be mistaken for proof that the inner ciphertext is TEA/AES block-aligned.

## Next decoding work

Recover and inspect the actual functions that open these bytes:
- `GCommon.AES::Decrypt`
- `GCommon.AES::DecryptText`
- `GCommon.ResDecryption::CreateDecryptor`
- `GCommon.ResDecryption::Decryption`
- `GCommon.ConfigDataManager::InitCsvDecryptionCache`
- `GCommon.ConfigDataManager::LoadCsvText`
- `GCommon.ConfigDataManager::ParseCSV`
- `GCommon.ConfigDataManager::ReleaseCsvDecryptionCache`

The current payload artifact is a structural extraction only. No decryption, CSV schema reconstruction, or row parsing has yet been claimed.
