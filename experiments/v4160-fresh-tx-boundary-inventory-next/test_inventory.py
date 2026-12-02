import unittest
import inventory


class BoundaryTests(unittest.TestCase):
    def test_inbound_uses_actual_relocations_and_excludes_owner(self):
        class Object:
            relocations = [
                {'owner': '.caller', 'offset': 4, 'type': 19, 'addend': -2, 'symbol': {'name': 'tx'}},
                {'owner': '.tx', 'offset': 8, 'type': 1, 'addend': 0, 'symbol': {'name': 'tx'}},
                {'owner': '.caller', 'offset': 12, 'type': 1, 'addend': 0, 'symbol': {'name': 'other'}},
            ]
        rows = inventory.inbound(Object(), {'tx'}, {'.tx'})
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]['owner'], rows[0]['offset'], rows[0]['type'], rows[0]['addend']), ('.caller', 4, 19, -2))
        self.assertEqual(inventory.inbound(Object(), {'missing'}), [])

    def test_identity_multiset_detects_substitution_and_duplicates(self):
        def row(offset):
            return {'owner': '.x', 'offset': offset, 'type': 1, 'addend': 0, 'symbol': {'name': 'tx'}}
        inventory.check_inbound_identity([row(1), row(1)], [row(1), row(1)])
        with self.assertRaisesRegex(ValueError, 'identities differ'):
            inventory.check_inbound_identity([row(1), row(1)], [row(1), row(2)])

    def test_witness_addends_and_unsupported_types_are_retained_unknown(self):
        class Object:
            relocations = [{'owner': '.x', 'offset': i, 'type': t, 'addend': a,
                            'symbol': {'name': 'w'}} for i, (t, a) in enumerate([(1, -2), (1, 2), (999, 0)])]
        rows = inventory.witness_relocations(Object(), {'w': 0x8a56}, set())
        self.assertEqual([r['addend'] for r in rows], [-2, 2, 0])
        self.assertTrue(all(r['tx_membership'] == 'unknown' and r['effective_target'] is None for r in rows))

    def test_all_fragment_relocations_retained_with_match_flags(self):
        class Object:
            relocations = [{'owner': '.x', 'offset': i, 'type': 999, 'addend': -i,
                            'symbol': {'name': name, 'index': i}, 'extra': i}
                           for i, name in enumerate(['w', 'tx', 'both', 'other', '', 'other'])]
        original = Object.relocations
        rows = inventory.witness_relocations(Object(), {'w': 1, 'both': 2}, {'tx', 'both'})
        self.assertEqual(len(rows), len(original))
        self.assertEqual([(r['matches_witness_name'], r['matches_tx_symbol_name']) for r in rows],
                         [(True, False), (False, True), (True, True), (False, False), (False, False), (False, False)])
        for source, result in zip(original, rows):
            for key, value in source.items():
                self.assertEqual(result[key], value)
            self.assertEqual(result['tx_membership'], 'unknown')
            self.assertIsNone(result['effective_target'])
        self.assertIsNone(rows[3]['witness_address'])

    def test_candidate_classification_retains_unresolved(self):
        class Object:
            sections = [{'name': ''}, {'name': '.a'}, {'name': '.b'}]
            relocations = [{'owner': '.a', 'offset': i, 'type': 999, 'addend': 0,
                            'symbol': {'index': i, 'name': 's'}} for i in (0, 1, 2)]
        rows = inventory.candidate_relocations(Object())
        self.assertEqual([r['category'] for r in rows], ['unknown', 'same_section', 'cross_section'])
        self.assertTrue(all(r['semantic_target'] == 'unknown' for r in rows))

    def test_initialization_failure_is_json(self):
        from unittest.mock import patch
        from contextlib import redirect_stdout
        import io, json
        output = io.StringIO()
        with patch.object(inventory, 'load_dependencies', side_effect=ImportError('missing dependency')):
            with redirect_stdout(output):
                self.assertEqual(inventory.main(), 1)
        result = json.loads(output.getvalue())
        self.assertEqual(result['status'], 'INCOMPLETE_FAIL_CLOSED')
        self.assertFalse(result['passed'])
        self.assertIn('missing dependency', result['error'])

    def test_failure_boundary_handles_load_error_and_timeout(self):
        from unittest.mock import patch
        from contextlib import redirect_stdout
        import io, json, subprocess
        for error in (RuntimeError('load failed'), subprocess.TimeoutExpired('build', 1)):
            output = io.StringIO()
            with self.subTest(error=error), patch.object(inventory, 'load_dependencies', side_effect=error), redirect_stdout(output):
                self.assertEqual(inventory.main(), 1)
            self.assertEqual(json.loads(output.getvalue())['status'], 'INCOMPLETE_FAIL_CLOSED')

    def test_require_rejects(self):
        with self.assertRaisesRegex(ValueError, 'control'):
            inventory.require(False, 'control')

if __name__ == '__main__':
    unittest.main()
