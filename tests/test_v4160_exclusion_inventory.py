import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('exclusions', ROOT / 'scripts/inventory-v4160-exclusions.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class ExclusionInventoryTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        snapshot = json.loads((ROOT / module.SNAPSHOT).read_text(encoding='utf-8'))
        paths = set(snapshot['tools_and_configuration']) | set(snapshot['fragments']) | {module.SNAPSHOT, module.PAYLOAD}
        for name in paths:
            dest = self.root / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, dest)

    def test_partition(self):
        result = module.inventory(self.root)
        a, b = result['exclusions']
        self.assertEqual((a['bytes'], b['bytes']), (3124, 4))
        self.assertEqual(len(a['fragments']), 85)
        self.assertEqual(sum(f['end'] - f['start'] for f in a['fragments']), 3124)

    def test_mutation_and_missing_rejected(self):
        result = module.inventory(self.root)
        paths = [module.SNAPSHOT, module.PAYLOAD, module.BUILDER, module.FRAGMENTS,
                 result['exclusions'][0]['fragments'][0]['source']]
        for name in paths:
            with self.subTest(name=name):
                path = self.root / name
                original = path.read_bytes()
                try:
                    path.write_bytes(original + b' ')
                    with self.assertRaises((ValueError, OSError)):
                        module.inventory(self.root)
                    path.unlink()
                    with self.assertRaises((ValueError, OSError)):
                        module.inventory(self.root)
                finally:
                    path.write_bytes(original)

    def test_rehashed_payload_rejected(self):
        path = self.root / module.PAYLOAD
        payload = json.loads(path.read_text(encoding='utf-8'))
        item = payload['ranges'][1]
        raw = bytearray.fromhex(item['hex'])
        raw[0] ^= 1
        item['hex'] = raw.hex()
        item['sha256'] = module.sha(raw)
        path.write_text(json.dumps(payload), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'payload file changed'):
            module.inventory(self.root)


if __name__ == '__main__':
    unittest.main()
