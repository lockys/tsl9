"""Boundaries and pinned-byte mutation checks; no hardware or ISA execution."""
import importlib.util
from pathlib import Path
import unittest
import scaling_model as m

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('pinned', ROOT / 'analysis/slot-40058-offline/verify.py')
pinned = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pinned)


class ScalingTests(unittest.TestCase):
    def test_app_domain_and_carry(self):
        values = set()
        for s in range(15):
            div = 1001 if s <= 1 else 2001 if s == 2 else 5001
            for r in range(div):
                d = m.app_d(s, r, 1)
                values.add(d)
                self.assertLessEqual(d, 104000)
                self.assertEqual(m.helper_args(d, 65535)[:2],
                                 ((d * 65535 + 800) & m.MASK, (d * 65535 + 800) >> 32))
            self.assertEqual(m.app_d(s, 0, 0), m.app_d(s, m.MASK, 0))
        self.assertEqual(max(values), 104000)
        self.assertEqual(m.app_d(14, 5000, 1), 104000)
        # First APP-reachable low-word multiply/add carry for maximal scale.
        ds = sorted(values)
        edge = next(d for d in ds if d * 65535 + 800 > m.MASK)
        before = ds[ds.index(edge) - 1]
        self.assertLessEqual(before * 65535 + 800, m.MASK)
        self.assertGreater(edge * 65535 + 800, m.MASK)
        self.assertEqual(m.helper_args(edge, 65535)[1], 1)

    def test_rounding_carry_and_bound(self):
        for d in (0, 1, 65536, 0xffffffff):
            for scale in (0, 1, 65534, 65535):
                n = d * scale + 800
                self.assertEqual(m.helper_args(d, scale), (n & m.MASK, n >> 32, 1600, 0))
        self.assertEqual(m.helper_args(0xffffffff, 1)[:2], (799, 1))
        for mod in (0, 29999999, 30000000, 30000001, m.MASK):
            bound = (mod - 30000000) & m.MASK
            self.assertTrue(m.bound_accept(mod, bound))
            if bound < m.MASK:
                self.assertFalse(m.bound_accept(mod, bound + 1))

    def test_deadline_single_subtraction(self):
        self.assertEqual(m.deadline(9, 1, 10), 0)
        self.assertEqual(m.deadline(8, 1, 10), 9)
        self.assertEqual(m.deadline(m.MASK, 1, 10), 0xfffffff6)
        self.assertEqual(m.deadline(100, 0, 10), 90)  # not modulo
        self.assertEqual(m.deadline(1, 1, 0), 2)

    def test_pinned_candidate_mutations(self):
        mem = pinned.audit.load(pinned.audit.BASE / pinned.audit.MAPS['v131'][0], pinned.audit.MAPS['v131'][1])
        pinned.check(mem, 'v131')
        for address in range(0x43778, 0x43804):
            for delete in (False, True):
                changed = mem.copy()
                if delete:
                    del changed[address]
                else:
                    changed[address] ^= 1
                with self.assertRaises(ValueError):
                    pinned.check(changed, 'v131')

if __name__ == '__main__':
    unittest.main(verbosity=2)
