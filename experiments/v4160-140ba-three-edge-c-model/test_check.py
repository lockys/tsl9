import contextlib
import io
import json
import os
from pathlib import Path
import runpy
import unittest
from unittest.mock import patch

CHECK = Path(__file__).with_name('check.py')


class CheckTests(unittest.TestCase):
    def test_no_subprocess_normal_and_polluted_environment(self):
        for env in ({}, {'CPATH': '/untrusted/include', 'CPLUS_INCLUDE_PATH': '/untrusted/cxx',
                         'PATH': '/untrusted/bin'}):
            with self.subTest(env=env), patch.dict(os.environ, env, clear=True), \
                 patch('subprocess.run') as run, patch('subprocess.Popen') as popen, \
                 contextlib.redirect_stdout(io.StringIO()) as out:
                with self.assertRaises(SystemExit) as exit_code:
                    runpy.run_path(str(CHECK), run_name='__main__')
                self.assertEqual(exit_code.exception.code, 1)
                result = json.loads(out.getvalue())
                self.assertTrue(result['static_checks'])
                for key in ('riscv_codegen_only', 'bounded_host_checks', 'passed'):
                    self.assertFalse(result[key])
                run.assert_not_called()
                popen.assert_not_called()

    def test_text_guard_can_accept_comments(self):
        # Document a false positive: this is not a C parser or semantic proof.
        source = '/* if (s1 == r.a3) r.read2_required = 1; r.a5 = second; */'
        guard = runpy.run_path(str(CHECK))['source_guard']
        self.assertTrue(guard(source))
        self.assertFalse(guard('if (s1 == r.a3)'))


if __name__ == '__main__':
    unittest.main()
