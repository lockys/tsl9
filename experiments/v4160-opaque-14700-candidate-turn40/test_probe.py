import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import probe

class Tests(unittest.TestCase):
    def test_actual_and_bits(self):
        self.assertEqual(probe.run(), probe.EXPECTED)

    def test_real_source_and_candidate_mutations(self):
        examples = [(list(probe.PINS)[1], b'andi a0, a0, 127', b'andi a0, a0, 126'),
                    (list(probe.PINS)[2], b'd4e0_return & UINT32_C(127)', b'd4e0_return & UINT32_C(126)')]
        with tempfile.TemporaryDirectory() as directory:
            for original, old, new in examples:
                data = original.read_bytes()
                self.assertEqual(data.count(old), 1)
                p = Path(directory) / original.name
                p.write_bytes(data.replace(old, new))
                with patch.object(probe, 'PINS', {p: probe.PINS[original]}):
                    with self.assertRaises(ValueError): probe.check_hashes(probe.hashes())

    def test_post_hashes_after_exception_and_independent_reads(self):
        with patch.object(probe, 'run', side_effect=ValueError('forced')):
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(probe.main([]), 1)
            result = json.loads(out.getvalue())
            self.assertEqual(result['sha256_before'], result['sha256_after'])
            self.assertFalse(result['local_checks_passed'])
        with tempfile.TemporaryDirectory() as directory:
            missing = Path(directory)/'missing'
            good = Path(directory)/'good'; good.write_bytes(b'ok')
            with patch.object(probe, 'PINS', {missing: '', good: ''}):
                values = probe.hashes()
                self.assertTrue(values[str(missing)].startswith('ERROR:'))
                self.assertEqual(len(values[str(good)]), 64)

    def test_cli(self):
        for args in ([], ['--help'], ['unknown']):
            p = subprocess.run([sys.executable, probe.__file__, *args], capture_output=True, text=True)
            self.assertEqual(p.returncode, 1)
            result = json.loads(p.stdout)
            self.assertIs(result['passed'], False)
            self.assertEqual(result['local_checks_passed'], not args)
            self.assertEqual(result['sha256_before'], result['sha256_after'])

if __name__ == '__main__': unittest.main()
