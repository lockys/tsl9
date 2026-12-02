import importlib.util
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location('mixed', ROOT / 'scripts/verify-runtime-loop-mixed-seal.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class MixedSealTests(unittest.TestCase):
    def setUp(self):
        self.read = m.git_reader(ROOT)

    def test_real_objects_and_cli(self):
        self.assertEqual(m.verify(self.read), 5)
        result = subprocess.run([sys.executable, '-B', str(ROOT / 'scripts/verify-runtime-loop-mixed-seal.py')], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0)
        self.assertIn('"single_commit_snapshot": false', result.stdout)
        self.assertIn('"current_proof": false', result.stdout)
        self.assertEqual(result.stderr, '')

    def test_wrong_provenance_and_blob(self):
        for name, pair in [('README.md', (m.OLD, m.SOURCES['README.md'][1])),
                           ('README.md', (m.README_COMMIT, m.SOURCES['contract.json'][1])),
                           ('final-audit.json', (m.OLD, m.SOURCES['contract.json'][1]))]:
            sources = dict(m.SOURCES, **{name: pair})
            with self.subTest(name=name, pair=pair), self.assertRaises(ValueError):
                m.verify(self.read, sources)

    def test_missing_commit_and_blob(self):
        for name, pair in [('README.md', ('0' * 40, m.SOURCES['README.md'][1])),
                           ('README.md', (m.README_COMMIT, '0' * 40))]:
            with self.subTest(pair=pair), self.assertRaises(ValueError):
                m.verify(self.read, dict(m.SOURCES, **{name: pair}))

    def test_each_mutation_rejected(self):
        for target in m.SOURCES:
            def mutated(name, commit, blob):
                data = self.read(name, commit, blob)
                return data + b'changed' if name == target else data
            with self.subTest(target=target), self.assertRaises(ValueError):
                m.verify(mutated)

    def test_missing_member_rejected(self):
        def missing(name, commit, blob):
            if name == 'contract.json':
                raise ValueError('missing')
            return self.read(name, commit, blob)
        with self.assertRaises(ValueError):
            m.verify(missing)


if __name__ == '__main__':
    unittest.main()
