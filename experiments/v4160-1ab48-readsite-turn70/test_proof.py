import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
PROOF = HERE / 'proof.py'
IMAGE = HERE.parents[1] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'


class ProofCLI(unittest.TestCase):
    def call(self, flags, *args):
        p = subprocess.run([sys.executable, *flags, str(PROOF), *map(str, args)],
                           capture_output=True, text=True, check=False)
        return p.returncode, json.loads(p.stdout)

    def test_isolated_optimized_and_unoptimized(self):
        for flags in (['-I', '-B'], ['-I', '-OB']):
            with self.subTest(flags=flags):
                rc, out = self.call(flags)
                self.assertEqual(rc, 1, out)
                self.assertFalse(out['passed'])
                self.assertTrue(out['local_checks_passed'])
                self.assertTrue(all(type(v) is bool and v for v in out['local_checks'].values()))
                self.assertEqual(out['before'], out['after'])
                self.assertEqual(out['before']['bytes']['0x1ab48'], '9600b4006aff4cff')
                self.assertEqual([d['width'] for d in out['decoded']], [4, 4, 4, 4, 2, 4])

    def test_failure_snapshots_and_pin_for_each_checked_site(self):
        original = IMAGE.read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            image = Path(tmp) / 'mutated.bin'
            for addr in (0xa146, 0xa14a, 0xa14e, 0xa152, 0xa156, 0xa158, 0x1ab48):
                data = bytearray(original)
                data[addr - 0x8000] ^= 1
                image.write_bytes(data)
                for flags in (['-I', '-B'], ['-I', '-OB']):
                    with self.subTest(addr=hex(addr), flags=flags):
                        rc, out = self.call(flags, '--bin', image)
                        self.assertEqual(rc, 1)
                        self.assertFalse(out['passed'])
                        self.assertFalse(out['local_checks_passed'])
                        self.assertFalse(out['local_checks']['pin'])
                        self.assertEqual(out['before'], out['after'])
                        self.assertNotEqual(out['before']['bytes'][hex(addr)],
                                            original[addr-0x8000:addr-0x8000+len(bytes.fromhex(out['before']['bytes'][hex(addr)]))].hex())
                        self.assertTrue(all(type(v) is bool for v in out['local_checks'].values()))

    def test_invalid_arguments_snapshot_independently(self):
        # Substitute distinct snapshots to prove both calls happen and no analysis runs.
        script = '''
import importlib.util, json, sys
spec = importlib.util.spec_from_file_location("proof", sys.argv[1])
proof = importlib.util.module_from_spec(spec)
spec.loader.exec_module(proof)
calls = []
def snapshot(path):
    calls.append(str(path))
    return {"call": len(calls)}
proof.snapshot = snapshot
proof.run = lambda path: (_ for _ in ()).throw(AssertionError("analyzed"))
sys.argv = [sys.argv[1], "--invalid"]
rc = proof.main()
assert len(calls) == 2 and calls[0] == calls[1] == str(proof.IMAGE)
raise SystemExit(rc)
'''
        for flags in (['-I', '-B'], ['-I', '-OB']):
            with self.subTest(flags=flags):
                p = subprocess.run([sys.executable, *flags, '-c', script, str(PROOF)],
                                   capture_output=True, text=True, check=False)
                self.assertEqual(p.returncode, 1, p.stderr)
                out = json.loads(p.stdout)
                self.assertFalse(out['passed'])
                self.assertFalse(out['local_checks_passed'])
                self.assertFalse(out['local_checks']['arguments'])
                self.assertEqual(out['before'], {'call': 1})
                self.assertEqual(out['after'], {'call': 2})
                rc, out = self.call(flags, '--invalid')
                self.assertEqual(rc, 1)
                self.assertFalse(out['passed'])
                self.assertFalse(out['local_checks_passed'])
                self.assertFalse(out['local_checks']['arguments'])
                self.assertIn('before', out)
                self.assertIn('after', out)

    def test_nonisolated_guard_does_not_import_or_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            marker = Path(tmp) / 'imported'
            secret = 'secret-do-not-print'
            for name in ('hashlib', 'json', 'pathlib'):
                (Path(tmp) / (name + '.py')).write_text(
                    f'open({str(marker)!r}, "w").write({secret!r})\nprint({secret!r})\n')
            env = dict(os.environ, PYTHONPATH=tmp)
            p = subprocess.run([sys.executable, '-S', '-B', str(PROOF), '--bin', secret],
                               cwd=tmp, env=env, capture_output=True, text=True, check=False)
            self.assertEqual(p.returncode, 1)
            self.assertNotIn(secret, p.stdout)
            self.assertFalse(marker.exists())
            out = json.loads(p.stdout)
            self.assertFalse(out['passed'])
            self.assertFalse(out['local_checks_passed'])
            self.assertFalse(out['local_checks']['isolated'])
            self.assertNotIn('before', out)
            self.assertNotIn('after', out)

    def test_missing_and_guard(self):
        rc, out = self.call(['-I', '-B'], '--bin', HERE / 'missing.bin')
        self.assertEqual(rc, 1)
        self.assertFalse(out['passed'])
        self.assertIn('error', out['before'])
        self.assertEqual(out['before'], out['after'])
        rc, out = self.call(['-B'])
        self.assertEqual(rc, 1)
        self.assertFalse(out['passed'])


if __name__ == '__main__':
    unittest.main()
