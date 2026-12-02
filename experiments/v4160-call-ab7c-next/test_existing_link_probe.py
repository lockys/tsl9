import tempfile
import unittest
from pathlib import Path
import existing_link_probe as probe


class ExistingLinkTests(unittest.TestCase):
    def test_placed_and_negative_controls(self):
        with tempfile.TemporaryDirectory() as d:
            work = Path(d)
            for mode in ('c', 'cpp'):
                result = probe.probe(mode, work)
                self.assertEqual(result['regions'], 10)
                self.assertEqual(len(bytes.fromhex(result['bytes'])), 72)
                with self.assertRaisesRegex(ValueError, 'BIN mismatch'):
                    probe.probe(mode, work, mutate=True)
                wrong = dict(probe.WITNESS)
                wrong['tsl9_state_leaf_entry_8202'] += 2
                with self.assertRaisesRegex(ValueError, 'BIN mismatch'):
                    probe.probe(mode, work, witness=wrong)
                with self.assertRaises(ValueError):
                    probe.probe(mode, work, witness={})
                with self.assertRaises(ValueError):
                    probe.probe(mode, work, omit=probe.NAMES[4])

    def test_compare_does_not_accept_short_inputs(self):
        with self.assertRaises(ValueError):
            probe.compare(b'', b'')


if __name__ == '__main__':
    unittest.main()
