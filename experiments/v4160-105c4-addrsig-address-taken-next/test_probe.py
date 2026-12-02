import copy
import json
from pathlib import Path
import runpy
import subprocess
import sys
import unittest

HERE = Path(__file__).resolve().parent
M = runpy.run_path(str(HERE / 'probe.py'))

class ExperimentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reports = []
        for flags in (['-B'], ['-OB']):
            p = subprocess.run([sys.executable, *flags, str(HERE / 'probe.py')], capture_output=True, timeout=180)
            if p.returncode:
                raise RuntimeError('probe failed closed')
            cls.reports.append(json.loads(p.stdout))

    def test_profiles_and_controls(self):
        self.assertEqual(self.reports[0], self.reports[1])
        r = self.reports[0]
        self.assertTrue(r['observation_complete'])
        for case in r['cases'].values():
            self.assertEqual(set(case), {'original', 'baseline', 'address_taken', 'wrong_symbol', 'negative'})
            self.assertTrue(all(case[k]['code_matches_reference'] for k in ('original', 'baseline', 'address_taken', 'wrong_symbol')))
            self.assertFalse(case['negative']['code_matches_reference'])
            for k in case:
                self.assertEqual(case[k]['addrsig_link'], case[k]['symtab'])
            self.assertTrue(case['baseline']['provider_in_addrsig'])
            self.assertTrue(case['wrong_symbol']['provider_in_addrsig'])
            self.assertEqual(case['address_taken']['data_sections_new_vs_original'][0]['size'], 4)
            self.assertEqual(case['address_taken']['relocations'][0]['symbol'], M['load'](M['PRIOR'], M['PRIOR_HASH'])[0]['NAME'])
            self.assertEqual(case['wrong_symbol']['relocations'][0]['symbol'], 'other_leaf')

    def test_strict_adapter_rejects_bad_link(self):
        prior, _ = M['load'](M['PRIOR'], M['PRIOR_HASH'])
        adapter, _ = M['load'](M['ADAPTER'])
        # Synthetic malformed parsed records must be rejected even with optimization.
        with self.assertRaises(ValueError):
            adapter['identities']({'sha256': '0'*64, 'sections': [], 'symbols': [], 'addrsig': {'link': 0}, 'symtab_index': 0})
        with self.assertRaises(ValueError):
            prior['inspect'](b'not an ELF')

if __name__ == '__main__':
    unittest.main()
