"""Run with python -I -B test_proof.py; subprocesses exercise the real CLI."""
import sys
if not sys.flags.isolated:
    sys.stderr.write('Run with Python -I (isolated mode).\n')
    raise SystemExit(2)

import importlib.util
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('proof', HERE / 'proof.py')
proof = importlib.util.module_from_spec(spec)
spec.loader.exec_module(proof)


class ProofTests(unittest.TestCase):
    def test_direct_field_mutations(self):
        image = proof.BIN.read_bytes()
        reference = image[proof.OFFSET:proof.OFFSET + 10]
        self.assertTrue(proof.fields(reference))
        # Independently flip a bit in each actual encoded field, including the
        # sign bits of both immediates and the compressed return instruction.
        for bit in (0, 7, 12, 31, 32, 39, 44, 47, 52, 63, 64, 79):
            changed = bytearray(reference)
            changed[bit // 8] ^= 1 << (bit % 8)
            with self.subTest(bit=bit):
                self.assertFalse(proof.fields(changed))
        self.assertFalse(proof.fields(reference[:-1]))

    def test_source_structure_and_splices(self):
        source = proof.SOURCE.read_bytes()
        self.assertTrue(proof.source_ok(source))
        for altered in (source.replace(b'volatile ', b''),
                        source.replace(b'unsigned char', b'signed char'),
                        source.replace(b'return tsl9_81ee_byte;', b'return 0;'),
                        source + b'int extra;',
                        source.replace(b'return', b'ret\\\nurn'),
                        source.replace(b'return', b'ret\\\r\nurn')):
            self.assertFalse(proof.source_ok(altered))

    def test_cli(self):
        for flags in (['-I', '-B'], ['-I', '-O', '-B']):
            p = subprocess.run([sys.executable, *flags, str(HERE / 'proof.py')], capture_output=True, text=True)
            self.assertEqual(p.returncode, 1, p.stderr)
            result = json.loads(p.stdout)
            self.assertFalse(result['passed'])
            self.assertTrue(all(result['checks'].values()), result)
            self.assertEqual(result['snapshots']['pre'], result['snapshots']['actual'])
            self.assertEqual(result['snapshots']['actual'], result['snapshots']['post'])
        p = subprocess.run([sys.executable, '-B', str(HERE / 'proof.py')], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        self.assertIn('-I', p.stderr)
        self.assertEqual(p.stdout, '')  # The isolation guard runs before snapshots.
        p = subprocess.run([sys.executable, '-B', str(HERE / 'test_proof.py')], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        self.assertIn('-I', p.stderr)
        self.assertEqual(p.stdout, '')

    def test_bad_args_snapshots(self):
        p = subprocess.run([sys.executable, '-I', '-B', str(HERE / 'proof.py'), 'unexpected'], capture_output=True, text=True)
        self.assertEqual(p.returncode, 1, p.stderr)
        result = json.loads(p.stdout)
        self.assertFalse(result['passed'])
        self.assertIn('No arguments are accepted', result['errors'])
        self.assertEqual(result['snapshots']['pre'], result['snapshots']['post'])
        self.assertIn('sha256', result['snapshots']['pre']['bin'])
        self.assertIn('sha256', result['snapshots']['post']['source'])

    def test_mid_read_failure_snapshots(self):
        original_read = Path.read_bytes
        original_stdout, original_argv = sys.stdout, sys.argv
        calls = 0

        def fail_inspection(path):
            nonlocal calls
            if path == proof.BIN:
                calls += 1
                if calls == 3:
                    raise OSError('injected inspection failure')
            return original_read(path)

        try:
            with tempfile.TemporaryFile(mode='w+', encoding='utf-8') as output:
                Path.read_bytes = fail_inspection
                sys.stdout, sys.argv = output, ['proof.py']
                self.assertEqual(proof.main(), 1)
                output.seek(0)
                result = json.load(output)
        finally:
            Path.read_bytes = original_read
            sys.stdout, sys.argv = original_stdout, original_argv
        self.assertIn('injected inspection failure', result['errors'])
        self.assertFalse(result['passed'])
        self.assertEqual(result['snapshots']['pre'], result['snapshots']['post'])
        self.assertIn('sha256', result['snapshots']['pre']['bin'])
        self.assertIn('sha256', result['snapshots']['post']['source'])

    def test_failure_snapshots(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / 'experiments' / 'candidate'
            dest.mkdir(parents=True)
            shutil.copy(HERE / 'proof.py', dest)
            shutil.copy(HERE / 'leaf.c', dest)
            p = subprocess.run([sys.executable, '-I', '-B', str(dest / 'proof.py')], capture_output=True, text=True)
            self.assertEqual(p.returncode, 1, p.stderr)
            result = json.loads(p.stdout)
            self.assertFalse(result['passed'])
            self.assertFalse(result['checks']['bin_pin'])
            for stage in ('pre', 'actual', 'post'):
                self.assertIn('error', result['snapshots'][stage]['bin'])
                self.assertIn('sha256', result['snapshots'][stage]['source'])


if __name__ == '__main__':
    unittest.main()
