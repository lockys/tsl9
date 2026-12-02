"""Unit tests for the limited RV32 AUIPC/ADDI address decoder."""
import importlib.util
from pathlib import Path
import struct
import unittest

SPEC = importlib.util.spec_from_file_location('tx_selected_verify', Path(__file__).with_name('verify.py'))
VERIFY = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VERIFY)


def pair(hi, imm):
    return struct.pack('<II', (hi & 0xfffff000) | 0x697,
                       ((imm & 0xfff) << 20) | 0x68693)


class RamAddressTests(unittest.TestCase):
    def test_real_encoding_and_pc_dependency(self):
        code = bytes.fromhex('972600209386666b')
        self.assertEqual(VERIFY.decode_ram_address(code, 0x8ad6), 0x2000b18c)
        self.assertEqual(VERIFY.decode_ram_address(code, 0x8ad8), 0x2000b18e)

    def test_signed_and_wrapping_arithmetic(self):
        self.assertEqual(VERIFY.decode_ram_address(pair(0x1000, -2048), 0xfffff900), 0x100)
        self.assertEqual(VERIFY.decode_ram_address(pair(0xfffff000, 2047), 0), 0xfffff7ff)
        self.assertEqual(VERIFY.decode_ram_address(pair(0, -1), 0), 0xffffffff)

    def test_reject_wrong_opcode_register_and_length(self):
        code = bytearray(pair(0x20002000, 1718))
        for offset, mask in ((0, 1), (0, 0x80), (4, 1), (4, 0x80), (5, 0x80)):
            bad = bytearray(code)
            bad[offset] ^= mask
            with self.subTest(offset=offset, mask=mask), self.assertRaises(ValueError):
                VERIFY.decode_ram_address(bad, 0x8ad6)
        with self.assertRaises(ValueError):
            VERIFY.decode_ram_address(code[:-1], 0x8ad6)


if __name__ == '__main__':
    unittest.main()
