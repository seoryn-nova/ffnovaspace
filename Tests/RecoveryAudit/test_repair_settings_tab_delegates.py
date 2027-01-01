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
    EXPECTED_ENUM_VALUES,
    RepairError,
    arm_bl_word,
    repair,
)


def make_native_fixture():
    code = bytearray(METHOD_SIZE)
    for offset, word in EXPECTED_INSTRUCTIONS.items():
        code[offset:offset + 4] = word.to_bytes(4, "little")
    return bytes(code)


def make_raw_il_fixture():
    blocks = []
    for index in range(7):
        blocks.append(
            "ldnull\n"
            f"stloc {10 + index * 7}\n"
            "ldc.i4.0\n"
            "conv.i\n"
            "conv.u4\n"
            "conv.u\n"
            "ldind.i\n"
            "conv.u4\n"
            "conv.u\n"
            f"stloc {12 + index * 7}\n"
            f"ldloc {10 + index * 7}\n"
            f"ldloc {12 + index * 7}\n"
            "conv.u4\n"
            "conv.u\n"
            "stfld native int [mscorlib]System.Delegate::method_ptr\n"
            f"ldloc {10 + index * 7}\n"
            "ldarg.0\n"
            "stfld object [mscorlib]System.Delegate::m_target\n"
            f"ldloc {10 + index * 7}\n"
            "ldftn instance void COW.UISettingController::OnTopTabClick(valuetype COW.SettingPageType)\n"
            "conv.u4\n"
            "conv.u\n"
            "stfld native int [mscorlib]System.Delegate::'method'\n"
            f"ldloc {5 + index}\n"
            f"ldloc {6 + index}\n"
            f"ldc.i4 {EXPECTED_ENUM_VALUES[index]}\n"
            f"ldloc {10 + index * 7}\n"
            "newobj instance void COW.UISettingTabButton::.ctor(class GCommon.UIToggleButton, valuetype COW.SettingPageType, class COW.UISettingTabButton/ClickCallback)\n"
        )
    return "\n".join(blocks)


def make_csharp_fixture():
    blocks = []
    for index in range(7):
        suffix = "" if index == 0 else str(index + 1)
        blocks.extend([
            f"        UISettingTabButton.ClickCallback clickCallback{suffix} = null;",
            f"        IntPtr intPtr{suffix} = (IntPtr)(void*)(uint)(long)(*(IntPtr*)null);",
            f"        ((Delegate)clickCallback{suffix}).method_ptr = (IntPtr)(void*)(uint)(long)intPtr{suffix};",
            f"        ((Delegate)clickCallback{suffix}).m_target = this;",
            f"        ((Delegate)clickCallback{suffix}).method = (IntPtr)(void*)(uint)__ldftn(UISettingController.OnTopTabClick);",
        ])
    return "\n".join(blocks)


class SettingsTabDelegateRepairTests(unittest.TestCase):
    def setUp(self):
        self.native = make_native_fixture()
        self.expected_sha = hashlib.sha256(self.native).hexdigest()
        self.raw_il = make_raw_il_fixture()
        self.source = make_csharp_fixture()

    def test_exact_native_and_il_proof_rewrites_seven_callbacks(self):
        repaired, report = repair(self.source, self.raw_il, self.native, self.expected_sha)
        self.assertEqual("REPAIRED_WITH_EXACT_ARMV7_PROOF", report["status"])
        self.assertEqual(7, report["rewritten_delegate_blocks"])
        self.assertEqual(7, report["native_proof"]["verified_delegate_allocations"])
        self.assertEqual(21, report["native_proof"]["verified_field_stores"])
        self.assertEqual(7, repaired.count(
            "new UISettingTabButton.ClickCallback(this.OnTopTabClick)"
        ))
        self.assertNotIn("*(IntPtr*)null", repaired)
        self.assertNotIn("((Delegate)", repaired)

    def test_wrong_native_instruction_blocks_all_rewrites(self):
        damaged = bytearray(self.native)
        damaged[DELEGATE_ALLOCATOR_CALL_OFFSETS[0] + 0x20] ^= 1
        with self.assertRaises(RepairError):
            repair(self.source, self.raw_il, bytes(damaged), hashlib.sha256(damaged).hexdigest())

    def test_wrong_original_binary_hash_blocks_all_rewrites(self):
        with self.assertRaises(RepairError):
            repair(self.source, self.raw_il, self.native, "0" * 64)

    def test_incomplete_il_delegate_sequence_blocks_all_rewrites(self):
        bad_il = self.raw_il.replace(
            "ldftn instance void COW.UISettingController::OnTopTabClick(valuetype COW.SettingPageType)\n",
            "",
            1,
        )
        with self.assertRaises(RepairError):
            repair(self.source, bad_il, self.native, self.expected_sha)

    def test_unexpected_csharp_null_block_count_blocks_all_rewrites(self):
        bad_source = self.source.replace("*(IntPtr*)null", "IntPtr.Zero", 1)
        with self.assertRaises(RepairError):
            repair(bad_source, self.raw_il, self.native, self.expected_sha)


if __name__ == "__main__":
    unittest.main()
