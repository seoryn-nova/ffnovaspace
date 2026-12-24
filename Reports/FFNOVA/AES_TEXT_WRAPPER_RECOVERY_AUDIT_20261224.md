# AES Text Wrapper Recovery Audit — 2026-12-24

Source workflow:
- [FFNOVA Config Decryption Method Slices — run 51532935566](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51532935566)
- Job: `aes_decrypt_text`
- Artifact: `ffnova-config-decryption-aes_decrypt_text-1-62-2`
- Artifact ID: `17745638919`
- MC2IL: `e3a836b6664c80fd050de7f7470db410acdc523b`

## Execution

- One selected method: `GCommon.AES::DecryptText`
- Process exit code: 0.
- Generated CIL bodies: 1/1.
- Empty/unavailable bodies: 0.
- Analysis/codegen failures: 0.
- Output file: `CSharp/Assembly-CSharp/GCommon/AES.cs` (2,206 bytes).

## Confirmed behavior from the emitted body

1. Allocates a `List<byte>`.
2. Gets the encoded string's length.
3. Computes the largest even prefix length with `(length + (length >>> 31)) & -2`; for ordinary non-negative string lengths this rounds down to an even number.
4. Iterates over the string in steps of two characters.
5. Converts each pair with `byte.Parse(encoded.Substring(num4, 2), NumberStyles.HexNumber)`.
6. Appends each parsed byte.
7. Converts the list to a byte array and calls `AES.Decrypt(byteArray, option)`.

This is evidence for a hex-text wrapper only. It does not expose AES mode, key, IV, salt, KDF, or padding.

## Not recovered yet

- `AES.Decrypt(byte[], AESOption)` is not in this artifact and remains a separate running selector.
- `AESOption::.ctor` is being recovered separately; its nested class contains static `Password` and `Salt` fields.
- The resource-table loader takes a distinct path through `ResDecryption.Decryption(byte[], out byte[])` or an `ICryptoTransform` produced by `ResDecryption.CreateDecryptor`.
- Do not assume the `AES.DecryptText` path is used for binary config tables.

## Integration gate

The C# body contains IL mismatch annotations and null/stack placeholders around the collection allocation and return path. The control-flow outline above is useful evidence, but the emitted C# is not a production-ready implementation. Reimplement only after recovering and validating the called `AES.Decrypt` body and the `AESOption` constructor.
