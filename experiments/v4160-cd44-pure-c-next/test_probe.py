import tempfile
import unittest
from pathlib import Path
import probe


class DecodeTests(unittest.TestCase):
    def test_reference_and_candidate(self):
        original = probe.decode(bytes.fromhex('17f5ff1f0345251e8280'), 0xcd44)
        candidate = probe.decode(bytes.fromhex('37c50020034565f28280'), 0xcd44)
        self.assertEqual(original['target'], '0x2000bf26')
        self.assertEqual(candidate['target'], original['target'])
        self.assertNotEqual(original['address_instruction'], candidate['address_instruction'])
        self.assertEqual(candidate['return'], 'c.jr ra')

    def test_wrong_load_width_and_return_rejected(self):
        for code in ('37c50020032565f28280', '37c50020034565f20100', '37c50020'):
            with self.subTest(code=code), self.assertRaises(ValueError):
                probe.decode(bytes.fromhex(code), 0xcd44)

    def test_candidate_validation_rejects_wrong_target(self):
        for code, accepted in (('37c50020034565f28280', True), ('37c50020034575f28280', False)):
            result = {'decoded': probe.decode(bytes.fromhex(code), 0xcd44)}
            if accepted:
                probe.validate_candidate(result)
            else:
                with self.assertRaisesRegex(ValueError, 'candidate target'):
                    probe.validate_candidate(result)

    def test_changed_helper_is_not_executed(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'helper.py'
            marker = Path(d) / 'executed'
            path.write_text('open(%r, "w").close()' % str(marker))
            with self.assertRaisesRegex(ValueError, 'elf helper identity'):
                probe.load_helper(path)
            self.assertFalse(marker.exists())

    def test_pc_relative_reference_is_layout_dependent(self):
        self.assertEqual(probe.decode(bytes.fromhex('17f5ff1f0345251e8280'), 0xcd48)['target'], '0x2000bf2a')
        self.assertEqual(probe.decode(bytes.fromhex('37c50020034565f28280'), 0xcd48)['target'], '0x2000bf26')


if __name__ == '__main__':
    unittest.main()
