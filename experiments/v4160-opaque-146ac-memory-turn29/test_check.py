import json
from pathlib import Path
import subprocess
import sys
import unittest

SCRIPT = Path(__file__).with_name('check.py')


class CheckTests(unittest.TestCase):
    def invoke_failure(self, optimized, setup):
        code = ("import runpy; d=runpy.run_path(%r); "
                "f=d['main']; g=f.__globals__; " % str(SCRIPT) + setup +
                "; raise SystemExit(f())")
        return subprocess.run([sys.executable] + (['-O'] if optimized else []) +
                              ['-c', code], capture_output=True, text=True)

    def test_bounded_success_and_fail_closed(self):
        for optimized in (False, True):
            with self.subTest(optimized=optimized):
                p = subprocess.run([sys.executable] + (['-O'] if optimized else []) +
                                   [str(SCRIPT)], capture_output=True, text=True)
                self.assertEqual(p.returncode, 1, p.stderr)
                result = json.loads(p.stdout)
                self.assertFalse(result['passed'])
                self.assertTrue(result['bounded_passed'])
                self.assertNotIn('ok', result)
                self.assertEqual(result['single_bit_mutations_rejected'], 208)
                self.assertEqual(len(result['memory']), 2)
                # Fail before and after decoding, without leaking partial findings.
                for setup, error in (
                    ("g['PINS']=((g['SOURCE'],0,'bad'),)",
                     'pin mismatch: ' + str(Path('experiments/v4160-d472-pic-pure-c-turn7/original-ota_dispatch_146ac.inc'))),
                    ("exec(\"original=g['pinned_read']\\ncalls=[0]\\ndef read():\\n calls[0]+=1\\n if calls[0]==2: raise ValueError('post failure')\\n return original()\\ng['pinned_read']=read\")", 'post failure'),
                ):
                    p = self.invoke_failure(optimized, setup)
                    self.assertEqual(p.returncode, 1, p.stderr)
                    self.assertEqual(json.loads(p.stdout),
                                     {'passed': False, 'bounded_passed': False, 'error': error})


if __name__ == '__main__':
    unittest.main()
