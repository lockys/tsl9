import contextlib
import hashlib
import io
import json
import unittest
from pathlib import Path
from unittest.mock import patch

import verify


class InputTests(unittest.TestCase):
    def run_case(self, failure=None, phase=None, kind=None):
        data = {name: name.encode() for name in verify.PINS}
        pins = {name: (name, hashlib.sha256(value).hexdigest()) for name, value in data.items()}
        calls = []

        def read(path):
            name = path.name
            calls.append(name)
            current_phase = (len(calls) - 1) // len(pins)
            if name == failure and current_phase == phase:
                if kind == 'missing':
                    raise FileNotFoundError('secret path')
                return b'changed'
            return data[name]

        out = io.StringIO()
        with patch.object(verify, 'PINS', pins), patch.object(Path, 'read_bytes', read), \
             patch.object(verify, 'source_contract'), patch.object(verify, 'decode', return_value={}), \
             patch.object(verify, 'self_test', return_value={}), \
             patch.object(verify, 'need', side_effect=verify.need) as need, \
             contextlib.redirect_stdout(out):
            # Supply a correctly sized synthetic BIN for the length check.
            data['bin'] = b'x' * 76800
            pins['bin'] = ('bin', hashlib.sha256(data['bin']).hexdigest())
            rc = verify.main()
        self.assertEqual(calls, list(pins) * 2)
        self.assertEqual(rc, 1)
        result = json.loads(out.getvalue())
        self.assertFalse(result['passed'])
        self.assertNotIn('secret path', out.getvalue())
        if failure:
            self.assertFalse(result['bounded'])
            self.assertNotIn('instruction', result)
            self.assertNotIn('mutations', result)
            self.assertNotIn('semantic_relation', result)
            self.assertEqual(result['inputs'][('pre', 'post')[phase]][failure],
                             'read_error' if kind == 'missing' else 'pin_mismatch')
            if phase == 0:
                self.assertFalse(any(call.args[1] == 'bin length' for call in need.call_args_list))
        else:
            self.assertTrue(result['bounded'])
            self.assertIn('zero-extends', result['semantic_relation'])
        return result

    def test_all_missing_and_changed(self):
        for name in verify.PINS:
            for phase in (0, 1):
                for kind in ('missing', 'changed'):
                    with self.subTest(name=name, phase=phase, kind=kind):
                        self.run_case(name, phase, kind)

    def test_valid(self):
        self.run_case()

    def test_multiple_failures_are_collected(self):
        pins = {name: (name, '0' * 64) for name in verify.PINS}
        calls = []
        def read(path):
            calls.append(path.name)
            raise OSError('private')
        with patch.object(verify, 'PINS', pins), patch.object(Path, 'read_bytes', read):
            data, statuses = verify.read_pins()
        self.assertEqual(calls, list(pins))
        self.assertEqual(data, {})
        self.assertEqual(statuses, dict.fromkeys(pins, 'read_error'))


if __name__ == '__main__':
    unittest.main()
