import copy
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('probe', Path(__file__).with_name('probe.py'))
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


class ActualBuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = probe.run()

    def test_status_and_baseline_accounting(self):
        r = self.result
        self.assertNotIn('error', r)
        self.assertTrue(r['section_checks_passed'])
        self.assertFalse(r['passed'])
        self.assertFalse(r['local_checks_passed'])
        self.assertFalse(r['classification_checks_passed'])
        self.assertIn('unapproved', r['classification_scope'])
        for mode in ('c', 'cpp'):
            with self.subTest(mode=mode):
                m = r['modes'][mode]
                self.assertEqual(m['target_bytes_hex'], '17f5ff1f034545a88280')
                self.assertEqual(set(m['negative_controls']), {'byte', 'flags', 'missing', 'added', 'duplicate'})
                rows = m['symbol_classification']['rows']
                self.assertFalse(m['symbol_classification']['aliases_proven'])
                for side in ('original', 'split'):
                    actual = [row[side]['index'] for row in rows if row[side] is not None]
                    expected = [entry['index'] for entry in m['symtab_inventory'][side]['entries']]
                    self.assertCountEqual(actual, expected)
                unmatched = [row['original']['name'] for row in rows if row['classification'] == 'unclassified' and row['original']]
                self.assertIn('tsl9_state_leaf_entry_d4e0', unmatched)
                target = next(row for row in rows if row['original'] and row['original']['name'] == 'tsl9_state_leaf_entry_d4e0')
                self.assertEqual(target['classification'], 'unclassified')
                self.assertIsNone(target['split'])

    def test_ambiguous_duplicate_not_guessed(self):
        inventory = self.result['modes']['c']['symtab_inventory']
        left = copy.deepcopy(inventory['original'])
        right = copy.deepcopy(inventory['split'])
        matched = next(r for r in self.result['modes']['c']['symbol_classification']['rows'] if r['classification'] == 'non_target_semantic_tuple')
        right['entries'].append(copy.deepcopy(matched['split']))
        rows = probe.classify_symbols(left, right)['rows']
        row = next(r for r in rows if r['original'] and r['original']['index'] == matched['original']['index'])
        self.assertEqual(row['classification'], 'unclassified')
        self.assertIsNone(row['split'])

    def test_section_content_mutation_not_matched(self):
        inventory = self.result['modes']['c']['symtab_inventory']
        left = copy.deepcopy(inventory['original'])
        right = copy.deepcopy(inventory['split'])
        matched = next(r for r in self.result['modes']['c']['symbol_classification']['rows'] if r['classification'] == 'non_target_semantic_tuple' and r['split']['semantic_section_projection'] is not None)
        victim = right['entries'][matched['split']['index']]
        victim['semantic_section_projection']['bytes_hex'] += 'ff'
        rows = probe.classify_symbols(left, right)['rows']
        row = next(r for r in rows if r['original'] and r['original']['index'] == matched['original']['index'])
        self.assertEqual(row['classification'], 'unclassified')
        self.assertIsNone(row['split'])


if __name__ == '__main__':
    unittest.main()
