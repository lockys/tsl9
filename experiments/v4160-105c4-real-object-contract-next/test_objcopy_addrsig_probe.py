#!/usr/bin/env python3
"""Real local objcopy reproduction and fail-closed controls."""
import os
from pathlib import Path
import tempfile
import unittest

import objcopy_addrsig_probe as probe

BASELINE = Path(os.environ.get('TSL9_AGGREGATE_BASELINE',
    r'C:\Users\locky\AppData\Local\Temp\tsl9-105c4-aggregate-baseline-3a37d4ba86d6482b9402d3b0ae4080db'))


class ObjcopyProbeTests(unittest.TestCase):
    def test_actual_reproduction(self):
        report = probe.experiment(BASELINE)
        self.assertFalse(report['passed'])
        self.assertFalse(report['flashable'])
        self.assertEqual(set(report['cases']), {m + '/' + u for m in ('c', 'cpp')
                                               for u in ('adc', 'resident-memory')})
        for name, case in report['cases'].items():
            with self.subTest(case=name):
                self.assertTrue(case['fresh_localized_equals_saved'])
                obs = case['observations']
                for variant in ('source', 'plain', 'localized', 'saved'):
                    self.assertEqual(obs[variant]['size'], 0)
                self.assertEqual(obs['source']['link_status'], 'linked')
                self.assertEqual(obs['plain']['link_status'], 'linked')
                self.assertEqual(obs['localized']['link_status'], 'unlinked')
                self.assertEqual(obs['saved']['link_status'], 'unlinked')
                self.assertEqual(obs['localized']['link_index'], 0)
                self.assertEqual(obs['unmatched']['link_status'], 'linked')
                for helper in probe.HELPERS:
                    self.assertEqual(obs[helper]['link_status'], 'unlinked')
                    self.assertEqual(obs[helper]['helper_bindings'],
                                     {name: 0 if name == helper else 1 for name in probe.HELPERS})
                self.assertEqual(obs['source']['helper_bindings'], {name: 1 for name in probe.HELPERS})
                self.assertEqual(obs['unmatched']['helper_bindings'], {name: 1 for name in probe.HELPERS})
                self.assertEqual(obs['localized']['helper_bindings'], {name: 0 for name in probe.HELPERS})

    def test_rejects_tool_digest_and_missing_baseline(self):
        saved = probe.OBJCOPY_SHA
        try:
            probe.OBJCOPY_SHA = '0' * 64
            with self.assertRaisesRegex(ValueError, 'objcopy missing or digest mismatch'):
                probe.experiment(BASELINE)
        finally:
            probe.OBJCOPY_SHA = saved
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaisesRegex(ValueError, 'missing baseline unit'):
                probe.experiment(Path(temp))


if __name__ == '__main__':
    unittest.main()
