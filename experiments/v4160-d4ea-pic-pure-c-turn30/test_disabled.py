"""Exercise the CLI in-process so subprocess creation can be forbidden."""
import contextlib
import io
import json
from pathlib import Path
import runpy
import subprocess
import unittest
from unittest import mock


class DisabledCliTest(unittest.TestCase):
    def test_cli_fails_without_starting_processes(self):
        output = io.StringIO()
        with mock.patch.object(subprocess, 'run', side_effect=AssertionError('run called')) as run, \
             mock.patch.object(subprocess, 'Popen', side_effect=AssertionError('Popen called')) as popen, \
             contextlib.redirect_stdout(output), \
             self.assertRaises(SystemExit) as exit_context:
            runpy.run_path(str(Path(__file__).with_name('verify.py')), run_name='__main__')
        self.assertEqual(exit_context.exception.code, 1)
        result = json.loads(output.getvalue())
        self.assertIs(result['passed'], False)
        self.assertIn('unindexed llvm-readelf', result['reason'])
        run.assert_not_called()
        popen.assert_not_called()


if __name__ == '__main__':
    unittest.main()
