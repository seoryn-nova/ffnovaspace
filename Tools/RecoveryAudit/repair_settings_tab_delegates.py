#!/usr/bin/env python3
"""Repair only the seven verified delegate-construction expressions in UI settings OnUIInit.

The rewrite is gated by the exact original ARMv7 method size/hash, seven native
delegate-allocation call sites, their delegate field stores, and the matching
raw-IL/C# shape. It never edits any other method or generic pointer expression.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

METHOD_BASE = 0x00B44E44
METHOD_SIZE = 4088
EXPECTED_SETTINGS_ONUIINIT_SHA256 = "90f3ccc72f54407e10740f2c839b3b62314b3981a68d2004486708638595245e"
DELEGATE_ALLOCATOR = 0x0079DE20
DELEGATE_ALLOCATOR_CALL_OFFSETS = (0x158, 0x1F0, 0x288, 0x320, 0x3B8, 0x450, 0x4E8)
DELEGATE_RECEIVER_REGISTERS = (4, 7, 7, 7, 7, 7, 7)
EXPECTED_ENUM_VALUES = (0, 1, 2, 3, 4, 5, 9)


class RepairError(ValueError):
    pass


def arm_bl_target(code: bytes, offset: int, base: int = METHOD_BASE) -> int:
    if offset < 0 or offset + 4 > len(code):
        raise RepairError("ARM BL offset is outside the native method.")
    word = int.from_bytes(code[offset:offset + 4], "little")
    if (word & 0x0F000000) != 0x0B000000:
        raise RepairError("Expected an ARM-state BL at offset 0x%X." % offset)
    immediate = word & 0x00FFFFFF
    if immediate & 0x00800000:
        immediate -= 0x01000000
    return (base + offset + 8 + (immediate << 2)) & 0xFFFFFFFF


def arm_bl_word(source_address: int, target_address: int) -> bytes:
    displacement = target_address - (source_address + 8)
    if displacement & 3:
        raise RepairError("ARM BL target must be word aligned.")
    immediate = displacement >> 2
    if not -(1 << 23) <= immediate < (1 << 23):
        raise RepairError("ARM BL target is outside the signed 24-bit range.")
    return (0xEB000000 | (immediate & 0x00FFFFFF)).to_bytes(4, "little")


def _expected_instruction_words() -> dict[int, int]:
    expected: dict[int, int] = {}
    for index, call_offset in enumerate(DELEGATE_ALLOCATOR_CALL_OFFSETS):
        receiver = DELEGATE_RECEIVER_REGISTERS[index]
        expected[call_offset] = int.from_bytes(
            arm_bl_word(METHOD_BASE + call_offset, DELEGATE_ALLOCATOR), "little"
        )
        # The returned Delegate object is immediately retained in r4 (first
        # tab) or r7 (remaining six tabs). The stores initialize method_ptr,
        # target, and MethodInfo in the original Il2CppDelegate layout.
        expected[call_offset + 4] = 0xE1A00000 | (receiver << 12)  # mov receiver, r0
        expected[call_offset + 0x20] = 0xE5802008 | (receiver << 16)  # str r2,[receiver,#8]
        expected[call_offset + 0x24] = 0xE5808010 | (receiver << 16)  # str r8,[receiver,#0x10]
        expected[call_offset + 0x28] = 0xE5800014 | (receiver << 16)  # str r0,[receiver,#0x14]
        # The following object allocation and constructor receive the delegate
        # in r3; this anchors the proven field writes to the tab-button path.
        expected[call_offset + 0x30] = int.from_bytes(
            arm_bl_word(METHOD_BASE + call_offset + 0x30, DELEGATE_ALLOCATOR), "little"
        )
        expected[call_offset + 0x44] = int.from_bytes(
            arm_bl_word(METHOD_BASE + call_offset + 0x44, 0x00B45E50), "little"
        )
        expected[call_offset + 0x6C] = int.from_bytes(
            arm_bl_word(METHOD_BASE + call_offset + 0x6C, 0x00BBE238), "little"
        )
    return expected


EXPECTED_INSTRUCTIONS = _expected_instruction_words()

CSHARP_DELEGATE_BLOCK = re.compile(
    r"(?m)^(?P<indent>[ \t]*)UISettingTabButton\.ClickCallback (?P<callback>[A-Za-z_]\w*) = null;\r?\n"
    r"(?P=indent)IntPtr (?P<pointer>[A-Za-z_]\w*) = \(IntPtr\)\(void\*\)\(uint\)\(long\)\(\*\(IntPtr\*\)null\);\r?\n"
    r"(?P=indent)\(\(Delegate\)(?P=callback)\)\.method_ptr = \(IntPtr\)\(void\*\)\(uint\)\(long\)(?P=pointer);\r?\n"
    r"(?P=indent)\(\(Delegate\)(?P=callback)\)\.m_target = this;\r?\n"
    r"(?P=indent)\(\(Delegate\)(?P=callback)\)\.method = \(IntPtr\)\(void\*\)\(uint\)__ldftn\(UISettingController\.OnTopTabClick\);"
)


def validate_native_method(native_code: bytes, expected_sha256: str) -> dict:
    if len(native_code) != METHOD_SIZE:
        raise RepairError("UISettingController.OnUIInit must be exactly %d bytes." % METHOD_SIZE)
    digest = hashlib.sha256(native_code).hexdigest()
    if digest.lower() != expected_sha256.lower():
        raise RepairError("Original OnUIInit ARMv7 method SHA-256 does not match the pinned value.")
    checked = []
    for offset, word in sorted(EXPECTED_INSTRUCTIONS.items()):
        actual = int.from_bytes(native_code[offset:offset + 4], "little")
        if actual != word:
            raise RepairError(
                "Native instruction mismatch at 0x%08X: expected %08X, got %08X."
                % (METHOD_BASE + offset, word, actual)
            )
        checked.append("0x%08X" % (METHOD_BASE + offset))
    for call_offset in DELEGATE_ALLOCATOR_CALL_OFFSETS:
        target = arm_bl_target(native_code, call_offset)
        if target != DELEGATE_ALLOCATOR:
            raise RepairError("Delegate allocation at 0x%08X targets 0x%08X." %
                              (METHOD_BASE + call_offset, target))
    return {
        "native_method": "COW.UISettingController::OnUIInit",
        "native_address": "0x%08X" % METHOD_BASE,
        "native_size": len(native_code),
        "native_sha256": digest,
        "verified_delegate_allocations": len(DELEGATE_ALLOCATOR_CALL_OFFSETS),
        "verified_field_stores": 3 * len(DELEGATE_ALLOCATOR_CALL_OFFSETS),
        "verified_instructions": len(checked),
        "delegate_allocator": "0x%08X" % DELEGATE_ALLOCATOR,
        "delegate_button_enum_values": list(EXPECTED_ENUM_VALUES),
        "instruction_addresses": checked,
    }


def validate_raw_il(raw_il: str) -> dict:
    expected_method = (
        "ldftn instance void COW.UISettingController::OnTopTabClick"
        "(valuetype COW.SettingPageType)"
    )
    counts = {
        "ldftn_OnTopTabClick": raw_il.count(expected_method),
        "delegate_method_ptr_stores": raw_il.count(
            "stfld native int [mscorlib]System.Delegate::method_ptr"
        ),
        "delegate_target_stores": raw_il.count(
            "stfld object [mscorlib]System.Delegate::m_target"
        ),
        "delegate_method_stores": raw_il.count(
            "stfld native int [mscorlib]System.Delegate::'method'"
        ),
    }
    if any(value != 7 for value in counts.values()):
        raise RepairError("Raw IL does not contain exactly seven matching tab delegate initializers: %r" % counts)
    enum_values = [
        int(value) for value in re.findall(
            r"(?:IL_[0-9A-Fa-f]+:\s*)?ldloc \d+\s+"
            r"(?:IL_[0-9A-Fa-f]+:\s*)?ldloc \d+\s+"
            r"(?:IL_[0-9A-Fa-f]+:\s*)?ldc\.i4 (\\d+)\s+"
            r"(?:IL_[0-9A-Fa-f]+:\s*)?ldloc \d+\s+"
            r"(?:IL_[0-9A-Fa-f]+:\s*)?newobj instance void COW\.UISettingTabButton::\.ctor",
            raw_il,
        )
    ]
    if enum_values != list(EXPECTED_ENUM_VALUES):
        raise RepairError(
            "Raw IL tab enum order does not match the seven known lobby settings tabs: %r"
            % enum_values
        )
    return {**counts, "tab_enum_values": enum_values}


def repair(source: str, raw_il: str, native_code: bytes, expected_sha256: str) -> tuple[str, dict]:
    native_proof = validate_native_method(native_code, expected_sha256)
    il_proof = validate_raw_il(raw_il)
    matches = list(CSHARP_DELEGATE_BLOCK.finditer(source))
    if len(matches) != 7:
        raise RepairError("Expected seven exact ILSpy delegate/null blocks in OnUIInit; found %d." % len(matches))
    callbacks = [match.group("callback") for match in matches]
    pointers = [match.group("pointer") for match in matches]
    if len(set(callbacks)) != 7 or len(set(pointers)) != 7:
        raise RepairError("The seven delegate blocks do not have unique compiler-generated local names.")
    if source.count("*(IntPtr*)null") != 7:
        raise RepairError("OnUIInit contains an unexpected number of null-based pointer dereferences.")
    output = CSHARP_DELEGATE_BLOCK.sub(
        lambda match: (
            match.group("indent")
            + "UISettingTabButton.ClickCallback "
            + match.group("callback")
            + " = new UISettingTabButton.ClickCallback(this.OnTopTabClick);"
        ),
        source,
    )
    if "*(IntPtr*)null" in output or "((Delegate)" in output:
        raise RepairError("A malformed delegate pointer block remained after the rewrite.")
    if output.count("new UISettingTabButton.ClickCallback(this.OnTopTabClick)") != 7:
        raise RepairError("The rewritten source does not contain exactly seven delegate constructors.")
    report = {
        "status": "REPAIRED_WITH_EXACT_ARMV7_PROOF",
        "method": "COW.UISettingController::OnUIInit",
        "rewritten_delegate_blocks": 7,
        "csharp_locals": callbacks,
        "raw_il_proof": il_proof,
        "native_proof": native_proof,
        "rewrite": "new UISettingTabButton.ClickCallback(this.OnTopTabClick)",
        "scope": "Only seven exact tab callback initializer blocks in OnUIInit were rewritten.",
    }
    return output, report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--raw-il", required=True, type=Path)
    parser.add_argument("--native-method-binary", required=True, type=Path)
    parser.add_argument("--expected-sha256", required=True)
    parser.add_argument("--report", type=Path, default=None)
    args = parser.parse_args()
    try:
        source = args.source.read_text(encoding="utf-8")
        raw_il = args.raw_il.read_text(encoding="utf-8")
        native_code = args.native_method_binary.read_bytes()
        output, report = repair(source, raw_il, native_code, args.expected_sha256)
        args.source.write_text(output, encoding="utf-8")
        serialized = json.dumps(report, indent=2)
        if args.report:
            args.report.parent.mkdir(parents=True, exist_ok=True)
            args.report.write_text(serialized + "\n", encoding="utf-8")
        print(serialized)
        return 0
    except (OSError, RepairError) as exc:
        print("BLOCKED: %s" % exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
