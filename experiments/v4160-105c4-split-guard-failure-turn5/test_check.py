import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest

import check


class SectionModelTests(unittest.TestCase):
    def test_actual_pinned_baselines(self):
        result = check.run()
        self.assertTrue(result['model_checks_passed'], result)
        self.assertFalse(result['passed'])
        self.assertEqual(set(result['modes']), {'c', 'cpp'})

    def test_missing_and_different_fresh_copy(self):
        for mode in ('c', 'cpp'):
            with self.subTest(mode=mode):
                origin = check.inventory((check.BASE / mode / 'origin/unit.o').read_bytes())
                curated = check.inventory((check.BASE / mode / 'curated/unit.o').read_bytes())
                check.compare(origin, curated, mode)
                split = copy.deepcopy(curated)
                split.remove(next(x for x in split if x['name'] == check.TARGET))
                with self.assertRaisesRegex(ValueError, '^' + check.ERROR + mode + '$'):
                    check.compare(origin, split, mode)
                fresh = copy.deepcopy(curated)
                target = next(x for x in fresh if x['name'] == check.TARGET)
                target['raw'] = bytes([target['raw'][0] ^ 1]) + target['raw'][1:]
                with self.assertRaisesRegex(ValueError, '^' + check.ERROR + mode + '$'):
                    check.compare(origin, fresh, mode)
                self.assertEqual(curated, origin)

    def test_invalid_input_and_pin(self):
        with self.assertRaises(ValueError) as invalid_elf:
            check.inventory(b'bad')
        self.assertEqual(str(invalid_elf.exception), 'invalid ELF')
        with self.assertRaises(ValueError) as pin_mismatch:
            check.static_guard(check.SCRIPT.read_bytes() + b'\n')
        self.assertEqual(str(pin_mismatch.exception), 'verifier pin mismatch')

    def test_cli_false_in_both_modes(self):
        for flags in ([], ['-O']):
            proc = subprocess.run([sys.executable, '-B', *flags, str(Path(check.__file__))], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 1, proc.stderr)
            self.assertFalse(json.loads(proc.stdout)['passed'])
            self.assertTrue(json.loads(proc.stdout)['model_checks_passed'])


if __name__ == '__main__':
    unittest.main()
