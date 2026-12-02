#!/usr/bin/env python3
"""Offline inventory regression checks; set TSL9_BASELINE to the saved baseline."""
import copy
import json
import os
from pathlib import Path
import runpy
import unittest
from unittest.mock import patch

import survey_tx as survey


class SurveyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.baseline = Path(os.environ['TSL9_BASELINE'])
        cls.result = survey.survey(cls.baseline)
        cls.ELF = runpy.run_path(str(survey.bridge.aggregate.PARSER))['ELF']
        cls.mapping = json.loads((survey.ROOT / 'src/compact-layout.json').read_bytes())

    def test_pinned_saved_aggregates(self):
        for case in self.result['cases'].values():
            self.assertEqual(len(case['sections']), 13)
            self.assertEqual(len(case['incoming']), 8)
            self.assertEqual(len(case['internal']), 9)
            self.assertEqual(len(case['outgoing']), 0)
            self.assertEqual({r['symbol']['name'] for r in case['incoming']},
                             {'tsl9_filter_external_8a56'})
            self.assertEqual(len([s for s in case['symbols'] if s['info'] >> 4 == 1]), 13)

    def test_wrong_full_hash_rejected(self):
        pins = dict(survey.PINS)
        key = next(iter(pins))
        pins[key] = '0' * 64
        with patch.object(survey, 'PINS', pins), self.assertRaisesRegex(ValueError, 'identity mismatch'):
            survey.survey(self.baseline)

    def test_missing_and_overlapping_sections_rejected(self):
        name = next(iter(survey.PINS))
        original = self.ELF(self.baseline / name)
        rows = survey.bridge.selected.inventory.plan(original.sections, self.mapping)['selected']
        rows = [r for r in rows if r['start'] < survey.HI and r['start'] + r['size'] > survey.LO]
        for broken in (rows[:-1], [dict(r) for r in rows]):
            if len(broken) == 13:
                broken[1]['start'] -= 1
            with patch.object(survey.bridge.selected.inventory, 'plan', return_value={'selected': copy.deepcopy(broken)}):
                with self.assertRaisesRegex(ValueError, 'partition'):
                    survey.inventory(original, self.mapping)


if __name__ == '__main__':
    unittest.main()
