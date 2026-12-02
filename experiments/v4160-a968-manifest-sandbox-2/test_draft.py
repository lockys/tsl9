import json
from pathlib import Path
import runpy
import shutil
import tempfile
import unittest

m = runpy.run_path(str(Path(__file__).with_name('draft.py')))


class DraftTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='a968-manifest-test-')
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.tree = self.base / 'tree'
        m['prepare'](self.tree)
        self.output = self.base / 'out.json'

    def generate(self):
        return m['generator'](self.tree, self.output)

    def rejected(self, message):
        result = self.generate()
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(result.stderr.splitlines()[-1:], ['ValueError: ' + message])
        self.assertFalse(self.output.exists())

    def manifest(self):
        path = self.tree / 'src/source-manifest.json'
        return path, json.loads(path.read_bytes())

    def test_baseline_and_extra_source(self):
        result = self.generate()
        m['check_baseline'](self.tree, self.output, result)
        self.output.unlink()
        m['stage'](self.tree)
        self.rejected('Complete curated C/C++ inventory')

    def test_unexpected_source_mutation(self):
        source = self.tree / m['SOURCE']
        source.write_bytes(source.read_bytes() + b'\n/* mutation */\n')
        self.rejected('Source hash: ' + m['SOURCE'])

    def test_original_source_mutation(self):
        _, doc = self.manifest()
        item = doc['files'][0]
        origin = self.tree / item['origin']
        origin.write_bytes(origin.read_bytes() + b'\n/* mutation */\n')
        self.rejected('Source hash: ' + item['destination'])

    def test_recorded_adaptation_mutation(self):
        path, doc = self.manifest()
        item = next(x for x in doc['files'] if x['replacements'])
        item['replacements'][0][1] += ' mutation'
        path.write_text(json.dumps(doc), encoding='utf-8')
        self.rejected('Exact recorded adaptations: ' + item['destination'])

    def test_manifest_mutation(self):
        path, doc = self.manifest()
        doc['files'][0]['sha256'] = '0' * 64
        path.write_text(json.dumps(doc), encoding='utf-8')
        self.rejected('Source hash: ' + doc['files'][0]['destination'])

    def test_alias_inventory_guard(self):
        path, doc = self.manifest()
        doc['files'].append(dict(doc['files'][0]))
        path.write_text(json.dumps(doc), encoding='utf-8')
        self.rejected('Unique destination paths')

    def test_input_pin_mutations(self):
        pin_root = self.base / 'pins'
        for rel in m['PINS']:
            target = pin_root / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(m['ROOT'] / rel, target)
        for rel in m['PINS']:
            with self.subTest(pin=rel):
                target = pin_root / rel
                original = target.read_bytes()
                target.write_bytes(original + b'\nmutation\n')
                with self.assertRaisesRegex(ValueError, '^input pin: ' + rel.replace('.', r'\.') + '$'):
                    m['prepare'](self.base / 'unused', pin_root=pin_root)
                self.assertFalse((self.base / 'unused').exists())
                target.write_bytes(original)

    def test_unknown_pic_profile_is_not_pic(self):
        verifier = runpy.run_path(str(self.tree / 'scripts/verify-curated-source.py'))
        for mode in ('c', 'cpp'):
            self.assertNotIn('-fpic', verifier['flags']({'profile': 'a968-pic'}, mode))


if __name__ == '__main__':
    unittest.main()
