#!/usr/bin/env python3
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import unittest
from unittest import mock

SCRIPT = Path(__file__).with_name('observe.py')


class ObservationTest(unittest.TestCase):
    def test_disabled_before_driver_or_child_execution(self):
        # Patching before import also catches accidental work at module load.
        with mock.patch.object(subprocess, 'Popen', side_effect=AssertionError('Popen called')) as popen:
            spec = importlib.util.spec_from_file_location('observe_disabled', SCRIPT)
            observe = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(observe)
            with self.assertRaisesRegex(RuntimeError, 'observation disabled'):
                observe.run()
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = observe.main()
            self.assertEqual(code, 1)
            self.assertEqual(json.loads(output.getvalue()), {
                'passed': False,
                'approved': False,
                'reason': 'observation incomplete: ' + observe.REASON,
            })
            popen.assert_not_called()


if __name__ == '__main__':
    unittest.main()
