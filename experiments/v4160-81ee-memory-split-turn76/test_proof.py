import sys
if not sys.flags.isolated:
    raise SystemExit('requires Python -I')
sys.dont_write_bytecode = True
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
spec = importlib.util.spec_from_file_location('proof', HERE / 'proof.py')
proof = importlib.util.module_from_spec(spec)
spec.loader.exec_module(proof)


class ProofTests(unittest.TestCase):
    def run_proof(self, root, flag='-B', *args):
        p = subprocess.run([sys.executable, '-I', flag, str(root / 'experiments/v4160-81ee-memory-split-turn76/proof.py'), *args], capture_output=True, text=True)
        self.assertEqual(p.returncode, 1, p.stderr)
        obj = json.loads(p.stdout)
        self.assertFalse(obj['passed'])
        self.assertEqual(set(obj['before']), set(proof.PINS))
        self.assertEqual(set(obj['actual']), set(proof.PINS))
        self.assertEqual(set(obj['after']), set(proof.PINS))
        return obj

    def test_modes(self):
        for flag in ('-B', '-OB'):
            obj = self.run_proof(ROOT, flag)
            self.assertTrue(obj['local_checks'], obj)
        self.assertFalse(self.run_proof(ROOT, '-B', 'unexpected')['local_checks'])

    def test_closed_on_mutations(self):
        source = (ROOT / proof.FORMAL).read_bytes()
        for changed in (source.replace(b'0xfffffce7', b'0xfffffce6', 1),
                        source + b'\n#define alias tsl9_control_gates_provider_81ee\n',
                        source + b'\nvoid f(void) { int tsl9_control_gates_provider_81ee; }\n',
                        source.replace(b'REGION void', b'REGION \\\nvoid', 1),
                        source + proof.SPAN):
            with self.assertRaises(ValueError):
                proof.split(changed)
        proposal, start, end = proof.split(source)
        self.assertEqual(proposal[:start], source[:start])
        self.assertEqual(proposal[start + len(proof.DECL):], source[end:])

    def test_missing_and_changed_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in (*proof.PINS, 'experiments/v4160-81ee-memory-split-turn76/proof.py'):
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / name, target)
            path = root / proof.FORMAL
            path.write_bytes(path.read_bytes().replace(b'0xfffffce7', b'0xfffffce6', 1))
            obj = self.run_proof(root)
            self.assertFalse(obj['local_checks'])
            self.assertTrue(obj['unchanged'])
            path.unlink()
            obj = self.run_proof(root)
            self.assertFalse(obj['local_checks'])
            self.assertIn('error', obj['actual'][proof.FORMAL])


if __name__ == '__main__':
    unittest.main()
