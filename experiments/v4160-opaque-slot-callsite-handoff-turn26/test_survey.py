import hashlib
import json
import subprocess
import sys
import unittest

import survey


class EvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = survey.BIN.read_bytes()
        cls.pre = hashlib.sha256(cls.data).hexdigest()
        cls.addClassCleanup(cls.check_final_hash)

    @classmethod
    def check_final_hash(cls):
        if hashlib.sha256(survey.BIN.read_bytes()).hexdigest() != cls.pre or cls.pre != survey.SHA:
            raise AssertionError('reference hash changed or mismatched')

    def test_calls_and_mutations(self):
        for pc, (_, boundary) in survey.CALLS.items():
            self.assertTrue(survey.check_call(self.data, pc, boundary))
            self.assertFalse(survey.check_call(self.data, pc + 2, boundary))
            self.assertFalse(survey.check_call(self.data, pc, boundary + 2))
            original = int.from_bytes(self.data[pc-survey.BASE:pc-survey.BASE+4], 'little')
            self.assertEqual(survey.decode_jal(original, pc)[0], 1)
            self.assertNotEqual(survey.decode_jal(original ^ (1 << 7), pc)[0], 1)
            self.assertNotEqual(survey.decode_jal(original ^ (1 << 21), pc)[2], 0x82a8)
            self.assertNotEqual(survey.decode_jal(original, pc + 2)[2], 0x82a8)
            for bit in range(32):
                changed = bytearray(self.data)
                changed[pc-survey.BASE + bit // 8] ^= 1 << (bit % 8)
                self.assertFalse(survey.check_call(changed, pc, boundary), (hex(pc), bit))

    def test_window_bit_mutations(self):
        self.assertTrue(survey.check_windows(self.data))
        for pc, raw in survey.WINDOWS.items():
            for bit in range(len(raw) * 8):
                changed = bytearray(self.data)
                changed[pc-survey.BASE + bit // 8] ^= 1 << (bit % 8)
                self.assertFalse(survey.check_windows(changed), (hex(pc), bit))

    def test_cli_modes(self):
        for flags in (['-B'], ['-O', '-B']):
            p = subprocess.run([sys.executable, *flags, survey.__file__], capture_output=True, text=True)
            self.assertEqual(p.returncode, 1, p.stderr)
            result = json.loads(p.stdout)
            self.assertFalse(result['passed'])
            self.assertTrue(result['bounded_checks_passed'])
            self.assertEqual(result['sha256_pre'], survey.SHA)
            self.assertEqual(result['sha256_post'], survey.SHA)
            self.assertFalse(result['target_executed'])


if __name__ == '__main__':
    unittest.main()
