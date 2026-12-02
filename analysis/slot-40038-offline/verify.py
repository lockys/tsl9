"""Offline byte-bound checks; no firmware execution or hardware access."""
import hashlib
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
APP = 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SDK = 'analysis/wch-resident-candidate-2026-10-21/carrier-dec2023/REFERENCE-CANDIDATE-ONLY-00040000-0006EA66.bin'
APP_HASH = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
SDK_HASH = '133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22'
EVIDENCE = [
    ('analysis/rom-driver-family-2026-10-24/evidence.json', 'dd36526f4872dce83c6974cf6d5e71342636ee35e22c2caf672a64343d32e13d', 0x171de, 0x8000),
    ('experiments/tsl9-resident-range-random/evidence-v1.json', '07daa55f8e5ade337417688e385762c2176666a3a0df37a5bb3c5ebef511cd41', 0x433a8, 0x40000),
]

def digest(data):
    return hashlib.sha256(data).hexdigest()

def verify(app, sdk, evidence):
    if digest(app) != APP_HASH or digest(sdk) != SDK_HASH:
        raise ValueError('full binary hash')
    if int.from_bytes(sdk[0x38:0x3c], 'little') != 0x433a8:
        raise ValueError('candidate slot')
    for (path, pin, start, base), raw, binary in zip(EVIDENCE, evidence, (app, sdk)):
        if digest(raw) != pin:
            raise ValueError('evidence hash: ' + path)
        f = next(x for x in json.loads(raw)['selected_functions'] if x['start'] == start)
        pc = start
        for op in f['operations']:
            data = bytes.fromhex(op['bytes'])
            if op['addr'] != pc or binary[pc-base:pc-base+len(data)] != data:
                raise ValueError('instruction bytes')
            pc += len(data)
        if pc != f['end']:
            raise ValueError('function extent')
    if app[0x1720e-0x8000:0x17216-0x8000].hex() != 'b70704009c5f8297':
        raise ValueError('APP call sequence')

class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = (ROOT / APP).read_bytes()
        cls.sdk = (ROOT / SDK).read_bytes()
        cls.evidence = [(ROOT / row[0]).read_bytes() for row in EVIDENCE]

    def test_fixed_full_binaries_and_complete_functions(self):
        verify(self.app, self.sdk, self.evidence)

    def test_reject_binary_mutations_and_truncation(self):
        for which, pos in [('app', 0), ('app', 0x17214-0x8000), ('sdk', 0x38), ('sdk', 0x433d2-0x40000)]:
            with self.subTest(which=which, pos=pos):
                app, sdk = bytearray(self.app), bytearray(self.sdk)
                (app if which == 'app' else sdk)[pos] ^= 1
                with self.assertRaises(ValueError):
                    verify(app, sdk, self.evidence)
        for app, sdk in ((self.app[:-1], self.sdk), (self.app, self.sdk[:-1])):
            with self.assertRaises(ValueError):
                verify(app, sdk, self.evidence)

    def test_reject_modified_listing(self):
        for i in range(2):
            evidence = self.evidence.copy()
            evidence[i] += b' '
            with self.assertRaises(ValueError):
                verify(self.app, self.sdk, evidence)

if __name__ == '__main__':
    unittest.main(verbosity=2)
