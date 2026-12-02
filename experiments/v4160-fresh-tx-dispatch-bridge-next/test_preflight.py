import unittest
import preflight


class GateTests(unittest.TestCase):
    def good(self):
        return {'cases': {mode: {**{k: True for k in preflight.PARENT_KEYS},
                'placed_observation': {'comparison': {k: True for k in preflight.TX_KEYS}}}
                for mode in ('c', 'cpp')}}

    def test_even_equal_is_not_a_colink(self):
        result = preflight.assess(self.good())
        self.assertEqual(result['status'], 'BRIDGE_NOT_IMPLEMENTED_FAIL_CLOSED')
        self.assertFalse(result['passed'])
        self.assertFalse(result['co_link_performed'])

    def test_false_missing_and_nonboolean_rejected(self):
        for value in (False, None, 1, 'true'):
            with self.subTest(value=value):
                data = self.good()
                data['cases']['c']['symbol_projections_equal'] = value
                result = preflight.assess(data)
                self.assertEqual(result['status'], 'PARENT_MISMATCH_FAIL_CLOSED' if value is False else 'INCOMPLETE_FAIL_CLOSED')
                self.assertIn('c.symbol_projections_equal', result['comparison_failures'])
        data = self.good()
        del data['cases']['cpp']['placed_observation']['comparison']['incoming_equal']
        self.assertIn('cpp.tx.incoming_equal', preflight.assess(data)['comparison_failures'])
        self.assertEqual(preflight.assess(data)['status'], 'INCOMPLETE_FAIL_CLOSED')


if __name__ == '__main__':
    unittest.main()
