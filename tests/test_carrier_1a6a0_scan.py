import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('carrier_scan', Path(__file__).resolve().parents[1] / 'scripts/scan-carrier-1a6a0.py')
s = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s)


def pair(target, pc=0x8000, upper=0x17, low=0x13, rs=5):
    delta = (target - pc if upper == 0x17 else target) & 0xffffffff
    high = (delta + 0x800) & 0xfffff000
    imm = (delta - high) & 0xfff
    return (high | (5 << 7) | upper).to_bytes(4, 'little') + ((imm << 20) | (rs << 15) | (5 << 7) | low).to_bytes(4, 'little')


class ScanTests(unittest.TestCase):
    def test_pair_boundaries_and_sign_extension(self):
        for target, count in [(s.START-1, 0), (s.START, 1), (s.STOP-1, 1), (s.STOP, 0)]:
            for upper in (0x17, 0x37):
                result = s.scan(pair(target, upper=upper))['pairs']
                self.assertEqual(len(result), count)
                if result:
                    self.assertEqual(result[0]['target'], target)

    def test_load_and_wrong_register(self):
        self.assertEqual(len(s.scan(pair(s.START, low=3))['pairs']), 1)
        self.assertEqual(s.scan(pair(s.START, rs=6))['pairs'], [])

    def test_unaligned_literal_and_edges(self):
        data = b'\xff' + s.START.to_bytes(4, 'little')
        self.assertIn({'pc': 0x8001, 'value': s.START}, s.scan(data)['literals'])
        self.assertEqual(s.scan(s.STOP.to_bytes(4, 'little'))['literals'], [])
        self.assertEqual(s.scan(b'\x00'*3), {'pairs': [], 'literals': []})

    def test_original_identity_and_existing_direct_read_envelope(self):
        import hashlib
        data = s.IMAGE.read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(), s.SHA256)
        self.assertEqual(len(data), s.END-s.BASE)
        # Existing audit proves base + 16*mode + nibble, not mode reachability.
        self.assertEqual(data[0xcf4e-s.BASE:0xcf56-s.BASE].hex(), '97d700009387a712')
        self.assertTrue(0x1a078 <= s.START < s.STOP <= 0x1b078)
        findings = s.scan(data)
        self.assertEqual(findings['pairs'], [{'pc': 0x1451c, 'second_pc': 0x14520,
            'target': 0x1a6a4, 'high': 'auipc', 'low': 'addi', 'raw': '1767000013078718'}])
        self.assertEqual(findings['literals'], [])
        self.assertEqual(data[0x14514-s.BASE:0x1452e-s.BASE].hex(),
                         '04001147e360f7b817670000130787188a07ba979c43ba978287')
        table = data[0x1a6a4-s.BASE:0x1a6b8-s.BASE]
        self.assertEqual([0x1a6a4 + int.from_bytes(table[i:i+4], 'little', signed=True)
                          for i in range(0, 20, 4)],
                         [0x1452e, 0x1453e, 0x1454a, 0x1473e, 0x14748])
        self.assertEqual(data[0x1a6a0-s.BASE:0x1a6a4-s.BASE], bytes(4))


if __name__ == '__main__':
    unittest.main()
