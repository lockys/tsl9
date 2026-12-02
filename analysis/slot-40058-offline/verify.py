"""Offline pinned-byte and mutation checks, not an ISA or hardware test."""
import hashlib
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('audit', ROOT / 'scripts/audit-resident-candidates.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)
spec = importlib.util.spec_from_file_location('flow', ROOT / 'analysis/slot-40038-offline/check_flow.py')
flow = importlib.util.module_from_spec(spec)
spec.loader.exec_module(flow)

PROFILES = {
    'v131': (0x433a8, 0x43728, '8904d50d1266850605a200c20d7a9053aa94304a7340e4f0d072dfaf12aed5bc'),
    'v140': (0x43434, 0x437b4, '334dfdb9f90b5f7cc9f5bf0712c5928045c652e58b752a22f4b3d0595c5056d4'),
}

def check(memory, profile):
    rand, target, digest = PROFILES[profile]
    for slot, expected in ((0x40038, rand), (0x40058, target)):
        if int.from_bytes(audit.read(memory, slot, 4), 'little') != expected:
            raise ValueError('slot mismatch')
    if hashlib.sha256(audit.read(memory, target, 332)).hexdigest() != digest:
        raise ValueError('target bytes mismatch')

class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = flow.APP.read_bytes()
        if hashlib.sha256(cls.app).hexdigest() != flow.APP_HASH:
            raise ValueError('APP identity')
        cls.memories = {name: audit.load(audit.BASE / path, pin)
                        for name, (path, pin) in audit.MAPS.items()}

    def test_original(self):
        flow.check(self.app, self.memories['v131'])
        for name, mem in self.memories.items():
            check(mem, name)

    def test_mutations_and_absent_bytes(self):
        for name, mem in self.memories.items():
            _, target, _ = PROFILES[name]
            for address in (*range(0x40038, 0x4003c), *range(0x40058, 0x4005c), *range(target, target + 332)):
                for missing in (False, True):
                    changed = mem.copy()
                    if missing:
                        del changed[address]
                    else:
                        changed[address] ^= 1
                    with self.subTest(profile=name, address=hex(address), missing=missing), self.assertRaises(ValueError):
                        check(changed, name)
        for i in range(len(flow.APP_CODE)):
            changed = bytearray(self.app)
            changed[0x171de - 0x8000 + i] ^= 1
            with self.assertRaises(ValueError):
                flow.check(changed, self.memories['v131'])
        with self.assertRaises(ValueError):
            flow.check(self.app[:0x172b5 - 0x8000], self.memories['v131'])

if __name__ == '__main__':
    unittest.main(verbosity=2)
