"""Synthetic fault composition only; no target execution or fault claims."""
import runpy
import unittest

prefix = runpy.run_path('scripts/rf_tx_copy_fault_prefix.py')['copy_prefix']
snapshot = runpy.run_path('scripts/rf_tx_copy_model.py')['tx_copy']


class FaultPrefixTests(unittest.TestCase):
    def test_normal_finish_matches_snapshot_including_overlap(self):
        for p in range(10, 15):
            for source in range(8, 18):
                for length in range(6):
                    memory = {a: (a * 17) & 255 for a in range(8, 25)}
                    result = prefix(memory, p, source, length, 0x123)
                    self.assertIsNone(result.fault)
                    self.assertEqual(result.memory, snapshot(memory, p, source, length, 0x123))
                    self.assertEqual(result.offset, length)
                    self.assertEqual(len(result.stores), length + 2)

    def test_faults_preserve_completed_stores_and_load_register(self):
        memory = {10: 0, 11: 0, 12: 0, 13: 0, 20: 41, 21: 42}
        cases = [(10, ('store', 10), (), 0, None),
                 (11, ('store', 11), ((10, 7),), 0, None),
                 (20, ('load', 20), ((10, 7), (11, 2)), 0, None),
                 (12, ('store', 12), ((10, 7), (11, 2)), 0, 41),
                 (21, ('load', 21), ((10, 7), (11, 2), (12, 41)), 1, 41),
                 (13, ('store', 13), ((10, 7), (11, 2), (12, 41)), 1, 42)]
        for missing, fault, stores, offset, register in cases:
            before = {a: b for a, b in memory.items() if a != missing}
            saved = before.copy()
            with self.subTest(missing=missing):
                result = prefix(before, 10, 20, 2, 7)
                expected = saved.copy()
                for address, value in stores:
                    expected[address] = value
                self.assertEqual((result.fault, result.stores, result.offset, result.byte_register),
                                 (fault, stores, offset, register))
                self.assertEqual(result.memory, expected)
                self.assertEqual(before, saved)
                with self.assertRaises(ValueError):
                    snapshot(before, 10, 20, 2, 7)

    def test_forward_overlap_and_prevalidation(self):
        memory = {10: 1, 11: 2, 12: 3, 13: 4, 14: 5}
        result = prefix(memory, 10, 11, 4, 9)  # forward overlap propagates header; last store unmapped
        self.assertEqual(result.fault, ('store', 15))
        self.assertEqual(result.stores, ((10, 9), (11, 4), (12, 4), (13, 4), (14, 4)))
        self.assertEqual(result.byte_register, 4)
        for invalid in (True, -1, 256, None):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                prefix({10: 0, 99: invalid}, 10, 20, 0, 1)
        with self.assertRaises(ValueError):
            prefix({True: 0}, 10, 20, 0, 1)


if __name__ == '__main__':
    unittest.main()
