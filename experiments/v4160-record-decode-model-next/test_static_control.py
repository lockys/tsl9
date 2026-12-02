"""Cross-check retained instruction boundaries and encoded control displacements.

This decodes only RV32 C.BEQZ/C.BNEZ/C.J, B-type, and JAL immediate
fields; it does not execute instructions or independently validate data flow.
"""
import hashlib
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
IMAGE = ROOT/'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
RECORDS = ROOT/'analysis/record-consumer-2026-10-24/next-providers.json'
IMAGE_HASH = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
RECORD_HASH = '693bb9b0a8205fb9f550c7e08bd8a36af169b92bc10c885efde1b5f729292e34'


def signed(value, bits):
    return value - (1 << bits) if value & (1 << (bits-1)) else value


def target(pc, code):
    n = int.from_bytes(code, 'little')
    if len(code) == 2 and n & 3 == 1 and n >> 13 in (6, 7):
        imm = ((n>>12&1)<<8 | (n>>10&3)<<3 | (n>>5&3)<<6 |
               (n>>3&3)<<1 | (n>>2&1)<<5)
        return (pc+signed(imm,9)) & 0xffffffff
    if len(code) == 2 and n & 3 == 1 and n >> 13 == 5:
        imm = ((n>>12&1)<<11 | (n>>11&1)<<4 | (n>>9&3)<<8 |
               (n>>8&1)<<10 | (n>>7&1)<<6 | (n>>6&1)<<7 |
               (n>>3&7)<<1 | (n>>2&1)<<5)
        return (pc+signed(imm,12)) & 0xffffffff
    if len(code) == 4 and n & 127 == 0x63 and n>>12&7 in (0,1,4,5,6,7):
        imm = ((n>>31&1)<<12 | (n>>25&63)<<5 | (n>>8&15)<<1 | (n>>7&1)<<11)
        return (pc+signed(imm,13)) & 0xffffffff
    if len(code) == 4 and n & 127 == 0x6f:
        imm = ((n>>31&1)<<20 | (n>>21&1023)<<1 | (n>>20&1)<<11 | (n>>12&255)<<12)
        return (pc+signed(imm,21)) & 0xffffffff
    raise ValueError('unsupported control encoding')


class StaticControl(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        image, source = IMAGE.read_bytes(), RECORDS.read_bytes()
        if hashlib.sha256(image).hexdigest() != IMAGE_HASH:
            raise ValueError('image hash mismatch')
        if hashlib.sha256(source).hexdigest() != RECORD_HASH:
            raise ValueError('retained disassembly hash mismatch')
        cls.image = image
        cls.records = json.loads(source)['extended_c6a8']['records']

    def test_exact_boundaries_and_bytes(self):
        pc = 0xc6a8
        self.assertEqual(len(self.records),75)
        for record in self.records:
            with self.subTest(pc=hex(pc)):
                self.assertEqual(record['addr'],pc)
                raw = bytes.fromhex(record['bytes'])
                self.assertEqual(len(raw),record['size'])
                self.assertEqual(len(raw),4 if raw[0]&3 == 3 else 2)
                self.assertEqual(raw,self.image[pc-0x8000:pc-0x8000+len(raw)])
                pc += len(raw)
        self.assertEqual(pc,0xc776)

    def test_control_targets_and_sign_bit_mutations(self):
        controls = [r for r in self.records if 'jump' in r]
        self.assertEqual(len(controls),10)
        boundaries = {r['addr'] for r in self.records}
        for record in controls:
            raw = bytes.fromhex(record['bytes']); pc = record['addr']; dest = record['jump']
            with self.subTest(pc=hex(pc)):
                self.assertEqual(target(pc,raw),dest)
                if dest != 0x12a08: self.assertIn(dest,boundaries)
                n = int.from_bytes(raw,'little')
                if len(raw) == 4:
                    mask = 1<<31; distance = 1 << (20 if n&127 == 0x6f else 12)
                else:
                    mask = 1<<12; distance = 1 << (11 if n>>13 == 5 else 8)
                mutated = target(pc,(n^mask).to_bytes(len(raw),'little'))
                self.assertIn((mutated-dest)&0xffffffff, (distance,(-distance)&0xffffffff))
        with self.assertRaises(ValueError): target(0xc6a8,b'\x00\x00')


if __name__ == '__main__': unittest.main()
