#!/usr/bin/env python3
import copy
import json
import inspect
import shutil
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

V = runpy.run_path(str(Path(__file__).with_name('verify.py')))
H = V['HERE']


class SchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = json.loads((H / 'schema.json').read_bytes())
        cls.derived = (H / 'derived-origin.c').read_bytes()
        cls.curated = (H / 'curated.c').read_bytes()
        cls.p, cls.receipt, cls.original, cls.unit = V['context']()

    def test_real_record_full_build(self):
        V['verify'](self.schema, self.derived, self.curated)

    def test_every_schema_leaf_mutation_and_extra_field(self):
        def leaves(value, path=()):
            if isinstance(value, dict):
                for k, v in value.items():
                    yield from leaves(v, path + (k,))
            elif isinstance(value, list):
                if not value:
                    yield path
                for i, v in enumerate(value):
                    yield from leaves(v, path + (i,))
            else:
                yield path
        for path in leaves(self.schema):
            with self.subTest(path=path):
                item = copy.deepcopy(self.schema)
                parent = item
                for key in path[:-1]:
                    parent = parent[key]
                old = parent[path[-1]]
                parent[path[-1]] = ['forged'] if isinstance(old, list) else str(old) + 'X'
                with self.assertRaises(ValueError):
                    V['verify'](item, self.derived, self.curated, False)
        item = copy.deepcopy(self.schema)
        item['provenance']['self_summary'] = 'forged'
        with self.assertRaises(ValueError):
            V['verify'](item, self.derived, self.curated, False)

    def test_derived_and_curated_mutations(self):
        for derived, curated in ((self.derived+b' ', self.curated), (self.derived, self.curated+b' '),
                                  (self.derived+b' ', self.curated+b' ')):
            with self.assertRaises(ValueError):
                V['verify'](self.schema, derived, curated, False)

    def test_duplicate_json_keys(self):
        raw = (H / 'schema.json').read_text(encoding='utf-8')
        for changed in (raw.replace('"derived_origin":', '"derived_origin": "forged", "derived_origin":', 1),
                        raw.replace('"kind":', '"kind": "forged", "kind":', 1),
                        '{"outer": [{"x": 1, "x": 2}]}'):
            with self.subTest(changed=changed[:80]), self.assertRaisesRegex(ValueError, 'Duplicate JSON key'):
                V['strict_json'](changed)

    def test_markers_and_original(self):
        original = (V['ROOT'] / self.original['origin']).read_bytes()
        derive = self.p['derive']
        for changed in (original.replace(self.p['START'], b'bad', 1),
                        original.replace(self.p['END'], b'bad', 1),
                        original + self.p['START'], original + self.p['END'],
                        original.replace(self.p['START'], b'__SWAP__', 1).replace(self.p['END'], self.p['START'], 1).replace(b'__SWAP__', self.p['END'], 1),
                        original + self.p['BEFORE'],
                        original.replace(self.p['BEFORE'], self.p['BEFORE'] + b' ', 1),
                        original.replace(self.p['BEFORE'], b'', 1)):
            with self.assertRaises(ValueError):
                derive(changed)
        with self.assertRaises(ValueError):
            V['pinned'](V['ROOT'] / self.original['origin'], '0'*64)

    def test_ordinary_guard_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            origin, dest = root/'experiments/a.c', root/'src/a.c'
            origin.parent.mkdir(); dest.parent.mkdir()
            origin.write_bytes(b'old\n'); dest.write_bytes(b'new\n')
            item = dict(origin='experiments/a.c', destination='src/a.c',
                        origin_sha256=V['digest'](origin.read_bytes()), sha256=V['digest'](dest.read_bytes()),
                        replacements=[['old', 'new']])
            V['ordinary_guard'](item, root)
            for key in ('origin_sha256', 'sha256', 'replacements', 'origin', 'destination'):
                bad = copy.deepcopy(item)
                bad[key] = [['absent', 'new']] if key == 'replacements' else ('../a.c' if key in ('origin', 'destination') else '0'*64)
                with self.subTest(key=key), self.assertRaises((ValueError, OSError)):
                    V['ordinary_guard'](bad, root)
            # Updating both claimed hashes does not bypass adaptation equality.
            dest.write_bytes(b'evil\n'); item['sha256'] = V['digest'](dest.read_bytes())
            with self.assertRaises(ValueError):
                V['ordinary_guard'](item, root)

    def test_real_ordinary_record_against_original_guard(self):
        manifest = V['strict_json']((V['ROOT'] / V['MANIFEST']).read_bytes())
        item = next(x for x in manifest['files'] if x['destination'] != self.original['destination'])
        # Execute the original metadata() per-record loop, not a second handwritten copy.
        verifier = runpy.run_path(str(V['ROOT'] / 'scripts/verify-curated-source.py'))
        source = inspect.getsource(verifier['metadata'])
        loop = source[source.index("    for item in manifest['files']:"):source.index("    for unit in manifest['native_units']:")]
        namespace = dict(verifier)
        exec("def original_guard(item):\n    manifest = {'files': [item]}\n" + loop, namespace)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            namespace['ROOT'] = root
            for key in ('origin', 'destination'):
                target = root / item[key]
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(V['ROOT'] / item[key], target)
            guards = (lambda record: V['ordinary_guard'](record, root), namespace['original_guard'])
            for guard in guards:
                guard(item)
            for key, hash_key in (('origin', 'origin_sha256'), ('destination', 'sha256')):
                target = root / item[key]
                original = target.read_bytes()
                try:
                    target.write_bytes(original + b'\nforged\n')
                    for update_hash in (False, True):
                        record = copy.deepcopy(item)
                        if update_hash:
                            record[hash_key] = V['digest'](target.read_bytes())
                        for guard in guards:
                            with self.subTest(key=key, update_hash=update_hash, guard=guard), self.assertRaises(ValueError):
                                guard(record)
                finally:
                    target.write_bytes(original)

    def test_receipt_cannot_be_self_summarized(self):
        receipt = copy.deepcopy(self.receipt)
        receipt['modes']['c']['delta']['new_undefined'] = 'forged'
        context = (self.p, receipt, self.original, self.unit)
        with patch.dict(V['verify'].__globals__, {'context': lambda: context}):
            with self.assertRaises(ValueError):
                V['verify'](self.schema, self.derived, self.curated)


if __name__ == '__main__':
    unittest.main(verbosity=2)
