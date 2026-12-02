#!/usr/bin/env python3
"""Synthetic tests: no pinned repository dependencies or tools are loaded."""
import copy
import hashlib
from pathlib import Path
import runpy
import tempfile
import types
import unittest
from unittest.mock import patch

m = types.SimpleNamespace(**runpy.run_path(str(Path(__file__).with_name('verify.py'))))


class WitnessTests(unittest.TestCase):
    def setUp(self):
        self.names = sorted(m.EXTERNAL)
        self.result = {'passed': True, 'external_targets': {
            name: {'address': index + 1} for index, name in enumerate(self.names)}}
        self.old = {name: index + 1 for index, name in enumerate(self.names)}
        self.old['destination'] = 999

    def validate(self):
        return m.decoded_witness(self.result, self.old)

    def use_distinct_equal_addresses(self):
        for index, name in enumerate(self.names):
            text = str(0x10000000 + index)
            decoded, spec = int(text), int(text)
            self.assertEqual(decoded, spec)
            self.assertIsNot(decoded, spec)
            self.result['external_targets'][name]['address'] = decoded
            self.old[name] = spec

    def test_witness_preserves_decoded_address_objects(self):
        self.use_distinct_equal_addresses()
        witness = self.validate()
        self.assertIsNot(witness, self.old)
        for name in self.names:
            self.assertIs(witness[name], self.result['external_targets'][name]['address'])
            self.assertIsNot(witness[name], self.old[name])

    def test_decoded_values_and_destination(self):
        got = self.validate()
        self.assertEqual(got, self.old)
        self.assertIsNot(got, self.old)
        self.assertEqual(len(got), 19)
        self.result['external_targets'][self.names[0]]['address'] = 888
        self.old[self.names[0]] = 888
        self.assertEqual(self.validate()[self.names[0]], 888)

    def test_missing_decoded(self):
        del self.result['external_targets'][self.names[0]]
        with self.assertRaisesRegex(ValueError, 'inventory'): self.validate()

    def test_extra_decoded(self):
        self.result['external_targets']['injected'] = {'address': 22}
        with self.assertRaisesRegex(ValueError, 'inventory'): self.validate()

    def test_duplicate_and_missing_name(self):
        # Duplicate entries in a source ledger collapse to a missing dict key.
        entries = [(n, {'address': i + 1}) for i, n in enumerate(self.names)]
        entries[-1] = entries[0]
        self.result['external_targets'] = dict(entries)
        with self.assertRaisesRegex(ValueError, 'inventory'): self.validate()

    def test_modified_decoded_vs_old(self):
        self.result['external_targets'][self.names[0]]['address'] += 50
        with self.assertRaisesRegex(ValueError, 'spec/decoded mismatch'): self.validate()

    def test_modified_old_vs_decoded(self):
        self.old[self.names[0]] += 50
        with self.assertRaisesRegex(ValueError, 'spec/decoded mismatch'): self.validate()

    def test_destination_is_not_external(self):
        bad = frozenset(self.names[:-1] + ['destination'])
        with self.assertRaisesRegex(ValueError, 'destination collision'):
            m.decoded_witness(self.result, self.old, bad)
        self.result['external_targets']['destination'] = {'address': 999}
        with self.assertRaisesRegex(ValueError, 'inventory'): self.validate()

    def test_collision_including_destination(self):
        self.old['destination'] = 1
        with self.assertRaisesRegex(ValueError, 'duplicate witness address'): self.validate()
        self.old['destination'] = 999
        self.old[self.names[1]] = 1
        self.result['external_targets'][self.names[1]]['address'] = 1
        with self.assertRaisesRegex(ValueError, 'duplicate witness address'): self.validate()

    def test_invalid_decoded_shapes_and_values(self):
        for item in (None, [], {'address': True}, {'address': -1}, {'address': 2**32}, {}):
            with self.subTest(item=item):
                self.result['external_targets'][self.names[0]] = item
                with self.assertRaises(ValueError): self.validate()
        for target in (None, [], {'unexpected': {}}, False):
            self.result['external_targets'] = target
            with self.assertRaises(ValueError): self.validate()

    def test_false_or_non_boolean_pass(self):
        for passed in (False, 1, None):
            self.result['passed'] = passed
            with self.assertRaises(ValueError): self.validate()

    def test_spec_witness_shapes_and_names(self):
        for change in ('missing', 'extra', 'bool', 'destination'):
            old = copy.deepcopy(self.old)
            if change == 'missing': del old[self.names[0]]
            if change == 'extra': old['extra'] = 20
            if change == 'bool': old[self.names[0]] = True
            if change == 'destination': old['destination'] = True
            with self.subTest(change=change), self.assertRaises(ValueError):
                m.decoded_witness(self.result, old)

    def test_reject_dict_subclasses_and_forged_inventory(self):
        class Spoof(dict):
            def __iter__(self): return iter(self.names)
        self.result['external_targets'] = Spoof(self.result['external_targets'])
        with self.assertRaises(ValueError): self.validate()

    def test_hash_gate_before_execution_and_same_snapshot(self):
        with tempfile.TemporaryDirectory(prefix='.synthetic-', dir=Path(__file__).parent) as folder:
            path = Path(folder) / 'module.py'
            payload = b'answer = 42\n'
            with path.open('xb') as f: f.write(payload)
            digest = hashlib.sha256(payload).hexdigest()
            self.assertEqual(m.load_pinned(path, digest, 'synthetic').answer, 42)
            with self.assertRaisesRegex(ValueError, 'SHA-256 mismatch'):
                m.load_pinned(path, '0' * 64, 'synthetic')
            class ReadOnce:
                def __init__(self): self.count = 0
                def read_bytes(self):
                    self.count += 1
                    return payload if self.count == 1 else b'raise RuntimeError()'
                def __str__(self): return '<synthetic>'
            snapshot = ReadOnce()
            self.assertEqual(m.load_pinned(snapshot, digest, 'synthetic').answer, 42)
            self.assertEqual(snapshot.count, 1)

    def test_replay_receives_fresh_decoded_witness(self):
        self.use_distinct_equal_addresses()
        class Data:
            def read_bytes(self): return b'pinned-snapshot'
        source = Path(__file__).read_bytes()
        class SourcePath:
            def read_bytes(self): return source
        class Root:
            def __truediv__(self, other): return SourcePath()
        old = dict(self.old)
        spec_values = dict(old)
        received = []
        ref = types.SimpleNamespace(EXTERNAL=m.EXTERNAL, STRICT_SHA=m.STRICT_SHA,
            STRICT=Data(), witnesses=lambda *args: old,
            parse_elf=lambda reader, path: None)
        def modes(run_one):
            old[self.names[0]] = 123456  # mutation after construction cannot alter link input
            run_one('c'); run_one('cpp')
            return False
        ref.run_modes = modes
        ref.run_mode = lambda mode, root, env, q, strict, p, reader, flags, unit, src, split, leaf, names, regions, image, base, witness, clang, lld: received.append((mode, witness))
        decoder = types.SimpleNamespace(verify=lambda *args: self.result, parse_spec=lambda _: {'regions': []})
        regions = [{'bytes': 13}] * 67 + [{'bytes': 39}]
        layout = types.SimpleNamespace(SPEC_PATH=Data(), BIN_PATH=Data(), BASE=0x8000,
            verify=lambda *args: None, parse_spec=lambda _: {},
            validate_windows=lambda *args: regions, source_inventory=lambda *args: [])
        p = types.SimpleNamespace(SOURCE='source', ORIGIN='origin', MANIFEST=Data(),
            RELA_GUARD=Data(), RELA_GUARD_SHA='hash', checked=lambda *args: None,
            manifest_check=lambda *args: {}, split=lambda _: b'split', FLAGS_SCRIPT=Data(), FLAGS_SHA='hash',
            PARSER=Data(), PARSER_SHA='hash',
            load_pinned=lambda path, sha, name: types.SimpleNamespace(flags=lambda *args: [], ELF=lambda _: None))
        q = types.SimpleNamespace(load_previous=lambda: p, COMMENT_GUARD=Data(), COMMENT_GUARD_SHA='hash',
            checked=lambda data, *args: data, LEAF=Data(), LEAF_SHA='hash',
            tool=lambda *args: None, CLANG_SHA='hash', LLD_SHA='hash')
        strict = types.SimpleNamespace(PARTIAL=Data(), PARTIAL_SHA='hash', LAYOUT=Data(), LAYOUT_SHA='hash',
            load=lambda path, sha, name: q if name == 'partial' else layout)
        def loader(path, sha, name): return {'reference_link': ref, 'reference_targets': decoder, 'strict': strict}[name]
        with patch.dict(m.run.__globals__, {'load_pinned': loader, 'ROOT': Root()}):
            m.run(Path('clang'), Path('lld'))
        self.assertEqual([mode for mode, _ in received], ['c', 'cpp'])
        for _, witness in received:
            self.assertIsNot(witness, old)
            self.assertEqual(witness, self.old)
            self.assertNotEqual(witness[self.names[0]], old[self.names[0]])
            for name in self.names:
                self.assertIs(witness[name], self.result['external_targets'][name]['address'])
                self.assertIsNot(witness[name], spec_values[name])

    def test_hash_failure_never_executes_payload(self):
        class BadPath:
            def read_bytes(self): return b'raise RuntimeError("executed")'
            def __str__(self): return '<bad>'
        with self.assertRaisesRegex(ValueError, 'SHA-256 mismatch'):
            m.load_pinned(BadPath(), '0' * 64, 'bad')


if __name__ == '__main__':
    unittest.main()
