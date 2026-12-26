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

    def test_rejects_non_arm_elf(self):
        binary = bytearray(make_elf32_arm())
        struct.pack_into("<H", binary, 18, 3)  # EM_386
        with self.assertRaises(MODULE.ELFError):
            MODULE.parse_load_segments(bytes(binary))


if __name__ == "__main__":
    unittest.main(verbosity=2)
