import importlib.util
import struct
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "Tools" / "RecoveryAudit" / "dump_armv7_method.py"
SPEC = importlib.util.spec_from_file_location("dump_armv7_method", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def make_elf32_arm():
    # Minimal ELF32 little-endian ARM file with one executable PT_LOAD at VA 0x1000.
    data = bytearray(0x120)
    ident = b"\x7fELF" + bytes([1, 1, 1]) + bytes(9)
    header = MODULE.ELF_HEADER.pack(
        ident, 2, 40, 1, 0x1000, 52, 0, 0, 52, 32, 1, 40, 0, 0
    )
    data[:len(header)] = header
    phdr = MODULE.PROGRAM_HEADER.pack(
        1, 0x100, 0x1000, 0x1000, 0x20, 0x20, 5, 0x1000
    )
    data[52:52 + len(phdr)] = phdr
    data[0x100:0x120] = bytes(range(0x20))
    return bytes(data)


class ArmV7DumpTests(unittest.TestCase):
    def test_extracts_only_requested_executable_range(self):
        binary = make_elf32_arm()
        segments = MODULE.parse_load_segments(binary)
        raw, mapping = MODULE.extract_method(binary, segments, 0x1008, 8)
        self.assertEqual(raw, bytes(range(8, 16)))
        self.assertEqual(mapping["method_file_offset"], 0x108)
        self.assertEqual(mapping["method_length"], 8)

    def test_rejects_range_outside_executable_segment(self):
        binary = make_elf32_arm()
        segments = MODULE.parse_load_segments(binary)
        with self.assertRaises(MODULE.ELFError):
            MODULE.extract_method(binary, segments, 0x101C, 8)


    def test_short_output_stem_is_preserved(self):
        name = "COWGameEntry-Awake"
        self.assertEqual(MODULE.safe_output_stem(name), name)

    def test_long_output_stem_is_bounded_and_deterministic(self):
        name = "GCommon.ResourceManager-" + ("NestedGenericSelector-" * 20)
        first = MODULE.safe_output_stem(name)
        second = MODULE.safe_output_stem(name)
        self.assertEqual(first, second)
        self.assertLessEqual(len(first), 120)

    def test_long_selectors_with_same_prefix_remain_distinct(self):
        prefix = "GCommon.ResourceManager-" + ("LongSelector-" * 12)
        first = MODULE.safe_output_stem(prefix + "PoolGetRequest")
        second = MODULE.safe_output_stem(prefix + "PoolReturnRequest")
        self.assertNotEqual(first, second)
        self.assertLessEqual(len(first), 120)
        self.assertLessEqual(len(second), 120)

    def test_duplicate_selector_ranges_get_distinct_output_stems(self):
        name = "GCommon.UIBaseScene-System.Void-GCommon.UIBaseScene-CloseAllPopups"
        specs = [
            (name, 0x01E579B8, 280),
            (name, 0x01E85684, 220),
        ]
        stems = MODULE.build_output_stems(specs)
        self.assertEqual(len(stems), 2)
        self.assertEqual(len(set(stems)), 2)
        self.assertTrue(all(len(stem) <= 120 for stem in stems))
        self.assertEqual(stems, MODULE.build_output_stems(specs))

    def test_sanitized_name_collisions_get_distinct_output_stems(self):
        specs = [
            ("Type::A/B", 0x1000, 64),
            ("Type::A?B", 0x1100, 80),
        ]
        stems = MODULE.build_output_stems(specs)
        self.assertEqual(len(set(stems)), 2)

    def test_rejects_non_arm_elf(self):
        binary = bytearray(make_elf32_arm())
        struct.pack_into("<H", binary, 18, 3)  # EM_386
        with self.assertRaises(MODULE.ELFError):
            MODULE.parse_load_segments(bytes(binary))


if __name__ == "__main__":
    unittest.main(verbosity=2)
