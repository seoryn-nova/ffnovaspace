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
)


def make_native_fixture():
    code = bytearray(METHOD_SIZE)
    for offset, word in EXPECTED_INSTRUCTIONS.items():
        code[offset:offset + 4] = word.to_bytes(4, "little")
    return bytes(code)


def make_raw_il_fixture():
    blocks = []
    for _ in range(7):
        blocks.append(
            "ldc.i4 67483700\nldobj [mscorlib]System.UInt32\n"
            "ldnull\nstloc 33\nldc.i4.0\nstloc 34\n"
            "ldc.i4 67483708\nldobj [mscorlib]System.UInt32\n"
            "stfld native int [mscorlib]System.Delegate::method_ptr\n"
            "stfld object [mscorlib]System.Delegate::m_target\n"
            "stfld native int [mscorlib]System.Delegate::'method'\n"
            "newobj instance void COW.UISettingTabButton::.ctor(class GCommon.UIToggleButton, valuetype COW.SettingPageType, class COW.UISettingTabButton/ClickCallback)\n"
        )
    return (
        ".method family hidebysig virtual\n\tinstance void OnUIInit () cil managed\n{\n"
        + "\n".join(blocks)
        + "} // end of method UISettingController::OnUIInit\n"
    )


def make_isil_fixture():
    lines = ["Method: System.Void OnUIInit()"]
    for i in range(7):
        callback = f"v{10 + i}"
        lines.extend([
            f"{i} Newobj {callback} @ r0_v1 (COW.UISettingTabButton+ClickCallback), v0",
            f"{i} Move v{20+i} @ r0_v2 (Il2CppMethodInfo), methodof(COW.UISettingController::OnTopTabClick)",
            f"{i} Move {callback}.method_ptr (System.IntPtr), v1 @ r2_v1 (System.IntPtr)",
            f"{i} Move {callback}.m_target (System.Object), this @ r0 (COW.UISettingController)",
            f"{i} Move {callback}.method (System.IntPtr), v2 @ r0_v2 (System.IntPtr)",
            f"{i} CallVoid UISettingTabButton..ctor, v3 @ r0_v3 (COW.UISettingTabButton), v0, {i}, {callback}",
        ])
    lines.append("Method: System.Void InitNotifications()")
    return "\n".join(lines) + "\n"


def make_csharp_fixture():
    blocks = []
    for index in range(7):
        suffix = "" if index == 0 else str(index + 1)
        callback = f"clickCallback{suffix}"
        zero = f"intPtr{index * 3 + 1}"
        method_info = f"intPtr{index * 3 + 2}"
        method_ptr = f"intPtr{index * 3 + 3}"
        slot = f"num{index * 2 + 5}"
        slot_value = f"num{index * 2 + 6}"
        blocks.extend([
            f"        UISettingTabButton.ClickCallback {callback} = null;",
            f"        IntPtr {zero} = (IntPtr)0;",
            f"        uint {slot} = *(uint*)(0uL + 67483708uL);",
            f"        IntPtr {method_info} = (IntPtr)(void*)(uint)(long)(*(IntPtr*){zero});",
            f"        IntPtr {method_ptr} = (IntPtr)(void*)(uint){method_info}.m_value;",
            f"        ((Delegate){callback}).method_ptr = (IntPtr)(void*)(uint)(long){method_ptr};",
            f"        ((Delegate){callback}).m_target = this;",
            f"        ((Delegate){callback}).method = (IntPtr)(void*)(uint)(long){method_info};",
            f"        uint {slot_value} = *(uint*){slot};",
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
        self.assertEqual(7, report["raw_il_proof"]["ui_setting_tab_button_constructors"])
        self.assertEqual(7, report["isil_proof"]["resolved_OnTopTabClick_methodof"])
        self.assertEqual(7, repaired.count(
            "new UISettingTabButton.ClickCallback(this.OnTopTabClick)"
        ))
        self.assertNotIn("((Delegate)clickCallback", repaired)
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

    def test_incomplete_raw_il_blocks_all_rewrites(self):
        bad_il = self.raw_il.replace(
            "stfld native int [mscorlib]System.Delegate::method_ptr\n", "", 1
        )
        with self.assertRaises(RepairError):
            repair(self.source, bad_il, self.isil, self.native, self.expected_sha)

    def test_incomplete_isil_method_pointer_proof_blocks_all_rewrites(self):
        bad_isil = self.isil.replace(
            "methodof(COW.UISettingController::OnTopTabClick)",
            "methodof(Other.Handler)", 1
        )
        with self.assertRaises(RepairError):
            repair(self.source, self.raw_il, bad_isil, self.native, self.expected_sha)

    def test_unexpected_csharp_null_block_count_blocks_all_rewrites(self):
        bad_source = self.source.replace("*(IntPtr*)intPtr1", "IntPtr.Zero", 1)
        with self.assertRaises(RepairError):
            repair(bad_source, self.raw_il, self.isil, self.native, self.expected_sha)


if __name__ == "__main__":
    unittest.main()
