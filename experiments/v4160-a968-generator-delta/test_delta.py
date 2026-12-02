import json
from pathlib import Path
import runpy
import shutil
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
draft = runpy.run_path(str(ROOT / 'experiments/v4160-a968-manifest-sandbox-2/draft.py'))
RECEIPT = 'experiments/v4160-a968-derived-provenance/run-01/receipt.json'


class GeneratorDeltaPreflight(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='a968-generator-delta-')
        cls.base = Path(cls.temp.name)
        cls.tree = cls.base / 'tree'
        draft['prepare'](cls.tree)
        for name in ('generate-source-build-manifest.py', 'verify-curated-source.py'):
            shutil.copyfile(HERE / 'scripts' / name, cls.tree / 'scripts' / name)
        dest = cls.tree / RECEIPT
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / RECEIPT, dest)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def setUp(self):
        self.output = self.base / 'output.json'
        self.output.unlink(missing_ok=True)

    def generate(self):
        return draft['generator'](self.tree, self.output)

    def rejection(self, message):
        result = self.generate()
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(result.stderr.splitlines()[-1:], ['ValueError: ' + message])
        self.assertFalse(self.output.exists())

    def mutate(self, rel, data, message):
        path = self.tree / rel
        old = path.read_bytes()
        try:
            path.write_bytes(data(old))
            self.rejection(message)
        finally:
            path.write_bytes(old)

    def test_baseline(self):
        result = self.generate()
        draft['check_baseline'](self.tree, self.output, result)

    def test_manifest_pin(self):
        self.mutate('src/source-manifest.json', lambda b: b + b' ', 'Pinned original manifest')

    def test_receipt_pin(self):
        self.mutate(RECEIPT, lambda b: b + b' ', 'Pinned original receipt')

    def test_duplicate_manifest_key(self):
        self.mutate('src/source-manifest.json', lambda b: b.replace(b'{', b'{"schema":0,', 1), 'Duplicate JSON key: schema')

    def test_duplicate_receipt_key(self):
        self.mutate(RECEIPT, lambda b: b.replace(b'{', b'{"scope":0,', 1), 'Duplicate JSON key: scope')

    def test_ordinary_and_origin_guards(self):
        manifest = json.loads((self.tree / 'src/source-manifest.json').read_bytes())
        item = manifest['files'][0]
        for key in ('origin', 'destination'):
            with self.subTest(path=key):
                self.mutate(item[key], lambda b: b + b'\n', 'Source hash: ' + item['destination'])

    def test_candidate_still_rejected(self):
        source = self.tree / draft['SOURCE']
        old = source.read_bytes()
        leaf = self.tree / draft['LEAF']
        try:
            draft['stage'](self.tree)
            self.rejection('Complete curated C/C++ inventory')
        finally:
            source.write_bytes(old)
            leaf.unlink(missing_ok=True)


if __name__ == '__main__':
    unittest.main()
