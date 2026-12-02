import contextlib
import io
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
import check


class EvidenceTests(unittest.TestCase):
    def test_real_fields(self):
        result = check.verify(check.snapshot())
        self.assertEqual(result['entry'], check.ENTRY)
        self.assertEqual(result['epilogue'], check.EXIT)

    def test_bit_mutations(self):
        original = check.snapshot()
        # Opcode quadrant, destination register, load offset, store offset, allocation.
        for address, mask in [(0x14098, 1), (0x14098, 0x80), (0x14098, 0x10), (0x14058, 0x200), (0x14056, 0x40)]:
            with self.subTest(address=address, mask=mask):
                data = dict(original)
                image = bytearray(data['bin'])
                offset = address - check.BASE
                image[offset] ^= mask & 255
                image[offset + 1] ^= mask >> 8
                data['bin'] = bytes(image)
                with self.assertRaises(ValueError):
                    check.verify(data)

    def test_source_marker_mutation(self):
        data = check.snapshot()
        data['source'] = data['source'].replace(b'lw ra, 188(sp)', b'lw ra, 184(sp)')
        with self.assertRaises((ValueError, UnicodeError)):
            check.verify(data)

    def test_failure_global_and_post_snapshot(self):
        good = check.snapshot()
        output = io.StringIO()
        with patch.object(check, 'snapshot', side_effect=[good, good]) as snap, patch.object(check, 'verify', side_effect=ValueError('bad')), contextlib.redirect_stdout(output):
            code = check.main([])
        self.assertEqual(snap.call_count, 2)
        self.assertEqual(code, 1)
        self.assertFalse(json.loads(output.getvalue())['passed'])

    def test_post_snapshot_failure(self):
        good = check.snapshot()
        output = io.StringIO()
        with patch.object(check, 'snapshot', side_effect=[good, ValueError('changed')]), contextlib.redirect_stdout(output):
            code = check.main([])
        self.assertEqual(code, 1)
        result = json.loads(output.getvalue())
        self.assertFalse(result['passed'])
        self.assertFalse(result['bounded_passed'])
        self.assertNotIn('entry', result)
        self.assertNotIn('epilogue', result)

    def test_cli(self):
        script = Path(check.__file__).resolve()
        for optimized in (False, True):
            for args in ([], ['--unknown']):
                with self.subTest(optimized=optimized, args=args):
                    command = [sys.executable, '-B'] + (['-O'] if optimized else []) + [str(script)] + args
                    proc = subprocess.run(command, capture_output=True, text=True)
                    self.assertEqual(proc.returncode, 1)
                    result = json.loads(proc.stdout)
                    self.assertFalse(result['passed'])
                    self.assertEqual(result['bounded_passed'], not args)
                    if args:
                        self.assertNotIn('entry', result)

    def test_cli_missing_and_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = root / 'experiments' / 'case' / 'check.py'
            script.parent.mkdir(parents=True)
            shutil.copyfile(check.__file__, script)
            for path, _, _ in check.PATHS.values():
                dest = root / path.relative_to(check.ROOT)
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, dest)
            source = root / check.PATHS['source'][0].relative_to(check.ROOT)
            for mode in ('drift', 'missing'):
                if mode == 'drift':
                    source.write_bytes(source.read_bytes() + b' ')
                else:
                    source.unlink()
                for optimized in (False, True):
                    command = [sys.executable, '-B'] + (['-O'] if optimized else []) + [str(script)]
                    proc = subprocess.run(command, capture_output=True, text=True)
                    self.assertEqual(proc.returncode, 1)
                    result = json.loads(proc.stdout)
                    self.assertFalse(result['passed'])
                    self.assertFalse(result['bounded_passed'])
                    self.assertNotIn('entry', result)
                    self.assertNotIn('epilogue', result)


if __name__ == '__main__':
    unittest.main()
