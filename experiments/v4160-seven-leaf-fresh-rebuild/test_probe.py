import importlib.util
import os
from pathlib import Path
import stat
import tempfile
import unittest
from unittest import mock

spec = importlib.util.spec_from_file_location('probe', Path(__file__).with_name('probe.py'))
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)

class InventoryTests(unittest.TestCase):
    def test_source_byte_mutation_changes_inventory(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            source = root / 'unit.c'
            source.write_bytes(b'int x;\n')
            expected = probe.inventory(root, root)
            source.write_bytes(b'int y;\n')
            self.assertNotEqual(probe.inventory(root, root), expected)

    def test_root_and_ancestor_reparse_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            tree = base / 'ancestor' / 'tree'
            tree.mkdir(parents=True)
            real = Path.lstat
            for target in (base, tree.parent, tree):
                def fake(path, *args, **kwargs):
                    info = real(path, *args, **kwargs)
                    if path == target:
                        return mock.Mock(st_mode=info.st_mode, st_file_attributes=0x400)
                    return info
                with self.subTest(target=target), mock.patch.object(Path, 'lstat', fake):
                    with self.assertRaisesRegex(ValueError, 'reparse'):
                        probe.inventory(tree, base)

    def test_special_file_rejected_before_read(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            child = root / 'special'
            child.touch()
            real = Path.lstat
            def fake(path, *args, **kwargs):
                if path == child: return mock.Mock(st_mode=stat.S_IFIFO, st_file_attributes=0)
                return real(path, *args, **kwargs)
            with mock.patch.object(Path, 'lstat', fake), mock.patch.object(Path, 'read_bytes', side_effect=AssertionError('read special')):
                with self.assertRaisesRegex(ValueError, 'special file'):
                    probe.inventory(root, root)

    def test_symlink(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / 'target').mkdir()
            try:
                os.symlink(root / 'target', root / 'link', target_is_directory=True)
            except OSError as exc:
                self.skipTest('cannot create real symlink: ' + str(exc))
            with self.assertRaisesRegex(ValueError, 'symlink'):
                probe.inventory(root, root)

    def test_outside_boundary(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            with self.assertRaisesRegex(ValueError, 'outside boundary'):
                probe.check_ancestors(root, root / 'other')

if __name__ == '__main__':
    unittest.main()
