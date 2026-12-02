import contextlib
import io
import json
import subprocess
import sys
import unittest
from unittest.mock import patch
import probe

class ProbeTests(unittest.TestCase):
    def test_evidence_and_mutations(self):
        data, errors = probe.snapshot()
        self.assertEqual(errors, {})
        self.assertEqual(probe.analyze(data)['hex'], probe.WINDOW.hex())
        self.assertIn('five', probe.self_test(data))
        for name in probe.PINS:
            damaged = dict(data)
            damaged[name] = data[name] + b'X'
            with self.assertRaises(ValueError):
                probe.analyze(damaged)

    def test_independent_snapshot_failures(self):
        data, errors = probe.snapshot()
        self.assertFalse(errors)
        for first, second in [(({}, {'pre': 'missing'}), (data, {})),
                              ((data, {}), ({}, {'post': 'missing'}))]:
            out = io.StringIO()
            with patch.object(probe, 'snapshot', side_effect=[first, second]), patch.object(sys, 'argv', ['probe']), contextlib.redirect_stdout(out):
                self.assertEqual(probe.main(), 1)
            result = json.loads(out.getvalue())
            self.assertFalse(result['passed'])
            self.assertFalse(result['prepost']['identical'])
            self.assertTrue(result['prepost']['before_errors'] or result['prepost']['after_errors'])

    def test_cli_all_paths(self):
        for args in ([], ['--self-test'], ['--bad']):
            proc = subprocess.run([sys.executable, '-B', probe.__file__, *args], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 1)
            result = json.loads(proc.stdout)
            self.assertFalse(result['passed'])
            self.assertFalse(result['model_complete'])
            self.assertTrue(result['prepost']['identical'])
            self.assertEqual('error' in result, bool(args == ['--bad']))

if __name__ == '__main__':
    unittest.main()
