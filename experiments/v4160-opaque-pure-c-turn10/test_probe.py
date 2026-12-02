#!/usr/bin/env python3
"""Regression checks for the offline probe and its local source pin."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


class ProbeTest(unittest.TestCase):
    def run_probe(self, probe, optimized):
        args = [sys.executable, '-B']
        if optimized:
            args.append('-O')
        result = subprocess.run(args + [str(probe)], capture_output=True, text=True, timeout=180)
        self.assertEqual(result.returncode, 1, result.stderr)
        return json.loads(result.stdout)

    def test_baseline_and_source_pin(self):
        for optimized in (False, True):
            with self.subTest(optimized=optimized):
                report = self.run_probe(HERE / 'probe.py', optimized)
                self.assertIs(report['bounded_checks_passed'], True, report)
                self.assertIs(report['passed'], False)
                with tempfile.TemporaryDirectory() as tmp:
                    directory = Path(tmp)
                    (directory / 'probe.py').write_bytes((HERE / 'probe.py').read_bytes())
                    source = (HERE / 'model.c').read_bytes()
                    self.assertEqual(source.count(b'frame[39 + i]'), 1)
                    self.assertEqual(source.count(b'out->a1 = 5;'), 1)
                    mutated = source.replace(b'out->a1 = 5;', b'out->a1 = 6;')
                    self.assertIn(b'frame[39 + i]', mutated)
                    (directory / 'model.c').write_bytes(mutated)
                    report = self.run_probe(directory / 'probe.py', optimized)
                    self.assertIs(report['bounded_checks_passed'], False)
                    self.assertIs(report['passed'], False)
                    self.assertEqual(report['error'], 'model.c source pin mismatch')


if __name__ == '__main__':
    unittest.main()
