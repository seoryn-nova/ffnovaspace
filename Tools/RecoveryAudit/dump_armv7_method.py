#!/usr/bin/env python3
"""Extract and disassemble exact ARMv7 IL2CPP method byte ranges from an ELF32 .so.

The input SHA-256 is checked by the workflow before this utility is run. This tool
also verifies ELF32 little-endian ARM, executable PT_LOAD coverage, and file bounds.
It emits raw bytes plus ARM-state and forced-Thumb disassemblies; the caller must
compare both because a method pointer alone does not always prove instruction mode.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import struct
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Tuple

PF_X = 0x1
PT_LOAD = 1
ELF_HEADER = struct.Struct("<16sHHIIIIIHHHHHH")
PROGRAM_HEADER = struct.Struct("<IIIIIIII")

TARGETS = {
    "COWGameEntry.Awake": {"address": 0x00A11110, "length": 4724},
    "COWGameEntry.Start": {"address": 0x00A16648, "length": 2176},
    "COWGameEntry.Restart": {"address": 0x00A183A4, "length": 296},
}


class ELFError(ValueError):
    pass


def parse_load_segments(data: bytes) -> List[Dict[str, int]]:
    if len(data) < ELF_HEADER.size:
        raise ELFError("ELF file is shorter than the ELF32 header.")
    fields = ELF_HEADER.unpack_from(data, 0)
    ident = fields[0]
    if ident[:4] != b"\x7fELF":
        raise ELFError("Input is not an ELF file.")
    if ident[4] != 1:
        raise ELFError("Expected ELFCLASS32.")
    if ident[5] != 1:
        raise ELFError("Expected little-endian ELF data.")
    if fields[2] != 40:
        raise ELFError("Expected EM_ARM (40), got machine=%d." % fields[2])

    phoff = fields[5]
    phentsize = fields[9]
    phnum = fields[10]
    if phentsize < PROGRAM_HEADER.size:
        raise ELFError("ELF program-header entry is smaller than ELF32_Phdr.")
    if phoff + phentsize * phnum > len(data):
        raise ELFError("ELF program-header table extends beyond EOF.")

    segments = []
    for index in range(phnum):
        offset = phoff + index * phentsize
        p_type, p_offset, p_vaddr, _p_paddr, p_filesz, p_memsz, p_flags, p_align = (
            PROGRAM_HEADER.unpack_from(data, offset)
        )
        if p_type != PT_LOAD:
            continue
        if p_offset + p_filesz > len(data):
            raise ELFError("PT_LOAD segment %d extends beyond EOF." % index)
        segments.append({
            "index": index,
            "file_offset": p_offset,
            "virtual_address": p_vaddr,
            "file_size": p_filesz,
            "memory_size": p_memsz,
            "flags": p_flags,
            "alignment": p_align,
        })
    if not segments:
        raise ELFError("No PT_LOAD segments found.")
    return segments


def extract_method(data: bytes, segments: List[Dict[str, int]],
                   address: int, length: int) -> Tuple[bytes, Dict[str, int]]:
    if address < 0 or length <= 0:
        raise ELFError("Address must be non-negative and length must be positive.")
    end = address + length
    candidates = []
    for segment in segments:
        start_va = segment["virtual_address"]
        end_va = start_va + segment["file_size"]
        if (segment["flags"] & PF_X) and start_va <= address and end <= end_va:
            candidates.append(segment)
    if len(candidates) != 1:
        raise ELFError(
            "Expected exactly one executable PT_LOAD containing 0x%08X..0x%08X; found %d."
            % (address, end, len(candidates))
        )
    segment = candidates[0]
    file_offset = segment["file_offset"] + (address - segment["virtual_address"])
    raw = data[file_offset:file_offset + length]
    if len(raw) != length:
        raise ELFError("Short read while extracting method bytes.")
    mapping = dict(segment)
    mapping["method_file_offset"] = file_offset
    mapping["method_virtual_address"] = address
    mapping["method_length"] = length
    return raw, mapping


def safe_output_stem(name: str, max_length: int = 120) -> str:
    """Create a filesystem-safe artifact stem without losing method identity.

    IL2CPP selectors can be longer than a filesystem component limit. Keep
    short names readable; shorten long names deterministically with a SHA-256
    suffix so different overloads do not collapse onto the same filename.
    """
    if max_length < 24:
        raise ValueError("max_length must be at least 24 characters")
    stem = re.sub(r"[^A-Za-z0-9_.-]+", "_", name)
    if len(stem) <= max_length:
        return stem
    digest = hashlib.sha256(name.encode("utf-8")).hexdigest()[:16]
    prefix_length = max_length - len(digest) - 1
    prefix = stem[:prefix_length].rstrip("._-")
    return prefix + "-" + digest


def build_output_stems(specs: List[Tuple[str, int, int]], max_length: int = 120) -> List[str]:
    """Return one deterministic, collision-free filename stem per method range.

    Two distinct metadata methods can share the same display selector (for
    example, duplicate generic/context entries). Include address, length and
    occurrence in the digest only when sanitized display names collide.
    """
    base_counts: Dict[str, int] = {}
    for name, _address, _length in specs:
        base = safe_output_stem(name, max_length=max_length)
        base_counts[base] = base_counts.get(base, 0) + 1

    seen: Dict[str, int] = {}
    stems: List[str] = []
    for name, address, length in specs:
        base = safe_output_stem(name, max_length=max_length)
        occurrence = seen.get(base, 0)
        seen[base] = occurrence + 1
        if base_counts[base] == 1:
            stem = base
        else:
            identity = "%s\\0%08X\\0%d\\0%d" % (
                name, address, length, occurrence
            )
            digest = hashlib.sha256(identity.encode("utf-8")).hexdigest()[:16]
            suffix = "-" + digest
            prefix_length = max_length - len(suffix)
            prefix = base[:prefix_length].rstrip("._-")
            stem = prefix + suffix
        stems.append(stem)

    if len(set(stems)) != len(stems):
        raise ValueError("Could not create unique output stems for requested method ranges.")
    return stems


def run_objdump(objdump: str, raw_path: Path, address: int, thumb: bool) -> str:
    command = [
        objdump, "-D", "-b", "binary", "-m", "arm",
        "--adjust-vma=0x%08X" % address, "--show-raw-insn",
    ]
    if thumb:
        command.extend(["-M", "force-thumb"])
    command.append(str(raw_path))
    completed = subprocess.run(command, check=False, text=True,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if completed.returncode != 0:
        raise RuntimeError(
            "objdump failed (%d): %s\n%s"
            % (completed.returncode, " ".join(command), completed.stdout)
        )
    return completed.stdout


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--objdump", default="arm-linux-gnueabihf-objdump")
    parser.add_argument("--target", action="append", choices=sorted(TARGETS),
                        help="Known target to extract. Repeat for multiple targets.")
    parser.add_argument(
        "--range", dest="ranges", action="append", default=[],
        metavar="NAME:ADDRESS:LENGTH",
        help="Extract an arbitrary executable method range, e.g. GameEngine-LoadAndRun:0x01F639E8:1300. Repeat as needed.",
    )
    args = parser.parse_args()

    objdump = shutil.which(args.objdump)
    if not objdump:
        parser.error("ARM objdump not found: %s" % args.objdump)

    data = args.binary.read_bytes()
    binary_sha = hashlib.sha256(data).hexdigest()
    segments = parse_load_segments(data)
    selected = args.target or ([] if args.ranges else list(TARGETS))
    specs = []
    for target in selected:
        spec = TARGETS[target]
        specs.append((target, spec["address"], spec["length"]))
    for item in args.ranges:
        parts = item.split(":")
        if len(parts) != 3:
            parser.error("--range must be NAME:ADDRESS:LENGTH: %r" % item)
        name, address_text, length_text = parts
        if not name or not re.fullmatch(r"[A-Za-z0-9_.+<>-]+", name):
            parser.error("Invalid --range name: %r" % name)
        try:
            address = int(address_text, 0) & ~1
            length = int(length_text, 0)
        except ValueError:
            parser.error("Invalid --range address or length: %r" % item)
        specs.append((name, address, length))
    if not specs:
        parser.error("Specify at least one --target or --range.")

    args.output.mkdir(parents=True, exist_ok=True)

    report = {
        "binary": str(args.binary),
        "binary_size": len(data),
        "binary_sha256": binary_sha,
        "elf": {"class": 32, "endianness": "little", "machine": "ARM"},
        "objdump": objdump,
        "targets": [],
    }

    output_stems = build_output_stems(specs)
    for (target, address, length), stem in zip(specs, output_stems):
        raw, mapping = extract_method(
            data, segments, address, length
        )
        raw_path = args.output / (stem + ".bin")
        raw_path.write_bytes(raw)
        arm_text = run_objdump(objdump, raw_path, address, thumb=False)
        thumb_text = run_objdump(objdump, raw_path, address, thumb=True)
        (args.output / (stem + ".arm.asm")).write_text(arm_text, encoding="utf-8")
        (args.output / (stem + ".thumb.asm")).write_text(thumb_text, encoding="utf-8")
        (args.output / (stem + ".hex.txt")).write_text(
            raw.hex(" ") + "\n", encoding="ascii"
        )
        row = {
            "method": target,
            "address": "0x%08X" % address,
            "length": length,
            "method_sha256": hashlib.sha256(raw).hexdigest(),
            "mapping": mapping,
            "files": {
                "raw": raw_path.name,
                "arm": stem + ".arm.asm",
                "thumb": stem + ".thumb.asm",
                "hex": stem + ".hex.txt",
            },
        }
        report["targets"].append(row)
        print(json.dumps(row, indent=2))

    (args.output / "method-dump-manifest.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    print("PASS: extracted %d executable ARMv7 method ranges." % len(specs))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ELFError, OSError, RuntimeError) as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        raise SystemExit(2)
