#!/usr/bin/env python3
import json
import unittest
import audit

class Mutations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tree, cls.inv, cls.prep = audit.load()
        cls.candidate = audit.model(cls.tree, cls.prep)

    def failure(self, msg, f, *args):
        with self.assertRaises(ValueError) as e: f(*args)
        self.assertEqual(str(e.exception), msg)

    def test_real(self):
        self.assertEqual(len(audit.units(self.tree, self.candidate, self.prep)), 149)
        self.assertEqual(len(self.candidate), 442)
        audit.compare(self.tree, self.candidate, self.prep)

    def test_source_blocks(self):
        p = self.prep['SOURCE']; original = self.tree[p]
        for key, message in [('OLD_10408', '10408 original block count'), ('OLD', '10402 original block count')]:
            for replacement in (b'', self.prep[key] * 2):
                tree = dict(self.tree); tree[p] = original.replace(self.prep[key], replacement, 1)
                self.failure(message, audit.model, tree, self.prep)

    def test_tree_mutations(self):
        source = self.prep['SOURCE']
        for p in (source, audit.LEAF8, self.prep['LEAF_PATH'], 'scripts/source-build-support.py'):
            candidate = dict(self.candidate); candidate[p] += b'X'
            self.failure('candidate bytes: ' + p, audit.compare, self.tree, candidate, self.prep)
        candidate = dict(self.candidate); candidate['extra'] = b'X'
        self.failure('candidate paths', audit.compare, self.tree, candidate, self.prep)
        tree = dict(self.tree); tree[source] += b'X'
        self.failure('baseline bytes: ' + source, audit.validate_baseline, tree, self.inv)

    def test_duplicate_manifest_keys_and_units(self):
        self.failure('duplicate JSON key: x', audit.strict, b'{"x":1,"x":2}')
        path = 'src/source-build-manifest.json'
        m = audit.strict(self.tree[path]); m['native_units'][1]['name'] = m['native_units'][0]['name']
        tree = dict(self.tree); tree[path] = json.dumps(m).encode()
        self.failure('duplicate unit name', audit.units, tree, self.candidate, self.prep)
        m = audit.strict(self.tree[path]); m['native_units'][1]['curated_unit'] = m['native_units'][0]['curated_unit']
        tree[path] = json.dumps(m).encode()
        self.failure('duplicate unit source', audit.units, tree, self.candidate, self.prep)

    def test_inner_transform_mutations(self):
        p = self.prep
        raw = self.tree[p['SOURCE']].replace(p['OLD_10408'], p['NEIGHBOR'], 1)
        for replacement in (b'', p['OLD'] * 2):
            self.failure('10402 original block count', audit.transform, raw.replace(p['OLD'], replacement, 1), p)
        self.failure('10402/10408 adjacency', audit.transform, raw.replace(p['BETWEEN'], b'\n', 1), p)
        candidate = audit.transform(raw, p) + b'outside change'
        self.failure('candidate extra source changes', audit.validate_candidate, raw, candidate, p['LEAF'], p)

    def test_swapped_unit_mapping_is_unresolved(self):
        path = 'src/source-build-manifest.json'
        m = audit.strict(self.tree[path])
        a, b = m['native_units'][:2]
        a['curated_unit'], b['curated_unit'] = b['curated_unit'], a['curated_unit']
        tree = dict(self.tree); tree[path] = json.dumps(m).encode()
        # Continuity catches this particular swap against the local eight manifest;
        # it is not an independent policy proving the historical mapping correct.
        self.failure('unit continuity', audit.units, tree, self.candidate, self.prep)

    def test_reference_mutation(self):
        raw = (audit.ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin').read_bytes()
        self.failure('reference full hash', audit.reference, raw[:-1] + bytes([raw[-1] ^ 1]), self.prep)
        p = 0x10470-0x8000
        self.failure('reference caller bytes', audit.reference, raw[:p] + bytes([raw[p] ^ 1]) + raw[p+1:], self.prep)
        p = 0x10402-0x8000
        self.failure('reference leaf bytes', audit.reference, raw[:p] + bytes([raw[p] ^ 1]) + raw[p+1:], self.prep)

if __name__ == '__main__': unittest.main()
