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
    (0x04056094, "COWGameEntry::EnterFrontEndGame class-init PIC indirection"),
    (0x040560EC, "PIC indirection used by class-init lazy helper"),
    (0x0404C3D8, "source TypeInfo indirection before the +1608 static read"),
    (0x0405606C, "TypeInfo indirection before the +1608 read guard"),
    (0x04055D6C, "destination TypeInfo indirection before the +8 static write"),
]
HELPER = 0x00775150
HELPER_LENGTH = 0x414  # .ARM.exidx next function start is 0x00775564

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
            row["dereference"] = {
                "address": f"0x{value:08X}", "state": second_state,
                "segment": second_seg["index"] if second_seg else None,
                "word": f"0x{second:08X}" if second is not None else None}
            if second:
                sf, sf_state, sf_seg = elf.u32(second + 92)
                row["possible_class_static_fields"] = {
                    "address": f"0x{second + 92:08X}", "state": sf_state,
                    "segment": sf_seg["index"] if sf_seg else None,
                    "pointer": f"0x{sf:08X}" if sf is not None else None}
        report["cells"].append(row)
    helper, state, seg = elf.read(HELPER, HELPER_LENGTH)
    report["helper"].update({"state": state,
                             "segment": seg["index"] if seg else None,
                             "raw_hex": helper.hex() if helper else None})
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if helper:
        a.output.with_name("class-init-helper.bin").write_bytes(helper)
    print(json.dumps(report, indent=2))

if __name__ == "__main__":
    main()
