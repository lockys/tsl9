import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
import check


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = check.BIN.read_bytes()

    def test_original_and_mutations(self):
        result = check.inspect(self.data)
        self.assertEqual(result['target'], 0x14056)
        self.assertEqual((result['walk_2byte'], result['walk_4byte']), (74, 74))
        # Change an actual 32-bit instruction's length bits to compressed.
        steps = check.walk(self.data, check.ENTRY, check.PC)
        pc = next(p for p, n in steps if n == 4)
        changed = bytearray(self.data)
        changed[pc-check.BASE] &= 0xfc
        self.assertNotEqual(check.walk(changed, check.ENTRY, check.PC), steps)
        changed = bytearray(self.data)
        changed[check.PC-check.BASE+2] ^= 0x20
        with self.assertRaises(ValueError):
            check.inspect(changed)
        with self.assertRaises(ValueError):
            check.inspect(self.data, check.ENTRY + 2)
        with self.assertRaises(ValueError):
            check.walk(self.data, check.ENTRY + 1, check.PC)
        with self.assertRaises(ValueError):
            check.walk(self.data, check.ENTRY, check.BASE + len(self.data))

    def test_pre_and_post_failure_no_partial(self):
        altered = bytearray(self.data)
        altered[0] ^= 1
        for reads in ([bytes(altered)], [self.data, bytes(altered)]):
            with patch.object(Path, 'read_bytes', side_effect=reads):
                result = check.run(check.BIN)
            self.assertFalse(result['passed'])
            self.assertFalse(result['boundary_checks_passed'])
            self.assertNotIn('candidate', result)

    def test_cli_both_modes(self):
        script = str(Path(check.__file__))
        for flag in ([], ['-O']):
            proc = subprocess.run([sys.executable, *flag, script], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 1)
            result = json.loads(proc.stdout)
            self.assertFalse(result['passed'])
            self.assertTrue(result['boundary_checks_passed'])


if __name__ == '__main__':
    unittest.main()
