#!/usr/bin/env python3
"""Offline regression checks; run with python -B test_verify.py."""
import contextlib
import io
import json
import unittest
from unittest.mock import patch
from pathlib import Path

import verify


class Regression(unittest.TestCase):
    def invoke_with_read_override(self, override):
        read = Path.read_bytes
        def replacement(path):
            data = read(path)
            return override(path, data)
        output = io.StringIO()
        with patch.object(Path, 'read_bytes', replacement), contextlib.redirect_stdout(output):
            status = verify.main()
        return status, json.loads(output.getvalue())

    def test_manifest_profile_mutations_are_visible_for_both_languages(self):
        def override(path, data):
            if path == verify.ROOT/'src/source-build-manifest.json':
                build = json.loads(data)
                for mode in ('c', 'cpp'):
                    build['code_profiles']['queue-consumer-a0-a5'][mode].append('-DPROFILE_CHANGED')
                return json.dumps(build).encode()
            return data
        status, report = self.invoke_with_read_override(override)
        self.assertEqual(status, 1)
        self.assertFalse(report['passed'])
        self.assertTrue(report['complete'], report.get('error'))
        for mode in ('c', 'cpp'):
            comparison = report['modes'][mode]['profile_comparison']
            self.assertFalse(comparison['receipt_exact_match'])
            self.assertFalse(comparison['owner_exact_match'])
            self.assertFalse(comparison['candidate_exact_match'])
            self.assertTrue(comparison['manifest_vs_receipt_delta'])
            self.assertTrue(comparison['blocker'])

    def test_changed_leaf_fails_pin_before_compilation(self):
        leaf = verify.ROOT/'experiments/v4160-new-leaf-turn/leaf.c'
        status, report = self.invoke_with_read_override(lambda path, data: data+b'\n' if path == leaf else data)
        self.assertEqual(status, 1)
        self.assertFalse(report['passed'])
        self.assertFalse(report['complete'])
        self.assertIn('input pin: experiments/v4160-new-leaf-turn/leaf.c', report['error'])


if __name__ == '__main__':
    unittest.main()
