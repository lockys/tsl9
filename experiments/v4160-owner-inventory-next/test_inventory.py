import collections
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest
from unittest import mock

spec = importlib.util.spec_from_file_location('inventory', Path(__file__).with_name('inventory.py'))
subject = importlib.util.module_from_spec(spec)
spec.loader.exec_module(subject)


class InventoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = subject.inventory()

    def test_totals_order_and_composite(self):
        result = self.result
        self.assertEqual((result['bytes'], result['sections'], result['owner_count']), (73672, 6266, 124))
        self.assertEqual(result['owners'], sorted(result['owners'], key=lambda x: (-x['bytes'], x['owner'])))
        self.assertEqual(result['owners'][0]['owner'], 'src/native/receive/remaining_record_dispatch.c')
        self.assertEqual(result['owners'][0]['bytes'], 6022)
        composite = next(x for x in result['owners'] if x['owner'] == subject.COMPOSITE)
        self.assertEqual(composite['kind'], 'synthetic-postpass-composite')
        self.assertIsNone(composite['hints'])
        counts = collections.Counter()
        for owner in result['owners']:
            counts.update(owner['coverage_classification_bytes'])
        self.assertEqual(counts, {'unclassified-source-or-composite': 73551, 'opaque-byte-carrier': 121})

    def test_actual_snapshots_checked(self):
        originals = subject.checked_bytes
        seen = []
        def check(path, digest):
            seen.append(path)
            return originals(path, digest)
        with mock.patch.object(subject, 'checked_bytes', side_effect=check):
            subject.inventory()
        self.assertEqual(len(seen), 2 + sum(x['kind'] == 'source-file' for x in self.result['owners']))
        self.assertEqual(len(set(seen)), len(seen))

    def test_bad_hash_rejected(self):
        with self.assertRaisesRegex(ValueError, 'SHA-256 mismatch'):
            subject.checked_bytes(subject.ROOT / subject.COVERAGE, '0' * 64)

    def test_mutated_owner_rejected(self):
        original = subject.checked_bytes
        def check(path, digest):
            if path.name == 'remaining_record_dispatch.c':
                return original(path, '0' * 64)
            return original(path, digest)
        with mock.patch.object(subject, 'checked_bytes', side_effect=check):
            with self.assertRaisesRegex(ValueError, 'SHA-256 mismatch'):
                subject.inventory()

    def test_unknown_owner_rejected(self):
        original = subject.checked_bytes
        def check(path, digest):
            data = original(path, digest)
            if path == subject.ROOT / subject.COVERAGE:
                obj = json.loads(data)
                obj['records'][0]['owner'] = 'src/unknown.c'
                return json.dumps(obj).encode()
            return data
        with mock.patch.object(subject, 'checked_bytes', side_effect=check):
            with self.assertRaisesRegex(ValueError, 'Owner missing'):
                subject.inventory()

    def test_hints_are_lexical_not_a_parser(self):
        self.assertEqual(subject.hints('/* asm .byte naked */ unsigned char buf[3];'),
                         dict(asm_keyword=True, byte_directive=True, byte_array_declaration=True, naked_attribute=True))
        self.assertFalse(any(subject.hints('int f(void) { return 1; }').values()))

    def test_digest_function(self):
        path = mock.Mock(spec=Path)
        path.read_bytes.return_value = b'test'
        self.assertEqual(subject.checked_bytes(path, hashlib.sha256(b'test').hexdigest()), b'test')


if __name__ == '__main__':
    unittest.main()
