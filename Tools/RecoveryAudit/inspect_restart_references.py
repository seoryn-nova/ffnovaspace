#!/usr/bin/env python3
"""Inspect COWGameEntry class-init PIC/GOT cells and helper bytes in Free Fire 1.62.2."""
from __future__ import annotations
import argparse, hashlib, json, struct
from pathlib import Path

EHDR = struct.Struct("<16sHHIIIIIHHHHHH")
PHDR = struct.Struct("<IIIIIIII")
PT_LOAD = 1
CELLS = [
    (0x04134C58, "COWGameEntry::Awake class-init byte flag"),
    (0x04055D30, "COWGameEntry::Awake class-init PIC indirection"),
    (0x04134C60, "COWGameEntry::Restart class-init byte flag"),
    (0x040560E8, "COWGameEntry::Restart initial runtime helper PIC indirection"),
    (0x04134C61, "COWGameEntry::EnterFrontEndGame class-init byte flag"),
    (0x0413711A, "COW.RoomCreateRuleDataManager::GetFirstMapConfig class-init byte flag"),
    (0x04056094, "COWGameEntry::EnterFrontEndGame class-init PIC indirection"),
    (0x040560EC, "PIC indirection used by class-init lazy helper"),
    (0x0404C3D8, "source TypeInfo indirection before the +1608 static read"),
    (0x0405606C, "TypeInfo indirection before the +1608 read guard"),
    (0x04055D6C, "destination TypeInfo indirection before the +8 static write"),
]
HELPER = 0x00775150
HELPER_LENGTH = 0x414  # .ARM.exidx next function start is 0x00775564
RUNTIME_TYPE_LOOKUP_HELPER = 0x00765D00
RUNTIME_TYPE_LOOKUP_HELPER_LENGTH = 0x150  # next .ARM.exidx function entry at 0x00765E50
RUNTIME_CLASS_INIT_HELPER = 0x00765E50
RUNTIME_CLASS_INIT_HELPER_LENGTH = 0x7C  # next .ARM.exidx function entry at 0x00765ECC
METADATA_RUNTIME_SUPPORT = 0x007C19D4
METADATA_RUNTIME_SUPPORT_LENGTH = 0xA0  # includes target helper at 0x007C1A34

class Elf32Arm:
    def __init__(self, path: Path):
        self.data = path.read_bytes()
        f = EHDR.unpack_from(self.data)
        if f[0][:4] != b"\x7fELF" or f[0][4] != 1 or f[0][5] != 1 or f[2] != 40:
            raise ValueError("Expected ELF32 little-endian EM_ARM")
        phoff, entsize, count = f[5], f[9], f[10]
        self.segments = []
        for i in range(count):
            p = PHDR.unpack_from(self.data, phoff + i * entsize)
            if p[0] == PT_LOAD:
                self.segments.append({"index": i, "offset": p[1], "va": p[2],
                                      "filesz": p[4], "memsz": p[5], "flags": p[6]})
    def locate(self, va):
        for s in self.segments:
            if s["va"] <= va < s["va"] + s["filesz"]:
                return s, s["offset"] + va - s["va"], "file-backed"
            if s["va"] + s["filesz"] <= va < s["va"] + s["memsz"]:
                return s, None, "memory-only (BSS/runtime allocation)"
        return None, None, "unmapped"
    def read(self, va, size=4):
        s, off, state = self.locate(va)
        if s is None or off is None or off + size > len(self.data):
            return None, state, s
        return self.data[off:off + size], state, s
    def u32(self, va):
        b, state, seg = self.read(va)
        return (struct.unpack("<I", b)[0] if b else None), state, seg

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--binary", required=True, type=Path)
    ap.add_argument("--output", required=True, type=Path)
    a = ap.parse_args()
    elf = Elf32Arm(a.binary)
    report = {"binary_size": len(elf.data),
              "sha256": hashlib.sha256(elf.data).hexdigest(),
              "segments": elf.segments, "cells": [],
              "helper": {"address": f"0x{HELPER:08X}", "requested_bytes": HELPER_LENGTH}}
    for va, label in CELLS:
        value, state, seg = elf.u32(va)
        row = {"address": f"0x{va:08X}", "label": label, "state": state,
               "segment": seg["index"] if seg else None,
               "word": f"0x{value:08X}" if value is not None else None}
        if value:
            second, second_state, second_seg = elf.u32(value)
            row["indirection_target"] = {
                "address": f"0x{value:08X}", "state": second_state,
                "segment": second_seg["index"] if second_seg else None,
                "word": f"0x{second:08X}" if second is not None else None,
                "interpretation": (
                    "small scalar/token/index; do not treat as a native pointer"
                    if second is not None and second < 0x100000
                    else "pointer-sized value; validate with the class-init helper before dereferencing"
                ) if second is not None else "unreadable"
            }
            # The generated native methods access Il2CppClass.static_fields at
            # class + 92 only AFTER the class-init helper has resolved the token.
            # The word read from the PIC target is a small token in this binary
            # (for example 0x1FFC / 0x2006), not an Il2CppClass pointer.
            row["class_static_fields"] = {
                "rule": "resolved_Il2CppClass + 92; not computable from the pre-init token",
                "pre_init_token": f"0x{second:08X}" if second is not None else None
            }
        report["cells"].append(row)
    helper, state, seg = elf.read(HELPER, HELPER_LENGTH)
    report["helper"].update({"state": state,
                             "segment": seg["index"] if seg else None,
                             "raw_hex": helper.hex() if helper else None})
    type_lookup_helper, lookup_state, lookup_seg = elf.read(
        RUNTIME_TYPE_LOOKUP_HELPER, RUNTIME_TYPE_LOOKUP_HELPER_LENGTH)
    report["runtime_type_lookup_helper"] = {
        "address": f"0x{RUNTIME_TYPE_LOOKUP_HELPER:08X}",
        "requested_bytes": RUNTIME_TYPE_LOOKUP_HELPER_LENGTH,
        "state": lookup_state,
        "segment": lookup_seg["index"] if lookup_seg else None,
        "raw_hex": type_lookup_helper.hex() if type_lookup_helper else None
    }
    metadata_support, support_state, support_seg = elf.read(
        METADATA_RUNTIME_SUPPORT, METADATA_RUNTIME_SUPPORT_LENGTH)
    report["metadata_runtime_support"] = {
        "address": f"0x{METADATA_RUNTIME_SUPPORT:08X}",
        "requested_bytes": METADATA_RUNTIME_SUPPORT_LENGTH,
        "state": support_state,
        "segment": support_seg["index"] if support_seg else None,
        "raw_hex": metadata_support.hex() if metadata_support else None
    }
    runtime_helper, runtime_state, runtime_seg = elf.read(
        RUNTIME_CLASS_INIT_HELPER, RUNTIME_CLASS_INIT_HELPER_LENGTH)
    report["runtime_class_init_helper"] = {
        "address": f"0x{RUNTIME_CLASS_INIT_HELPER:08X}",
        "requested_bytes": RUNTIME_CLASS_INIT_HELPER_LENGTH,
        "state": runtime_state,
        "segment": runtime_seg["index"] if runtime_seg else None,
        "raw_hex": runtime_helper.hex() if runtime_helper else None
    }
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if helper:
        a.output.with_name("class-init-helper.bin").write_bytes(helper)
    if runtime_helper:
        a.output.with_name("runtime-class-init-helper.bin").write_bytes(runtime_helper)
    if metadata_support:
        a.output.with_name("metadata-runtime-support.bin").write_bytes(metadata_support)
    if type_lookup_helper:
        a.output.with_name("runtime-type-lookup-helper.bin").write_bytes(type_lookup_helper)
    print(json.dumps(report, indent=2))

if __name__ == "__main__":
    main()
