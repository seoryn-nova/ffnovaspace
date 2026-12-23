# FFNOVA 1.62.2 — IL2CPP EXTRACTION REPORT

**Date:** 2026-12-09  
**Tool:** Il2CppDumper v6.7.46 (net7-win)  
**Input Binary:** `C:\FFNOVA\libil2cpp.so` (ARMv7 32-bit, 68,578,004 bytes, SHA256: A9E906FFC9076272F9A7B885FCCCB1C3F4CC83C6245A90B04A7DB6B3FBB96F35) — **CORRECTED: Binary is ARMv7, not ARM64**  
**Metadata:** `C:\FFNOVA\global-metadata.dat` (15,392,528 bytes, SHA256: 072B7CE38B12A6D6F5AFD6CCCA0CC7740C565EE3CF3172DB9FDB9C34571BFD69)  
**Unity Version:** 2018.4.11f1 (IL2CPP Version 24.1)

---

## EXTRACTION ATTEMPT 1 — Standard Mode

**Command:**
```bash
Il2CppDumper.exe libil2cpp.so global-metadata.dat output/
```

**Result:** FAILED

**Output:**
```
Initializing metadata...
Metadata Version: 24.1
Initializing il2cpp file...
Applying relocations...
WARNING: find .init_proc
ERROR: This file may be protected.
Il2Cpp Version: 24.1
Searching...
CodeRegistration : 3f76348
MetadataRegistration : 3f76380
System.IndexOutOfRangeException: Index was outside the bounds of the array.
   at Il2CppDumper.Il2Cpp.Init(UInt64 codeRegistration, UInt64 metadataRegistration)
   at Il2CppDumper.Il2Cpp.AutoPlusInit(UInt64 codeRegistration, UInt64 metadataRegistration)
   at Il2CppDumper.Elf.PlusSearch(Int32 methodCount, Int32 typeDefinitionsCount, Int32 imageCount)
   at Il2CppDumper.Program.Init(String il2cppPath, String metadataPath, Metadata& metadata, Il2Cpp& il2Cpp)
   at Il2CppDumper.Program.Main(String[] args)
```

**Analysis:**
- The binary is detected as IL2CPP Version 24.1 (matches Unity 2018.4)
- Metadata version 24.1 is recognized
- CodeRegistration and MetadataRegistration addresses are found (0x3F76348, 0x3F76380)
- **Critical Issue:** "This file may be protected" — the binary has anti-tamper/anti-dump protection
- The `IndexOutOfRangeException` occurs during `PlusSearch` when trying to locate method/type definitions
- The protection is likely implemented by `libanogs.so` (3.3 MB) and `libanort.so` (480 KB) — anti-cheat/obfuscation libraries present in the same directory

---

## PROTECTION ANALYSIS

### Suspected Protection Mechanisms

| Library | Size | Suspected Role |
|---------|------|----------------|
| `libanogs.so` | 3,311,704 bytes | Anti-cheat / integrity verification / runtime decryption |
| `libanort.so` | 480,472 bytes | Anti-reversing / obfuscation / control flow protection |

### Evidence of Protection

1. **Il2CppDumper explicitly warns:** "This file may be protected"
2. **CodeRegistration/MetadataRegistration found but unusable:** The addresses are located but the subsequent search fails
3. **Anti-cheat libraries present:** `libanogs.so` and `libanort.so` are known Free Fire protection modules
4. **No standard IL2CPP structures accessible:** The `PlusSearch` fails to enumerate type definitions

### Architecture Confirmation

The binary `libil2cpp.so` is confirmed as **ARMv7 (32-bit)** via ELF header analysis (ELFCLASS32, machine type 0x28). The extracted APK (`com.dts.freefireth`) contains only **armeabi-v7a (32-bit)** libraries. The `lib/armeabi-v7a/` directory is empty in the extracted form. The project root binary matches the APK architecture — both are 32-bit ARM.

---

## ALTERNATIVE EXTRACTION STRATEGIES

### Strategy 1: Ghidra Native Analysis (IN PROGRESS)
- Import `libil2cpp.so` into Ghidra as ARMv7 (32-bit) ELF
- Manually locate `CodeRegistration` and `MetadataRegistration` structures
- Extract type/method information from native code
- Generate Ghidra scripts for automated function recovery

**Status:** Import completed, auto-analysis partially done (68 MB binary, 481 MB database created, analysis timed out at 30 min). Ghidra correctly identified ARMv7 architecture.

### Strategy 2: Runtime Memory Dump
- Run the game on Android device/emulator
- Dump `libil2cpp.so` from process memory after decryption
- Use `Il2CppDumper` on the memory dump
- **Requirement:** Working Android environment, game execution capability

### Strategy 3: Il2CppInspector / Alternative Tools
- Try `Il2CppInspector` (supports some protected binaries)
- Try `il2cppdumper` with different versions
- **Status:** Not yet attempted

### Strategy 4: Leverage Existing C# Artifacts
- The `Assembly-CSharp.csproj` references 9,210 C# files
- These were likely generated from a previous successful dump
- **Problem:** The actual `.cs` files don't exist on disk (only 1/9210 found)
- **Action:** Check if dump output exists elsewhere or regenerate

---

## METADATA VERIFICATION

**global-metadata.dat Analysis:**
- Size: 15,392,528 bytes (15.4 MB)
- Version: 24.1 (confirmed by Il2CppDumper)
- Matches `libil2cpp.so` (same timestamp: 2021-06-03 20:56:34)
- SHA256: `072B7CE38B12A6D6F5AFD6CCCA0CC7740C565EE3CF3172DB9FDB9C34571BFD69`

The metadata appears valid and uncorrupted. The issue is solely with the native binary protection.

---

## NEXT STEPS

1. **Wait for Ghidra import/analysis to complete** — Then run scripts to extract:
   - `CodeRegistration` structure layout
   - `MetadataRegistration` structure layout
   - Type definition table
   - Method definition table
   - String literal table

2. **Create Ghidra scripts** for:
   - Automated function discovery
   - IL2CPP structure mapping
   - Cross-reference to metadata

3. **If Ghidra analysis succeeds:** Generate `dump.cs`, `DummyDll`, `il2cpp.h`, and JSON metadata

4. **If Ghidra analysis fails:** Pursue runtime memory dump strategy

5. **Document all findings** in `MASTER_NATIVE_FUNCTION_CATALOG.csv`

---

## ARTIFACTS TO PRODUCE

| Artifact | Status | Notes |
|----------|--------|-------|
| `dump.cs` | ❌ Failed | Binary protected |
| `DummyDll/` | ❌ Failed | Binary protected |
| `il2cpp.h` | ❌ Failed | Binary protected |
| `Ghidra scripts` | 🔄 In Progress | Ghidra import running |
| `Type catalog` | ❌ Pending | Requires successful dump |
| `Method catalog` | ❌ Pending | Requires successful dump |
| `Native function catalog` | 🔄 Pending | Requires Ghidra analysis |

---

**Report Status:** INCOMPLETE — Awaiting Ghidra analysis completion  
**Next Update:** After Ghidra headless analysis finishes