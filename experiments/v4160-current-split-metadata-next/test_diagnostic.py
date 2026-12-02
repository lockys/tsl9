import sys
sys.dont_write_bytecode = True
import copy
from collections import Counter
import unittest
from unittest.mock import patch

import diagnostic as d


class Controls(unittest.TestCase):
    def test_projection_negative_controls(self):
        upstream = d.load()
        expected = upstream.EXPECTED
        upstream.check_delta(Counter(), expected)
        for left, right in ((Counter(), Counter()), (Counter(), expected + expected),
                            (Counter({('extra',): 1}), expected)):
            with self.subTest(left=left, right=right):
                with self.assertRaises(ValueError):
                    upstream.check_delta(left, right)

    def test_incomplete_and_exception_never_pass_or_leak(self):
        for fake in (lambda _: {'status': 'STRICT_MISMATCH_FAIL_CLOSED', 'passed': True},
                     lambda _: {'status': 'INCOMPLETE_FAIL_CLOSED', 'passed': False, 'error': 'C:/secret'},
                     lambda _: (_ for _ in ()).throw(RuntimeError('C:/secret'))):
            result = d.run(fake)
            self.assertEqual(result, {'status': 'INCOMPLETE_FAIL_CLOSED', 'passed': False})

    def test_identity_detects_missing_duplicate_and_changed(self):
        e = {'name': 'x', 'section': '.leaf', 'value': 0, 'size': 0, 'info': 0, 'other': 0}
        owner = dict(e, section='.text.tsl9_feature_state_records_provider_105c4')
        self.assertTrue(d.load_identity([[owner], [], [e]]))
        self.assertFalse(d.load_identity([[owner], [], []]))
        self.assertFalse(d.load_identity([[owner], [], [e, e]]))
        changed = copy.copy(e)
        changed['value'] = 1
        self.assertFalse(d.load_identity([[owner], [], [changed]]))

    def test_rejects_fabricated_completion(self):
        with self.assertRaises((KeyError, ValueError)):
            d.summarize({'status': 'STRICT_MISMATCH_FAIL_CLOSED', 'passed': False,
                         'cases': {'c': {'strict_comparisons': {}, 'observation': {}}}})

    def test_invalid_system_temp_fails_before_creation(self):
        with patch.dict(d.os.environ, {'LOCALAPPDATA': str(d.ROOT.parent)}):
            with patch.object(d, 'BASELINE', d.ROOT):
                with patch.object(d.tempfile, 'TemporaryDirectory', side_effect=AssertionError('must not create')) as create:
                    self.assertEqual(d.run(), {'status': 'INCOMPLETE_FAIL_CLOSED', 'passed': False})
                    create.assert_not_called()


if __name__ == '__main__':
    unittest.main()
