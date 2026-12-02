import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('probe', HERE / 'probe.py')
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)

class Contract(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'root'
        self.snap = Path(self.tmp.name) / 'snap'
        self.snap.mkdir()
        for name, (snapshot, _) in p.FILES.items():
            data = (HERE / 'snapshot' / snapshot).read_bytes()
            dest = self.root / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
            (self.snap / snapshot).write_bytes(data)
        dest = self.root / p.REF
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes((p.ROOT / p.REF).read_bytes())

    def test_candidate(self):
        r = p.evaluate(self.root, self.snap)
        self.assertFalse(r['passed'])
        self.assertEqual(r['candidate']['offset'], 10608)
        self.assertEqual(r['candidate']['candidate_sha256'], '5fd1a89ba331617792dbf2b4b580d729aa88ee852d38411433375179510f33f9')
        self.assertEqual(r['candidate']['leaf_sha256'], p.sha(p.LEAF))

    def test_each_input_mutation(self):
        for name in [*p.FILES, p.REF]:
            path = self.root / name
            old = path.read_bytes()
            path.write_bytes(old + b'!')
            r = p.evaluate(self.root, self.snap)
            self.assertFalse(r['passed'])
            self.assertIsNone(r['candidate'])
            self.assertIn('reference identity' if name == p.REF else 'formal mismatch', r['error'])
            path.write_bytes(old)
        path = self.snap / 'source.bin'
        path.write_bytes(path.read_bytes() + b'!')
        self.assertIn('snapshot hash', p.evaluate(self.root, self.snap)['error'])

    def test_duplicate_and_alias(self):
        raw = (self.snap / 'source.bin').read_bytes()
        for data, message in ((raw + p.OLD, 'symbol count'), (raw + b'\\\n', 'phase2 alias'), (raw + b'??/', 'phase2 alias'), (raw.replace(p.OLD, p.OLD + b' '), 'region adjacency')):
            with self.subTest(message=message):
                with self.assertRaisesRegex(ValueError, message):
                    p.locate(data)

    def test_cli_modes(self):
        for opt in ([], ['-O']):
            run = subprocess.run([sys.executable, *opt, '-B', str(HERE / 'probe.py')], capture_output=True, text=True)
            self.assertEqual(run.returncode, 1)
            self.assertFalse(json.loads(run.stdout)['passed'])
            self.assertIsNotNone(json.loads(run.stdout)['candidate'])

if __name__ == '__main__':
    unittest.main()
