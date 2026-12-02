import errno
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import audit


class MaterializationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.root = self.base / 'tree'
        self.root.mkdir()
        self.outside = self.base / 'outside'
        self.outside.write_bytes(b'unchanged')
        self.addCleanup(self.check_outside)
        self.entries = [('a/file', b'one'), ('other', b'two')]

    def check_outside(self):
        self.assertEqual(self.outside.read_bytes(), b'unchanged')

    def test_disk_and_inventory_mutations(self):
        frozen = audit.materialize(self.root, self.entries)
        self.entries[0] = ('a/file', b'mutated input')
        audit.verify(self.root, frozen.items())
        self.assertEqual((self.root / 'a/file').read_bytes(), b'one')
        (self.root / 'other').unlink()
        with self.assertRaises(ValueError): audit.verify(self.root, frozen.items())
        (self.root / 'other').write_bytes(b'two')
        (self.root / 'extra').write_bytes(b'x')
        with self.assertRaises(ValueError): audit.verify(self.root, frozen.items())
        (self.root / 'extra').unlink()
        (self.root / 'a/file').write_bytes(b'changed')
        with self.assertRaises(ValueError): audit.verify(self.root, frozen.items())
        (self.root / 'a/file').write_bytes(b'one')
        (self.root / 'extra-dir').mkdir()
        with self.assertRaises(ValueError): audit.verify(self.root, frozen.items())

    def test_reject_bad_inputs_before_writes(self):
        bad = [[('x', b'a'), ('x', b'b')], [('x', b'a'), ('X', b'b')],
               [('a', b'a'), ('a/b', b'b')], [('a/b', b'a'), ('a', b'b')],
               [('A/x', b'a'), ('a/y', b'b')]]
        for name in ['../outside', '/absolute', 'a//b', './x', 'a/../x', 'a\\b',
                     'CON.txt', 'foo/NUL', 'x.', 'x ', 'x:y', 'x\x00y', 'é']:
            bad.append([(name, b'bad')])
        for entries in bad:
            with self.subTest(entries=entries), self.assertRaises(ValueError):
                audit.materialize(self.root, entries)
            self.assertEqual(list(self.root.iterdir()), [])

    def symlink(self, link, target, directory=False):
        try:
            link.symlink_to(target, target_is_directory=directory)
        except OSError as exc:
            if ((os.name == 'nt' and getattr(exc, 'winerror', None) == 1314)
                    or (os.name != 'nt' and exc.errno in
                        (errno.ENOTSUP, errno.EOPNOTSUPP, errno.EPERM, errno.EACCES))):
                self.skipTest('symlink creation unavailable: ' + str(exc))
            raise

    def test_symlink_skip_classification(self):
        link = mock.Mock()
        for platform, code, winerror, skipped in [
                ('nt', errno.EACCES, 1314, True),
                ('nt', errno.EACCES, 9999, False),
                ('nt', errno.EPERM, None, False),
                ('posix', errno.EPERM, None, True),
                ('posix', errno.ENOENT, None, False)]:
            with self.subTest(platform=platform, code=code, winerror=winerror):
                error = OSError(code, 'injected')
                error.winerror = winerror
                link.symlink_to.side_effect = error
                with mock.patch('os.name', platform):
                    with self.assertRaises(unittest.SkipTest if skipped else OSError):
                        self.symlink(link, self.outside)

    def test_reserved_names_before_write(self):
        for name in ('CON .txt', 'nul  .log', 'COM1 .c', 'lpt9 .txt'):
            with self.subTest(name=name):
                with self.assertRaisesRegex(ValueError, '^invalid path component$'):
                    audit.materialize(self.root, [('safe', b'ok'), (name, b'bad')])
                self.assertFalse((self.root / 'safe').exists())

    def test_length_preflight_before_write(self):
        for name, reason in [('x' * 241, 'path component exceeds 240 characters'),
                             ('dir/' * 60 + 'x', 'full path exceeds 240 UTF-16 code units')]:
            with self.subTest(name=name):
                with self.assertRaisesRegex(ValueError, '^' + reason + '$'):
                    audit.materialize(self.root, [('safe', b'ok'), (name, b'bad')])
                self.assertFalse((self.root / 'safe').exists())

    def test_file_link_after_write(self):
        frozen = audit.materialize(self.root, self.entries)
        (self.root / 'other').unlink()
        self.symlink(self.root / 'other', self.outside)
        with self.assertRaisesRegex(ValueError, 'symlink or reparse point'):
            audit.verify(self.root, frozen.items())

    def test_directory_link_after_write(self):
        frozen = audit.materialize(self.root, [('file', b'ok')])
        self.symlink(self.root / 'linked-dir', self.base, directory=True)
        with self.assertRaisesRegex(ValueError, 'symlink or reparse point'):
            audit.verify(self.root, frozen.items())

    def test_root_link_after_write(self):
        frozen = audit.materialize(self.root, self.entries)
        link = self.base / 'root-link'
        self.symlink(link, self.root, directory=True)
        with self.assertRaisesRegex(ValueError, 'symlink or reparse point'):
            audit.verify(link, frozen.items())

    def test_ancestor_link_after_write(self):
        frozen = audit.materialize(self.root, self.entries)
        link = self.base / 'ancestor-link'
        self.symlink(link, self.base, directory=True)
        with self.assertRaisesRegex(ValueError, 'symlink or reparse point'):
            audit.verify(link / 'tree', frozen.items())

    def test_materialize_root_link(self):
        sentinel = self.base / 'sentinel-tree'
        sentinel.mkdir()
        (sentinel / 'existing').write_bytes(b'keep')
        link = self.base / 'root-link'
        self.symlink(link, sentinel, directory=True)
        with self.assertRaisesRegex(ValueError, 'symlink or reparse point'):
            audit.materialize(link, [('new-file', b'new')])
        self.assertEqual({p.name: p.read_bytes() for p in sentinel.iterdir()},
                         {'existing': b'keep'})

    def test_materialize_root_ancestor_link(self):
        sentinel = self.base / 'sentinel-tree'
        sentinel.mkdir()
        target = sentinel / 'target'
        target.mkdir()
        (target / 'existing').write_bytes(b'keep')
        link = self.base / 'ancestor-link'
        self.symlink(link, sentinel, directory=True)
        with self.assertRaisesRegex(ValueError, 'symlink or reparse point'):
            audit.materialize(link / 'target', [('new-file', b'new')])
        self.assertEqual(list(sentinel.iterdir()), [target])
        self.assertEqual({p.name: p.read_bytes() for p in target.iterdir()},
                         {'existing': b'keep'})

    def test_link_rejected_before_write(self):
        self.symlink(self.root / 'link', self.outside)
        with self.assertRaisesRegex(ValueError, 'symlink or reparse point'):
            audit.verify(self.root, [])
        with self.assertRaises(ValueError):
            audit.materialize(self.root, [('link', b'x')])

    def test_failure_temporary_directory_cleanup(self):
        location = None
        with self.assertRaises(OSError):
            with tempfile.TemporaryDirectory(dir=self.base) as tmp:
                location = Path(tmp)
                with mock.patch('audit.verify', side_effect=OSError('injected')):
                    audit.materialize(location, [('x', b'written')])
        self.assertFalse(location.exists())


if __name__ == '__main__':
    unittest.main()
