import hashlib
import unittest

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Tools" / "RecoveryAudit"))

from repair_settings_tab_delegates import (
    DELEGATE_ALLOCATOR_CALL_OFFSETS,
    EXPECTED_INSTRUCTIONS,
    METHOD_SIZE,
    RepairError,
    repair,
    validate_isil,
)


def make_native_fixture():
    code = bytearray(METHOD_SIZE)
    for offset, word in EXPECTED_INSTRUCTIONS.items():
        code[offset:offset + 4] = word.to_bytes(4, "little")
    return bytes(code)


def make_raw_il_fixture():
    blocks = []
    for index, enum_value in enumerate((0, 1, 2, 3, 4, 5, 9)):
        callback = 10 + index * 7
        pointer = callback + 2
        blocks.append(
            f"ldnull\nstloc {callback}\n"
            "ldc.i4.0\nconv.i\nconv.u4\nconv.u\nldind.i\nconv.u4\nconv.u\n"
            f"stloc {pointer}\n"
            f"ldloc {callback}\nldloc {pointer}\nconv.u4\nconv.u\n"
            "stfld native int [mscorlib]System.Delegate::method_ptr\n"
            f"ldloc {callback}\nldarg.0\n"
            "stfld object [mscorlib]System.Delegate::m_target\n"
            f"ldloc {callback}\n"
            "ldftn instance void COW.UISettingController::OnTopTabClick(valuetype COW.SettingPageType)\n"
            "conv.u4\nconv.u\n"
            "stfld native int [mscorlib]System.Delegate::'method'\n"
            f"ldloc {5 + index}\n"
            f"ldloc {6 + index}\n"
            f"ldc.i4 {enum_value}\n"
            f"ldloc {callback}\n"
            "newobj instance void COW.UISettingTabButton::.ctor(class GCommon.UIToggleButton, valuetype COW.SettingPageType, class COW.UISettingTabButton/ClickCallback)\n"
        )
    return (
        ".method family hidebysig virtual\n"
        "\tinstance void OnUIInit () cil managed\n{\n"
        + "\n".join(blocks)
        + "} // end of method UISettingController::OnUIInit\n"
    )


def make_isil_fixture():
    lines = ["Method: System.Void OnUIInit()"]
    for i in range(7):
        callback = f"v{10 + i}"
        method_info = f"v{20 + i}"
        method_value = f"v{30 + i}"
        lines.extend([
            f"{i} Newobj {callback} @ r0_v{i + 1} (COW.UISettingTabButton+ClickCallback), v0",
            f"{i} Move {method_info} @ r0_v{i + 1} (Il2CppMethodInfo), methodof(COW.UISettingController::OnTopTabClick)",
            f"{i} Move {method_value} @ r0_v{i + 2} (System.IntPtr), [{method_info} @ r0_v{i + 1} (Il2CppMethodInfo)]",
            f"{i} Move {callback}.method_ptr (System.IntPtr), {method_value} @ r2_v{i + 1} (System.IntPtr)",
            f"{i} Move {callback}.m_target (System.Object), this @ r0 (COW.UISettingController)",
            f"{i} Move {callback}.method (System.IntPtr), methodof(COW.UISettingController::OnTopTabClick)",
            f"{i} CallVoid UISettingTabButton..ctor, v{50 + i} @ r0_v{i + 3} (COW.UISettingTabButton), v0, {i if i < 6 else 9}, {callback} @ r0_v{i + 1} (COW.UISettingTabButton+ClickCallback)",
        ])
    lines.append("Method: System.Void InitNotifications()")
    return "\n".join(lines) + "\n"


def make_csharp_fixture():
    blocks = []
    for index in range(7):
        suffix = "" if index == 0 else str(index + 1)
        callback = f"clickCallback{suffix}"
        null_pointer = f"nullPointer{suffix}"
        method_info = f"methodInfo{suffix}"
        method_pointer = f"methodPointer{suffix}"
        metadata_pointer = f"metadataPointer{suffix}"
        metadata_value = f"metadataValue{suffix}"
        blocks.extend([
            f"        UISettingTabButton.ClickCallback {callback} = null;",
            f"        IntPtr {null_pointer} = (IntPtr)0;",
            f"        uint {metadata_pointer} = *(uint*)(0uL + 67483708uL);",
            f"        IntPtr {method_info} = (IntPtr)(void*)(uint)(long)(*(IntPtr*){null_pointer});",
            f"        IntPtr {method_pointer} = (IntPtr)(void*)(uint){method_info}.m_value;",
            f"        ((Delegate){callback}).method_ptr = (IntPtr)(void*)(uint)(long){method_pointer};",
            f"        ((Delegate){callback}).m_target = this;",
            f"        ((Delegate){callback}).method = (IntPtr)(void*)(uint)(long){method_info};",
            f"        uint {metadata_value} = *(uint*){metadata_pointer};",
        ])
    return "\n".join([
        "public unsafe class UISettingController",
        "{",
        "    public unsafe void OnUIInit()",
        "    {",
        *blocks,
        "    }",
        "    public void OtherMethod() { var p = *(IntPtr*)null; }",
        "}",
    ])


def make_csharp_direct_fixture():
    blocks = []
    for index in range(7):
        suffix = "" if index == 0 else str(index + 1)
        callback = f"clickCallback{suffix}"
        pointer = f"intPtr{suffix}"
        blocks.extend([
            f"        UISettingTabButton.ClickCallback {callback} = null;",
            f"        IntPtr {pointer} = (IntPtr)(void*)(uint)(long)(*(IntPtr*)null);",
            f"        ((Delegate){callback}).method_ptr = (IntPtr)(void*)(uint)(long){pointer};",
            f"        ((Delegate){callback}).m_target = this;",
            f"        ((Delegate){callback}).method = (IntPtr)(void*)(uint)__ldftn(UISettingController.OnTopTabClick);",
        ])
    return "\n".join([
        "public unsafe class UISettingController",
        "{",
        "    public unsafe void OnUIInit()",
        "    {",
        *blocks,
        "    }",
        "    public void OtherMethod() { var p = *(IntPtr*)null; }",
        "}",
    ])


class SettingsTabDelegateRepairTests(unittest.TestCase):
    def setUp(self):
        self.native = make_native_fixture()
        self.expected_sha = hashlib.sha256(self.native).hexdigest()
        self.raw_il = make_raw_il_fixture()
        self.isil = make_isil_fixture()
        self.source = make_csharp_fixture()

    def test_exact_native_il_and_isil_proof_rewrites_seven_callbacks(self):
        repaired, report = repair(
            self.source, self.raw_il, self.isil, self.native, self.expected_sha
        )
        self.assertEqual("REPAIRED_WITH_ARMV7_IL_AND_ISIL_PROOF", report["status"])
        self.assertEqual(7, report["rewritten_delegate_blocks"])
        self.assertEqual(7, report["native_proof"]["verified_delegate_allocations"])
        self.assertEqual(21, report["native_proof"]["verified_field_stores"])
        self.assertEqual(7, report["raw_il_proof"]["ldftn_OnTopTabClick"])
        self.assertEqual([0, 1, 2, 3, 4, 5, 9], report["raw_il_proof"]["enum_values_from_raw_il"])
        self.assertEqual(7, report["isil_proof"]["resolved_OnTopTabClick_methodof"])
        self.assertEqual([0, 1, 2, 3, 4, 5, 9], report["isil_proof"]["enum_values"])
        self.assertEqual(7, report["isil_proof"]["method_info_methodof_refs"])
        self.assertEqual(7, report["isil_proof"]["delegate_methodof_bindings"])
        self.assertEqual(7, repaired.count(
            "new UISettingTabButton.ClickCallback(this.OnTopTabClick)"
        ))
        self.assertNotIn("((Delegate)clickCallback", repaired)
        self.assertEqual(1, repaired.count("*(IntPtr*)"))  # unrelated method retained

    def test_repairs_direct_null_pointer_form_used_by_run559(self):
        source = make_csharp_direct_fixture()
        repaired, report = repair(
            source, self.raw_il, self.isil, self.native, self.expected_sha
        )
        self.assertEqual(7, report["rewritten_delegate_blocks"])
        self.assertEqual(7, repaired.count(
            "new UISettingTabButton.ClickCallback(this.OnTopTabClick)"
        ))
        self.assertEqual(1, repaired.count("*(IntPtr*)"))  # unrelated method retained

    def test_wrong_native_instruction_blocks_all_rewrites(self):
        damaged = bytearray(self.native)
        damaged[DELEGATE_ALLOCATOR_CALL_OFFSETS[0] + 0x20] ^= 1
        with self.assertRaises(RepairError):
            repair(self.source, self.raw_il, self.isil, bytes(damaged),
                   hashlib.sha256(damaged).hexdigest())

    def test_wrong_original_binary_hash_blocks_all_rewrites(self):
        with self.assertRaises(RepairError):
            repair(self.source, self.raw_il, self.isil, self.native, "0" * 64)

    def test_ilspy_null_callback_and_raw_enum_placeholders_are_proven_by_isil(self):
        raw_il = self.raw_il.replace(
            "ldftn instance void COW.UISettingController::OnTopTabClick(valuetype COW.SettingPageType)",
            "ldc.i4.0",
        )
        for enum_value in (0, 1, 2, 3, 4, 5, 9):
            raw_il = raw_il.replace(
                f"ldc.i4 {enum_value}\n",
                "ldc.i4.0\n",
            )
        repaired, report = repair(
            self.source, raw_il, self.isil, self.native, self.expected_sha
        )
        self.assertEqual(7, report["rewritten_delegate_blocks"])
        self.assertEqual(0, report["raw_il_proof"]["ldftn_OnTopTabClick"])
        self.assertEqual([], report["raw_il_proof"]["enum_values_from_raw_il"])
        self.assertEqual([0, 1, 2, 3, 4, 5, 9], report["isil_proof"]["enum_values"])
        self.assertEqual(7, repaired.count(
            "new UISettingTabButton.ClickCallback(this.OnTopTabClick)"
        ))

    def test_ignores_unrelated_methodof_reference_in_on_ui_init(self):
        isil = self.isil.replace(
            "Method: System.Void InitNotifications()",
            "7 Move v77 @ r0_v99 (Il2CppMethodInfo), methodof(GCommon.UIBaseController::OpenChildController)\n"
            "Method: System.Void InitNotifications()",
        )
        repaired, report = repair(
            self.source, self.raw_il, isil, self.native, self.expected_sha
        )
        self.assertEqual(7, report["rewritten_delegate_blocks"])
        self.assertEqual(7, report["isil_proof"]["resolved_OnTopTabClick_methodof"])
        self.assertEqual([0, 1, 2, 3, 4, 5, 9], report["isil_proof"]["enum_values"])

    def test_fixture_links_method_info_value_to_delegate_method_ptr(self):
        proof = validate_isil(self.isil)
        self.assertEqual(7, proof["method_info_methodof_refs"])
        self.assertEqual(7, proof["delegate_methodof_bindings"])
        self.assertTrue(all(
            chain["method_info_value"] == chain["delegate_method_pointer_value"]
            for chain in proof["chains"]
        ))

    def test_accepts_indirect_method_info_value_in_delegate_method(self):
        isil = self.isil
        for i in range(7):
            callback = f"v{10 + i}"
            method_value = f"v{30 + i}"
            direct = (
                f"{i} Move {callback}.method (System.IntPtr), "
                "methodof(COW.UISettingController::OnTopTabClick)"
            )
            indirect = (
                f"{i} Move {callback}.method (System.IntPtr), {method_value} "
                f"@ r0_v{i + 2} (System.IntPtr)"
            )
            self.assertIn(direct, isil)
            isil = isil.replace(direct, indirect, 1)
        repaired, report = repair(
            self.source, self.raw_il, isil, self.native, self.expected_sha
        )
        self.assertEqual(7, report["rewritten_delegate_blocks"])
        self.assertTrue(all(
            chain["delegate_method_encoding"] == "method_info_value"
            for chain in report["isil_proof"]["chains"]
        ))

    def test_incomplete_raw_il_blocks_all_rewrites(self):
        bad_il = self.raw_il.replace(
            "stfld native int [mscorlib]System.Delegate::method_ptr\n", "", 1
        )
        with self.assertRaises(RepairError):
            repair(self.source, bad_il, self.isil, self.native, self.expected_sha)

    def test_rejects_consistent_but_wrong_methodof_target(self):
        bad_isil = self.isil.replace(
            "COW.UISettingController::OnTopTabClick",
            "COW.UISettingController::OnQuitButtonClick",
        )
        with self.assertRaises(RepairError):
            repair(self.source, self.raw_il, bad_isil, self.native, self.expected_sha)

    def test_rejects_delegate_method_field_for_a_different_target(self):
        bad_isil = self.isil.replace(
            "methodof(COW.UISettingController::OnTopTabClick)",
            "methodof(COW.UISettingController::OnQuitButtonClick)",
            1,
        )
        with self.assertRaises(RepairError):
            repair(self.source, self.raw_il, bad_isil, self.native, self.expected_sha)

    def test_incomplete_isil_method_pointer_proof_blocks_all_rewrites(self):
        bad_isil = self.isil.replace(
            "methodof(COW.UISettingController::OnTopTabClick)",
            "methodof(Other.Handler)", 1
        )
        with self.assertRaises(RepairError):
            repair(self.source, self.raw_il, bad_isil, self.native, self.expected_sha)

    def test_unexpected_csharp_null_block_count_blocks_all_rewrites(self):
        bad_source = self.source.replace("*(IntPtr*)null", "IntPtr.Zero", 1)
        with self.assertRaises(RepairError):
            repair(bad_source, self.raw_il, self.isil, self.native, self.expected_sha)


if __name__ == "__main__":
    unittest.main()
