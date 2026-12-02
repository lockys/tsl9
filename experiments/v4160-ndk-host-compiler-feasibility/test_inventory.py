import os
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch
import inventory


class FailClosed(unittest.TestCase):
    def test_injected_environment_cannot_start_process(self):
        injected = {key: 'malicious injected value' for key in
                    ('PATH', 'INCLUDE', 'LIB', 'TMP', 'TEMP', 'CL', '_CL_',
                     'LINK', '_LINK_', 'CCC_OVERRIDE_OPTIONS')}
        with patch.dict(os.environ, injected), patch.object(subprocess, 'Popen', side_effect=AssertionError('process started')) as popen:
            result = inventory.report()
            self.assertFalse(result['passed'])
            self.assertEqual(result['subprocesses_started'], 0)
            popen.assert_not_called()

    def test_missing_dependencies_never_start_process(self):
        with patch.object(subprocess, 'Popen', side_effect=AssertionError('process started')) as popen:
            result = inventory.report({'clang': Path('__missing_dependency__')})
            self.assertFalse(result['observations']['clang']['exists'])
            self.assertFalse(result['compile_link_execute'])
            popen.assert_not_called()

if __name__ == '__main__':
    unittest.main()
