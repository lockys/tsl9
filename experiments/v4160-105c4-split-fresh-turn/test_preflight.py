import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest import mock

spec = importlib.util.spec_from_file_location('preflight', Path(__file__).with_name('preflight.py'))
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)


class PreflightTests(unittest.TestCase):
    def test_builtin_pin_manifest(self):
        self.assertEqual(set(p.PINS), {'receipt', 'formal', 'curated', 'stdint', 'clang', 'lld'})
        for _, digest in p.PINS.values():
            self.assertRegex(digest, r'^[0-9a-f]{64}$')
        duplicates = {frozenset((a, b)) for a, (_, x) in p.PINS.items()
                      for b, (_, y) in p.PINS.items() if a != b and x == y}
        self.assertEqual(duplicates, {frozenset(('formal', 'curated'))})

    def test_key_set_rejected_before_reads_or_interpretation(self):
        cases = [(name, {k: v for k, v in p.PINS.items() if k != name},
                  f"invalid pin keys: missing=['{name}'], extra=[]") for name in p.PINS]
        cases.append(('extra', {**p.PINS, 'extra': p.PINS['formal']},
                      "invalid pin keys: missing=[], extra=['extra']"))
        for name, pins, error in cases:
            with self.subTest(name=name), mock.patch.object(p, 'verified') as read, \
                    mock.patch.object(p.json, 'loads') as parse, mock.patch.object(p, 'split') as transform:
                result = p.preflight(pins)
                self.assertFalse(result['passed'])
                self.assertFalse(result['local_checks_passed'])
                self.assertEqual(result['pins_error'], error)
                self.assertEqual(result['pins'], {})
                read.assert_not_called()
                parse.assert_not_called()
                transform.assert_not_called()

    def test_verified_rejects_wrong_hash(self):
        with self.assertRaises(ValueError):
            p.verified(Path(__file__), '0' * 64)

    def test_anchor_exact_and_unique(self):
        self.assertEqual(p.split(b'prefix' + p.ANCHOR + b'suffix'), b'prefix' + p.DECL + b'suffix')
        for source, reason in ((b'', 'expected exactly one anchor, found 0'),
                               (p.ANCHOR + p.ANCHOR, 'expected exactly one anchor, found 2'),
                               (p.ANCHOR.replace(b'0xfffffffc', b'0xfffffffd'), 'expected exactly one anchor, found 0')):
            with self.subTest(reason=reason, source=source), self.assertRaisesRegex(ValueError, '^' + reason + '$'):
                p.split(source)

    def test_each_real_input_mutation_blocks_all_interpretation(self):
        with tempfile.TemporaryDirectory() as directory:
            pins = {}
            for name, (path, digest) in p.PINS.items():
                copy = Path(directory) / name / path.name
                copy.parent.mkdir()
                copy.write_bytes(path.read_bytes())
                pins[name] = (copy, digest)
            good = p.preflight(pins)
            self.assertTrue(good['local_checks_passed'])
            self.assertFalse(good['passed'])
            for name, (path, _) in pins.items():
                with self.subTest(name=name):
                    original = path.read_bytes()
                    try:
                        path.write_bytes(original + b'\x00')
                        with mock.patch.object(p.json, 'loads', wraps=p.json.loads) as parse, mock.patch.object(p, 'split', wraps=p.split) as transform:
                            result = p.preflight(pins)
                        self.assertFalse(result['passed'])
                        self.assertFalse(result['local_checks_passed'])
                        self.assertEqual(list(result['pins']), list(pins))
                        for key in pins:
                            self.assertEqual(result['pins'][key]['status'], 'failed' if key == name else 'match')
                        self.assertEqual(result['pins'][name]['path'], str(path))
                        self.assertTrue(result['pins'][name]['error'].startswith(f'{path}: SHA-256 mismatch: '))
                        self.assertNotIn('receipt_modes', result)
                        self.assertNotIn('in_memory_split', result)
                        parse.assert_not_called()
                        transform.assert_not_called()
                    finally:
                        path.write_bytes(original)


if __name__ == '__main__':
    unittest.main()
