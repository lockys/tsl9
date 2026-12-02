#!/usr/bin/env python3
"""Offline owner-selection tests; no target execution."""
import copy
import json
import runpy
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
verify = runpy.run_path(str(HERE / 'verify.py'))
manifest = json.loads((HERE.parents[1] / 'src/source-manifest.json').read_bytes())


class OwnerTests(unittest.TestCase):
    def test_actual_owner(self):
        owner = verify['owner_unit'](manifest)
        self.assertEqual(owner['name'], 'feature-state-records')
        self.assertEqual(owner['profile'], 'queue-consumer-a0-a5')
        generator = runpy.run_path(str(HERE.parents[1] / 'scripts/verify-curated-source.py'))
        for mode in ('c', 'cpp'):
            self.assertEqual(generator['flags'](owner, mode),
                             generator['flags']({'profile': 'queue-consumer-a0-a5'}, mode))

    def test_wrong_owner_profile_rejected_even_if_queue_consumer_unchanged(self):
        mutant = copy.deepcopy(manifest)
        owner = next(x for x in mutant['native_units'] if x['name'] == 'feature-state-records')
        owner['profile'] = 'clock-query'
        self.assertTrue(any(x['name'] == 'queue-consumer' and x['profile'] == 'queue-consumer-a0-a5'
                            for x in mutant['native_units']))
        with self.assertRaisesRegex(ValueError, '^manifest owner profile$'):
            verify['owner_unit'](mutant)

    def test_duplicate_owner_rejected(self):
        mutant = copy.deepcopy(manifest)
        mutant['native_units'].append(copy.deepcopy(verify['owner_unit'](mutant)))
        with self.assertRaisesRegex(ValueError, '^manifest owner uniqueness$'):
            verify['owner_unit'](mutant)


if __name__ == '__main__':
    unittest.main()
