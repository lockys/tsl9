"""Decode the two AUIPC/SB pairs, independent of the retained listing."""
import hashlib
import json
from pathlib import Path
import unittest

IMAGE = Path(__file__).resolve().parents[2] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
BASE = 0x8000
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'


def address(image, pc):
    hi = int.from_bytes(image[pc-BASE:pc-BASE+4], 'little')
    store = int.from_bytes(image[pc-BASE+4:pc-BASE+8], 'little')
    if (hi & 0xfff) != 0x797 or (store & 0x707f) != 0x23:
        raise ValueError('unexpected AUIPC or SB')
    if ((store >> 15) & 31, (store >> 20) & 31) != (15, 0):
        raise ValueError('unexpected store registers')
    imm = ((store >> 25) << 5) | ((store >> 7) & 31)
    if imm & 0x800:
        imm -= 4096
    return (pc + (hi & 0xfffff000) + imm) & 0xffffffff


class StoreAddressTests(unittest.TestCase):
    def test_source_store_addresses(self):
        data = IMAGE.read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(), SHA)
        self.assertEqual(address(data, 0x113f0), 0x2000bfc9)
        self.assertEqual(address(data, 0x113f8), 0x2000bfe0)
        self.assertEqual(0x2000bfe0 - 0x2000bfc8, 24)

    def test_contract_matches_store_offsets(self):
        data = IMAGE.read_bytes()
        contract_path = Path(__file__).resolve().parents[2] / 'analysis/callback-dependencies-2026-10-24/provider-contracts.json'
        contract = json.loads(contract_path.read_text(encoding='utf-8'))['confirmed_static']['scan_11356']
        description = contract['state_byte1_nonzero_path']
        self.assertIn(f'B+{address(data, 0x113f0) - 0x2000bfc8}', description)
        self.assertIn(f'B+{address(data, 0x113f8) - 0x2000bfc8}', description)
        self.assertIn(f'{address(data, 0x113f8):#x}', description)
        self.assertIn('byte10', contract['other_mode_value'])

    def test_incorrect_instruction_rejected(self):
        data = bytearray(IMAGE.read_bytes())
        data[0x113fc-BASE] ^= 1
        with self.assertRaises(ValueError):
            address(data, 0x113f8)

if __name__ == '__main__':
    unittest.main()
