import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('scanner', ROOT / 'scripts/scan-candidate-source-encodings.py')
scanner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scanner)


class ScanTests(unittest.TestCase):
    def test_comments_and_line_numbers(self):
        text = '/* .byte 3 */\n// .word 4\nuint8_t x[] = {0x12};\nPORT(".insn r 1");\n'
        hits = scanner.scan(text)
        self.assertEqual([(x['line'], x['kind']) for x in hits],
                         [(3, 'array-initializer'), (4, 'inline-asm-or-port'), (4, 'quoted-directive')])

    def test_builder_fragments_and_fail_closed_snapshot(self):
        paths = scanner.fragment_inputs(ROOT)
        self.assertIn('src/native/receive/ota_entry_14056.inc', paths)
        entry = next(x for x in scanner.inventory(ROOT) if x['path'] == 'src/native/receive/ota_entry_14056.inc')
        self.assertEqual(entry['origin'], 'builder-fragment')
        self.assertTrue(any(x['kind'] == 'inline-asm-or-port' for x in entry['matches']))
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ('scripts/build-v4160-source-candidate.py', 'scripts/source-ota-epilogue.py',
                         'scripts/candidate-fragment-snapshot.json', 'src/source-build-manifest.json', *paths):
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((ROOT / name).read_bytes())
            (root / 'src/source-build-manifest.json').write_text('{"files": []}')
            scanner.inventory(root)
            victim = root / paths[0]
            original = victim.read_bytes()
            victim.unlink()
            with self.assertRaises(FileNotFoundError):
                scanner.inventory(root)
            victim.write_bytes(original + b'\n/* altered */\n')
            with self.assertRaisesRegex(ValueError, 'hash mismatch'):
                scanner.inventory(root)
            victim.write_bytes(original)
            snapshot_path = root / 'scripts/candidate-fragment-snapshot.json'
            snapshot = json.loads(snapshot_path.read_text())
            del snapshot['fragments'][paths[0]]
            snapshot_path.write_text(json.dumps(snapshot))
            with self.assertRaisesRegex(ValueError, 'inventory mismatch'):
                scanner.inventory(root)

    def test_real_negative_and_positive(self):
        text = (ROOT / 'src/native/receive/remaining_record_dispatch.c').read_text(encoding='utf-8')
        hits = scanner.scan(text)
        self.assertTrue(any(x['line'] == 25 and x['kind'] == 'inline-asm-or-port' for x in hits))
        self.assertFalse(any(x['kind'] == 'array-initializer' and x['line'] == 25 for x in hits))
        opaque = (ROOT / 'src/native/receive/opaque_allowed_gaps.c').read_text(encoding='utf-8')
        self.assertTrue(any(x['kind'] == 'array-initializer' and x['line'] == 9 for x in scanner.scan(opaque)))


if __name__ == '__main__':
    unittest.main()
