"""Static check of the tail writer's PC-relative pointer; not provider execution."""
import hashlib
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'


def address(auipc, addi, pc):
    if auipc & 0xfff != 0x597 or addi & 0xfffff != 0x58593:
        raise ValueError('unexpected registers or opcode')
    imm = addi >> 20
    if imm & 0x800:
        imm -= 0x1000
    return (pc + (auipc & 0xfffff000) + imm) & 0xffffffff


class TailAddress(unittest.TestCase):
    def test_original_and_mutation(self):
        data = BIN.read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(), SHA)
        raw = data[0x13064-0x8000:0x1306c-0x8000]
        self.assertEqual(raw.hex(), '9795ff1f93850563')
        auipc, addi = int.from_bytes(raw[:4], 'little'), int.from_bytes(raw[4:], 'little')
        self.assertEqual(address(auipc, addi, 0x13064), 0x2000c694)
        self.assertEqual(address(auipc, addi ^ (1 << 20), 0x13064), 0x2000c695)
        with self.assertRaises(ValueError):
            address(auipc ^ (1 << 7), addi, 0x13064)

if __name__ == '__main__':
    unittest.main()
