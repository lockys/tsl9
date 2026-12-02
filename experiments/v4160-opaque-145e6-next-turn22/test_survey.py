import json
import subprocess
import sys
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name('survey.py')


class SurveyTest(unittest.TestCase):
    def test_normal_and_optimized(self):
        for flags in (['-B'], ['-O', '-B']):
            with self.subTest(flags=flags):
                run = subprocess.run([sys.executable, *flags, str(SCRIPT)],
                                     capture_output=True, text=True, check=False)
                self.assertEqual(run.returncode, 1, run.stderr)
                result = json.loads(run.stdout)
                self.assertFalse(result['passed'])
                self.assertTrue(result['bounded_checks_passed'], result)
                self.assertEqual(result['mutation_checks'], 9)
                self.assertEqual(result['slice'], 'ef307fcc22579256')
                self.assertEqual(result['slice_after'], result['slice'])
                self.assertEqual(result['sha256_before'], result['sha256_after'])
                self.assertEqual([x['pc'] for x in result['instructions']],
                                 ['0x145e2', '0x145e6', '0x145e8'])


if __name__ == '__main__':
    unittest.main()
