import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

HERE = Path(__file__).resolve().parent


class BoundaryTests(unittest.TestCase):
    def test_discarded_successor_fails_closed(self):
        result = subprocess.run([sys.executable, '-B', *(['-O'] if sys.flags.optimize else []),
                                 str(HERE / 'boundary_probe.py')],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120,
                                env=os.environ.copy())
        self.assertEqual(result.returncode, 1)
        report = json.loads(result.stdout)
        self.assertIs(report['passed'], False)
        self.assertIs(report['selected_checks_passed'], False)
        self.assertIn('relocation refers to a symbol in a discarded section: '
                      'tsl9_feature_state_records_block_105e8', report['error'])


if __name__ == '__main__':
    unittest.main()
