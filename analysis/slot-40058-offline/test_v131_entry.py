"""Conditional branch arithmetic checks; no ISA execution or hardware access."""
import importlib.util
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('pinned', ROOT / 'analysis/slot-40058-offline/verify.py')
pinned = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pinned)
MASK = 0xffffffff


def entry(task, count, clock, d, scale, modulus, quotient):
    """quotient stands for the unresolved normal return of 0x6df1a."""
    if task >= count or not clock:
        return 'reject-entry'
    product = (scale * d + 800) & 0xffffffffffffffff
    bound = (modulus - 30000000) & MASK
    return ('continue' if quotient(product, 1600) <= bound else 'reject-bound')


class EntryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mem = pinned.audit.load(pinned.audit.BASE / pinned.audit.MAPS['v131'][0], pinned.audit.MAPS['v131'][1])
        evidence = json.loads((ROOT / 'experiments/tsl9-resident-state8-service/evidence-v1.json').read_text())
        cls.ops = next(f['operations'] for f in evidence['selected_functions'] if f['start'] == 0x43728)

    def test_full_listing_bytes_and_negative(self):
        pinned.check(self.mem, 'v131')
        pos = 0x43728
        for op in self.ops:
            self.assertEqual(op['addr'], pos)
            raw = bytes.fromhex(op['bytes'])
            self.assertEqual(len(raw), op['size'])
            self.assertEqual(pinned.audit.read(self.mem, pos, len(raw)), raw)
            pos += len(raw)
        self.assertEqual(pos, 0x43874)
        for address in range(0x43728, 0x43874):
            for missing in (False, True):
                changed = self.mem.copy()
                if missing:
                    del changed[address]
                else:
                    changed[address] ^= 1
                with self.assertRaises(ValueError):
                    pinned.check(changed, 'v131')

    def test_task_and_clock_gates(self):
        forbidden = lambda *_: self.fail('helper must not be reached')
        for task, count, clock in [(0, 0, 1), (3, 3, 1), (255, 255, 1), (0, 1, 0)]:
            self.assertEqual(entry(task, count, clock, 80, 1, 30000001, forbidden), 'reject-entry')
        self.assertEqual(entry(254, 255, 1, 80, 1, 30000001, lambda *_: 1), 'continue')

    def test_full_width_d_and_unsigned_bound(self):
        seen = []
        def helper(n, denominator):
            seen.append((n, denominator))
            return 1
        self.assertEqual(entry(0, 1, 1, 0x10001, 0xffff, 30000001, helper), 'continue')
        self.assertEqual(seen, [(0xffff * 0x10001 + 800, 1600)])
        self.assertEqual(entry(0, 1, 1, 80, 1, 30000001, lambda *_: 2), 'reject-bound')
        self.assertEqual(entry(0, 1, 1, 80, 1, 0, lambda *_: MASK - 30000000), 'continue')
        self.assertEqual(entry(0, 1, 1, 80, 1, 0, lambda *_: MASK - 30000000 + 2), 'reject-bound')

    def test_both_app_calls_are_independent(self):
        # Candidate entry can reject the first invocation while the second uses fresh values.
        reject = entry(2, 2, 1, 0x10001, 1, 30000001, lambda *_: 0)
        accept = entry(1, 2, 1, 80, 1, 30000001, lambda *_: 0)
        self.assertEqual((reject, accept), ('reject-entry', 'continue'))

if __name__ == '__main__':
    unittest.main(verbosity=2)
