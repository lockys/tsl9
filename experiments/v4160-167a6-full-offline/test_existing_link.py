import tempfile
import unittest
from pathlib import Path
import existing_link as p


class ExistingLinkTests(unittest.TestCase):
    def test_link_and_controls(self):
        with tempfile.TemporaryDirectory() as d:
            for mode in ('c', 'cpp'):
                work = Path(d)
                result = p.probe(mode, work)
                self.assertEqual(len(result['regions']), 13)
                self.assertEqual(len(bytes.fromhex(result['bytes'])), 178)
                self.assertEqual(len(result['relocations']), 10)
                with self.assertRaisesRegex(ValueError, 'BIN mismatch'):
                    p.probe(mode, work, mutate=True)
                wrong = dict(p.WITNESS)
                wrong['tsl9_callback_dependencies_provider_155d0'] += 2
                with self.assertRaisesRegex(ValueError, 'wrong decoded target at 0x167d4'):
                    p.probe(mode, work, witness=wrong)
                with self.assertRaisesRegex(ValueError, 'undefined symbol: tsl9_callback_dependencies_provider_155d0'):
                    p.probe(mode, work, witness={})
                with self.assertRaisesRegex(ValueError, 'linked region missing/size tsl9_state_controls_block_16846'):
                    p.probe(mode, work, omit=p.NAMES[-1])

                candidate = bytearray.fromhex(result['bytes'])
                # Change the JAL immediate while preserving its opcode and rd.
                candidate[0x167d4 - p.STARTS[0] + 2] ^= 0x20
                with self.assertRaisesRegex(ValueError, 'wrong decoded target at 0x167d4'):
                    p.validate_targets(candidate)
                candidate = bytearray.fromhex(result['bytes'])
                # Change the branch immediate without changing its opcode.
                candidate[0x167cc - p.STARTS[0] + 1] ^= 0x01
                with self.assertRaisesRegex(ValueError, 'wrong decoded target at 0x167cc'):
                    p.validate_targets(candidate)

    def test_decode_negative_offsets_and_wrong_rd(self):
        self.assertEqual(p.decode(bytes.fromhex('eff0dfff'), 0x1000, 17), 0xffc)
        self.assertEqual(p.decode(bytes.fromhex('e30e00fe'), 0x1000, 16), 0xffc)
        # jal x0, -4 is not the required jal ra.
        with self.assertRaisesRegex(ValueError, 'expected jal ra'):
            p.decode(bytes.fromhex('6ff0dfff'), 0x1000, 17)

    def test_short_compare(self):
        with self.assertRaises(ValueError):
            p.compare(b'', b'')


if __name__ == '__main__':
    unittest.main()
