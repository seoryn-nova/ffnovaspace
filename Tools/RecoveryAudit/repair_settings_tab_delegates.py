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
    r"(?P=indent)IntPtr (?P<null_pointer>[A-Za-z_]\w*) = \(IntPtr\)0;\r?\n"
    r"(?P<before>(?:(?P=indent)uint [A-Za-z_]\w* = [^\n]+;\r?\n)*)"
    r"(?P=indent)IntPtr (?P<method_info>[A-Za-z_]\w*) = \(IntPtr\)\(void\*\)\(uint\)\(long\)\(\*\(IntPtr\*\)(?P=null_pointer)\);\r?\n"
    r"(?P=indent)IntPtr (?P<method_pointer>[A-Za-z_]\w*) = \(IntPtr\)\(void\*\)\(uint\)(?P=method_info)\.m_value;\r?\n"
    r"(?P=indent)\(\(Delegate\)(?P=callback)\)\.method_ptr = [^\n]+;\r?\n"
    r"(?P=indent)\(\(Delegate\)(?P=callback)\)\.m_target = this;\r?\n"
    r"(?P=indent)\(\(Delegate\)(?P=callback)\)\.method = [^\n]+;\r?\n"
    r"(?P<after>(?:(?P=indent)uint [A-Za-z_]\w* = [^\n]+;\r?\n)*)"
)


# Older ILSpy releases emit the callback pointer as a single null dereference
# followed by the delegate field writes. The ARMv7/ISIL proof supplies the
# missing callback identity; this exact form is safe to rewrite as well.
CSHARP_DIRECT_DELEGATE_BLOCK = re.compile(
    r"(?m)^(?P<indent>[ \t]*)UISettingTabButton\.ClickCallback (?P<callback>[A-Za-z_]\w*) = null;\r?\n"
    r"(?P=indent)IntPtr (?P<pointer>[A-Za-z_]\w*) = "
    r"\(IntPtr\)\(void\*\)\(uint\)\(long\)\(\*\(IntPtr\*\)null\);\r?\n"
    r"(?P=indent)\(\(Delegate\)(?P=callback)\)\.method_ptr = [^\n]+(?P=pointer);\r?\n"
    r"(?P=indent)\(\(Delegate\)(?P=callback)\)\.m_target = this;\r?\n"
    r"(?P=indent)\(\(Delegate\)(?P=callback)\)\.method = "
    r"\(IntPtr\)\(void\*\)\(uint\)__ldftn\(UISettingController\.OnTopTabClick\);"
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


def _on_ui_init_il(raw_il: str) -> str:
    match = re.search(
        r"(?ms)^\s*\.method[^\n]*\n(?:(?!^\s*\.method).)*?\binstance void OnUIInit\s*\(\).*?^\s*\} // end of method UISettingController::OnUIInit\s*$",
        raw_il,
    )
    if not match:
        raise RepairError("Could not isolate the exact OnUIInit method from raw IL.")
    return match.group(0)


def validate_raw_il(raw_il: str) -> dict:
    method = _on_ui_init_il(raw_il)
    counts = {
        "ldftn_OnTopTabClick": method.count(
            "ldftn instance void COW.UISettingController::OnTopTabClick(valuetype COW.SettingPageType)"
        ),
        "delegate_method_ptr_stores": method.count(
            "stfld native int [mscorlib]System.Delegate::method_ptr"
        ),
        "delegate_target_stores": method.count(
            "stfld object [mscorlib]System.Delegate::m_target"
        ),
        "delegate_method_stores": method.count(
            "stfld native int [mscorlib]System.Delegate::'method'"
        ),
        "ui_setting_tab_button_constructors": len(re.findall(
            r"newobj instance void COW\.UISettingTabButton::\.ctor\(", method
        )),
    }
    enum_values = [
        int(value) for value in re.findall(
            r"(?:IL_[0-9A-Fa-f]+:\s*)?ldloc \d+\s+"
            r"(?:IL_[0-9A-Fa-f]+:\s*)?ldloc \d+\s+"
            r"(?:IL_[0-9A-Fa-f]+:\s*)?ldc\.i4 (\d+)\s+"
            r"(?:IL_[0-9A-Fa-f]+:\s*)?ldloc \d+\s+"
            r"(?:IL_[0-9A-Fa-f]+:\s*)?newobj instance void COW\.UISettingTabButton::\.ctor",
            method,
        )
    ]
    counts["tab_enum_values"] = len(enum_values)
    # ILSpy represents the callback method pointer as a null native pointer
    # and can lower the enum argument into raw memory loads. Those are not
    # evidence that the original method/enum was null: the native instructions
    # and independent ISIL preserve the semantic information. Raw IL is used
    # only to prove the delegate object layout stores and seven tab constructors.
    if any(counts[key] != 7 for key in (
        "delegate_method_ptr_stores",
        "delegate_target_stores",
        "delegate_method_stores",
        "ui_setting_tab_button_constructors",
    )):
        raise RepairError(
            "Raw IL does not prove all seven delegate object constructions: "
            + repr(counts)
        )
    return {
        **counts,
        "enum_values_from_raw_il": enum_values,
        "proof_scope": "delegate fields and tab constructors only; callback identity and enum values are validated independently from ISIL",
    }


def _on_ui_init_isil(isil_text: str) -> str:
    match = re.search(r"(?m)^Method: System\.Void OnUIInit\(\)\s*$", isil_text)
    if not match:
        raise RepairError("Could not locate the exact OnUIInit method in ISIL.")
    next_method = re.search(r"(?m)^Method: ", isil_text[match.end():])
    end = match.end() + next_method.start() if next_method else len(isil_text)
    return isil_text[match.end():end]


def validate_isil(isil_text: str) -> dict:
    method = _on_ui_init_isil(isil_text)
    method_info_pattern = re.compile(
        r"(?m)^\s*\d+ Move (?P<method_info>v\d+) @ [^\n]*\(Il2CppMethodInfo\), "
        r"methodof\((?P<target>[^)]+)\)"
    )
    # OnUIInit also contains unrelated methodof() references (for example
    # the UIBaseController.OpenChildController MethodInfo). Count only the exact
    # callback target under repair; a missing or substituted target then leaves
    # fewer than the seven proven button constructions and fails closed.
    method_info_refs = [
        match for match in method_info_pattern.finditer(method)
        if match.group("target") == "COW.UISettingController::OnTopTabClick"
    ]
    chains = []
    used_callbacks = set()

    # The recovered ARMv7 IL2CPP delegate stores MethodInfo.method_ptr and
    # Delegate.method separately:
    #   method_info = methodof(Target)
    #   method_ptr  = *(IntPtr*)method_info
    #   Delegate.method_ptr = method_ptr
    #   Delegate.method = methodof(Target)
    # Some ISIL producers instead expose the same MethodInfo value directly in
    # Delegate.method. Accept both exact forms, but require the same callback,
    # the same target identity, a target-this write, and the matching tab ctor.
    for info_match in method_info_refs:
        method_info_local = info_match.group("method_info")
        target = info_match.group("target")
        if target != "COW.UISettingController::OnTopTabClick":
            raise RepairError(
                "ISIL callback target %s does not match the native OnTopTabClick handler."
                % target
            )
        value_match = re.search(
            r"(?m)^\s*\d+ Move (?P<method_value>v\d+) @ [^\n]*\(System\.IntPtr\), "
            r"\[" + re.escape(method_info_local) + r" @ [^\n]*\(Il2CppMethodInfo\)\]",
            method,
        )
        if not value_match:
            raise RepairError(
                "ISIL methodof reference %s has no matching Il2CppMethodInfo method-pointer load."
                % method_info_local
            )
        method_value = value_match.group("method_value")
        pointer_store = re.search(
            r"(?m)^\s*\d+ Move (?P<callback>v\d+)\.method_ptr \(System\.IntPtr\), "
            + re.escape(method_value) + r" @",
            method,
        )
        if not pointer_store:
            raise RepairError(
                "ISIL MethodInfo value %s is not written into a delegate method_ptr field."
                % method_value
            )
        callback = pointer_store.group("callback")
        if callback in used_callbacks:
            raise RepairError("ISIL reuses delegate local %s for multiple tab callbacks." % callback)
        used_callbacks.add(callback)

        direct_method_write = re.search(
            r"(?m)^\s*\d+ Move " + re.escape(callback)
            + r"\.method \(System\.IntPtr\), methodof\("
            + re.escape(target) + r"\)",
            method,
        )
        indirect_method_write = re.search(
            r"(?m)^\s*\d+ Move " + re.escape(callback)
            + r"\.method \(System\.IntPtr\), " + re.escape(method_value) + r" @",
            method,
        )
        if not direct_method_write and not indirect_method_write:
            raise RepairError(
                "ISIL delegate %s does not store the same methodof target in Delegate.method."
                % callback
            )

        if not re.search(
            r"(?m)^\s*\d+ Move " + re.escape(callback)
            + r"\.m_target \(System\.Object\), this @ r0 \(COW\.UISettingController\)",
            method,
        ):
            raise RepairError("ISIL delegate %s has no matching this-target field write." % callback)

        allocation = re.search(
            r"(?m)^\s*\d+ Newobj " + re.escape(callback)
            + r" @ [^\n]*\(COW\.UISettingTabButton\+ClickCallback\)",
            method,
        )
        if not allocation:
            raise RepairError("ISIL delegate %s has no matching ClickCallback allocation." % callback)

        constructor = re.search(
            r"(?m)^\s*\d+ CallVoid UISettingTabButton\.\.ctor, [^\n]*,\s*"
            r"(?P<enum>\d+),\s*" + re.escape(callback) + r"(?:\s*@|\s*(?:,|$))[^\n]*",
            method,
        )
        if not constructor:
            raise RepairError(
                "ISIL delegate %s is not passed to a UISettingTabButton constructor." % callback
            )

        chains.append({
            "method_info": method_info_local,
            "method_info_value": method_value,
            "method_pointer_value": method_value,
            "delegate": callback,
            "method_target": target,
            "delegate_method_encoding": "direct_methodof" if direct_method_write else "method_info_value",
            "enum_value": int(constructor.group("enum")),
        })

    counts = {
        "resolved_OnTopTabClick_methodof": len(method_info_refs),
        "method_info_methodof_refs": len(method_info_refs),
        "delegate_methodof_bindings": len(chains),
        "delegate_allocations": len(re.findall(
            r"(?m)^\s*\d+ Newobj v\d+ @ [^\n]*\(COW\.UISettingTabButton\+ClickCallback\)", method
        )),
        "method_ptr_writes": len(re.findall(
            r"(?m)^\s*\d+ Move v\d+\.method_ptr \(System\.IntPtr\),", method
        )),
        "target_writes": len(re.findall(
            r"(?m)^\s*\d+ Move v\d+\.m_target \(System\.Object\), this @ r0 \(COW\.UISettingController\)", method
        )),
        "method_writes": len(re.findall(
            r"(?m)^\s*\d+ Move v\d+\.method \(System\.IntPtr\),", method
        )),
        "tab_button_constructors": len(re.findall(
            r"(?m)^\s*\d+ CallVoid UISettingTabButton\.\.ctor,", method
        )),
    }
    enum_values = [chain["enum_value"] for chain in chains]
    counts["tab_enum_values_from_isil"] = len(enum_values)
    seven_proofs = (
        "method_info_methodof_refs",
        "delegate_methodof_bindings",
        "delegate_allocations",
        "method_ptr_writes",
        "target_writes",
        "method_writes",
        "tab_button_constructors",
        "tab_enum_values_from_isil",
    )
    if (
        any(counts[key] != 7 for key in seven_proofs)
        or enum_values != list(EXPECTED_ENUM_VALUES)
        or counts["resolved_OnTopTabClick_methodof"] != 7
    ):
        raise RepairError(
            "ISIL does not prove all seven callback/enum chains: "
            + repr({**counts, "enum_values": enum_values, "chains": chains})
        )
    return {
        **counts,
        "enum_values": enum_values,
        "chains": chains,
        "method": "System.Void OnUIInit()",
        "proof": "methodof(Target) -> Il2CppMethodInfo method_ptr load -> Delegate.method_ptr + matching Delegate.methodof(Target) + this target + exact tab constructor enum",
    }

def repair(source: str, raw_il: str, isil_text: str, native_code: bytes,
           expected_sha256: str) -> tuple[str, dict]:
    native_proof = validate_native_method(native_code, expected_sha256)
    il_proof = validate_raw_il(raw_il)
    isil_proof = validate_isil(isil_text)
    matches = [
        ("expanded", match)
        for match in CSHARP_DELEGATE_BLOCK.finditer(source)
    ] + [
        ("direct", match)
        for match in CSHARP_DIRECT_DELEGATE_BLOCK.finditer(source)
    ]
    matches.sort(key=lambda item: item[1].start())
    if len(matches) != 7:
        raise RepairError(
            "Expected seven exact ILSpy null-delegate placeholder blocks across the supported output forms; found %d."
            % len(matches)
        )
    for previous, current in zip(matches, matches[1:]):
        if previous[1].end() > current[1].start():
            raise RepairError("The seven delegate placeholder blocks overlap.")

    callbacks = [match.group("callback") for _, match in matches]
    if len(set(callbacks)) != 7:
        raise RepairError("The seven delegate blocks do not have unique callback local names.")

    pointer_locals = []
    for kind, match in matches:
        matched_block = match.group(0)
        if kind == "expanded":
            expected_local_uses = {
                "null_pointer": 2,  # declaration + exact null-derived dereference
                "method_info": 3,   # declaration + .m_value + Delegate.method store
                "method_pointer": 2,  # declaration + Delegate.method_ptr store
            }
            for name, expected_uses in expected_local_uses.items():
                local = match.group(name)
                pointer_locals.append(local)
                actual_uses = len(re.findall(r"\b" + re.escape(local) + r"\b", matched_block))
                if actual_uses != expected_uses:
                    raise RepairError(
                        "The proven delegate pointer local %s has %d uses, expected %d."
                        % (local, actual_uses, expected_uses)
                    )
        else:
            pointer = match.group("pointer")
            pointer_locals.append(pointer)
            actual_uses = len(re.findall(r"\b" + re.escape(pointer) + r"\b", matched_block))
            if actual_uses != 2:
                raise RepairError(
                    "The proven direct delegate pointer local %s has %d uses, expected 2."
                    % (pointer, actual_uses)
                )

    if len(set(pointer_locals)) != len(pointer_locals):
        raise RepairError("The seven delegate blocks reuse compiler-generated pointer local names.")

    # Native bytes prove the seven delegate allocation/store sites; raw IL
    # proves the delegate object layout and button constructors; ISIL proves
    # callback identity and enum arguments. Do not touch unrelated pointer
    # expressions or any other unsafe operation in this class.
    original_pointer_count = source.count("*(IntPtr*)")
    original_delegate_field_count = source.count("((Delegate)")
    if original_pointer_count < 7 or original_delegate_field_count < 21:
        raise RepairError("The source is missing the seven expected raw delegate pointer expressions.")

    output = source
    for kind, match in reversed(matches):
        newline = "\r\n" if "\r\n" in match.group(0) else "\n"
        replacement = (
            match.group("indent")
            + "UISettingTabButton.ClickCallback "
            + match.group("callback")
            + " = new UISettingTabButton.ClickCallback(this.OnTopTabClick);"
            + newline
        )
        if kind == "expanded":
            replacement += match.group("before") + match.group("after")
        output = output[:match.start()] + replacement + output[match.end():]
    if output.count("*(IntPtr*)") != original_pointer_count - 7:
        raise RepairError("The rewrite did not remove exactly seven delegate pointer dereferences.")
    if output.count("((Delegate)") != original_delegate_field_count - 21:
        raise RepairError("The rewrite did not remove exactly 21 delegate field assignments.")
    if output.count("new UISettingTabButton.ClickCallback(this.OnTopTabClick)") != 7:
        raise RepairError("The rewritten source does not contain exactly seven delegate constructors.")

    report = {
        "status": "REPAIRED_WITH_ARMV7_IL_AND_ISIL_PROOF",
        "method": "COW.UISettingController::OnUIInit",
        "rewritten_delegate_blocks": 7,
        "csharp_locals": callbacks,
        "raw_il_proof": il_proof,
        "isil_proof": isil_proof,
        "native_proof": native_proof,
        "rewrite": "new UISettingTabButton.ClickCallback(this.OnTopTabClick)",
        "scope": "Only the seven proven callback placeholder blocks in OnUIInit were rewritten; all unrelated pointer expressions were retained.",
    }
    return output, report



def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--raw-il", required=True, type=Path)
    parser.add_argument("--isil-file", required=True, type=Path)
    parser.add_argument("--native-method-binary", required=True, type=Path)
    parser.add_argument("--expected-sha256", required=True)
    parser.add_argument("--report", type=Path, default=None)
    args = parser.parse_args()
    try:
        source = args.source.read_text(encoding="utf-8")
        raw_il = args.raw_il.read_text(encoding="utf-8")
        isil_text = args.isil_file.read_text(encoding="utf-8")
        native_code = args.native_method_binary.read_bytes()
        output, report = repair(source, raw_il, isil_text, native_code, args.expected_sha256)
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
