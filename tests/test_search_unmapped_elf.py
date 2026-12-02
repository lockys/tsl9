import importlib.util
from pathlib import Path
import struct
import tempfile
import types
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('search_unmapped_elf', ROOT / 'scripts/search_unmapped_elf.py')
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def elf(payload=b'abcdef', segments=None):
    segments = segments or [(0x100, 0x8000, 0x8000, len(payload), len(payload))]
    header = struct.pack('<16sHHIIIIIHHHHHH', b'\x7fELF\x01\x01\x01' + b'\0' * 9,
                         2, 243, 1, 0, 52, 0, 0, 52, 32, len(segments), 0, 0, 0)
    ph = b''.join(struct.pack('<IIIIIIII', 1, pos, va, pa, size, mem, 5, 1)
                  for pos, va, pa, size, mem in segments)
    return header + ph + b'\0' * (0x100 - len(header) - len(ph)) + payload


class ElfSearch(unittest.TestCase):
    def test_matching_offset_and_missing(self):
        self.assertEqual(mod.matches(b'cde', elf()), [{'file_offset': 0x102, 'virtual_address': 0x8002, 'physical_address': 0x8002}])
        self.assertEqual(mod.matches(b'xyz', elf()), [])
        self.assertEqual(mod.matches(b'def\0', elf()), [])  # memsz is not file-backed

    def test_ambiguous_and_hole(self):
        data = elf(b'ababab')
        self.assertEqual(len(mod.matches(b'ab', data)), 2)
        data = elf(b'abcdef', [(0x100, 0x1000, 0x1000, 3, 3), (0x103, 0x1004, 0x1004, 3, 3)])
        self.assertEqual(mod.matches(b'abcdef', data), [])

    def test_generated_roots_are_sorted_deduplicated_and_bounded(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ('build/z.elf', 'build/nested/a.ELF', 'candidate-bin/b.elf', 'other/no.elf'):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(elf())
            with mock.patch.object(mod.subprocess, 'check_output', return_value=b'build/z.elf\0'):
                names, rejected = mod.discover_elfs(root)
                self.assertEqual(names, ['build/nested/a.ELF', 'build/z.elf', 'candidate-bin/b.elf'])
                self.assertEqual(rejected, [])
                with mock.patch.object(mod, 'MAX_ELFS', 2):
                    with self.assertRaisesRegex(ValueError, 'count budget'):
                        mod.discover_elfs(root)

    def test_symlink_directory_is_not_followed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'build').mkdir()
            try:
                (root / 'build' / 'loop').symlink_to(root / 'build', target_is_directory=True)
            except OSError:
                self.skipTest('directory symlinks unavailable')
            with mock.patch.object(mod.subprocess, 'check_output', return_value=b''):
                names, rejected = mod.discover_elfs(root)
            self.assertEqual(names, [])
            self.assertEqual(rejected[0]['path'], 'build/loop')

    def test_scan_generated_mapping_and_rejection(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'build').mkdir()
            (root / 'build' / 'match.elf').write_bytes(elf())
            (root / 'input.bin').write_bytes(b'cde')
            gap = types.SimpleNamespace(MAX_SIZE=100, discover=lambda _: [dict(
                path='input.bin', size=3, sha256=mod.digest(b'cde'), classification='unmapped_bin')])
            fake_import = types.SimpleNamespace(util=types.SimpleNamespace(
                spec_from_file_location=lambda *_: types.SimpleNamespace(loader=types.SimpleNamespace(exec_module=lambda _: None)),
                module_from_spec=lambda _: gap))
            with mock.patch.object(mod.subprocess, 'check_output', return_value=b''), \
                 mock.patch.object(mod, 'importlib', fake_import):
                result = mod.scan(root)
                self.assertEqual(result['discovered_elf_count'], 1)
                self.assertEqual(result['bins'][0]['classification'], 'unique_candidate')
                self.assertEqual(result['bins'][0]['matches'][0]['virtual_address'], 0x8002)
                (root / 'build' / 'bad.elf').write_bytes(b'bad')
                self.assertEqual(mod.scan(root)['bins'][0]['classification'], 'incomplete_search')

    def test_reject_truncated_and_budget(self):
        with self.assertRaises(ValueError):
            mod.matches(b'abc', elf()[:-1])
        data = bytearray(elf())
        struct.pack_into('<I', data, 28, 0xfffffff0)
        with self.assertRaises(ValueError):
            mod.loads(data)
        with self.assertRaises(ValueError):
            mod.loads(b'x' * (mod.MAX_FILE + 1))


if __name__ == '__main__':
    unittest.main()
