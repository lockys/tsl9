#!/usr/bin/env python3
"""Focused negative tests of the unmodified verifier in a disposable tree."""
import errno
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import investigate


def checked_path(root, rel, directory=False):
    """Lexically contain rel and lstat every component, including ancestors."""
    root = Path(os.path.abspath(root))
    rel = Path(rel)
    if rel.is_absolute() or '..' in rel.parts or rel.drive:
        raise ValueError('unsafe path: ' + str(rel))
    path = root / rel
    parts = list(reversed(path.parents)) + [path]
    for component in parts:
        info = component.lstat()
        if (stat.S_ISLNK(info.st_mode) or
                getattr(info, 'st_file_attributes', 0) & 0x400):
            raise ValueError('link or reparse point: ' + str(component))
        if component != path or directory:
            if not stat.S_ISDIR(info.st_mode):
                raise ValueError('not a directory: ' + str(component))
        elif not stat.S_ISREG(info.st_mode):
            raise ValueError('not a regular file: ' + str(component))
    return path


def checked_tree(root, rel):
    tree = checked_path(root, rel, directory=True)
    def visit(directory):
        with os.scandir(directory) as entries:
            for entry in entries:
                path = Path(entry.path)
                info = path.lstat()
                if stat.S_ISDIR(info.st_mode) and not (getattr(info, 'st_file_attributes', 0) & 0x400):
                    checked_path(root, path.relative_to(root), directory=True)
                    visit(path)
                else:
                    checked_path(root, path.relative_to(root))
    visit(tree)
    return tree


class OwnedTempRoot:
    def __enter__(self):
        checked_path(tempfile.gettempdir(), '.', directory=True)
        self.temp = tempfile.TemporaryDirectory(prefix='a968-owned-')
        self.path = Path(os.path.abspath(self.temp.name))
        checked_path(self.path, '.', directory=True)
        return self

    def __exit__(self, *args):
        self.temp.cleanup()
        self.path = None


def prepare_destination(owner, dest):
    if not isinstance(owner, OwnedTempRoot) or owner.path is None:
        raise ValueError('destination requires an active owned temporary root')
    root = owner.path
    dest = Path(os.path.abspath(dest))
    try:
        rel = dest.relative_to(root)
    except ValueError:
        raise ValueError('destination outside owned root: ' + str(dest))
    if not rel.parts:
        raise ValueError('destination is owned root')
    # Validate every existing component before creating anything, including the
    # destination itself. Missing components are created one at a time below.
    missing = False
    for component in list(reversed(dest.parents)) + [dest]:
        if missing:
            continue
        try:
            info = component.lstat()
        except FileNotFoundError:
            missing = True
            continue
        if component == dest:
            raise FileExistsError('destination already exists: ' + str(dest))
        if (stat.S_ISLNK(info.st_mode) or
                getattr(info, 'st_file_attributes', 0) & 0x400 or
                not stat.S_ISDIR(info.st_mode)):
            raise ValueError('unsafe destination ancestor: ' + str(component))
    parent = root
    checked_path(parent, '.', directory=True)
    for part in rel.parts[:-1]:
        parent = parent / part
        try:
            parent.lstat()
        except FileNotFoundError:
            parent.mkdir()
        checked_path(parent, '.', directory=True)
    # Recheck the entire chain and require the leaf still to be absent.
    checked_path(parent, '.', directory=True)
    try:
        dest.lstat()
    except FileNotFoundError:
        return dest
    raise FileExistsError('destination already exists: ' + str(dest))


def copy_snapshot(root, rel, dest, owner):
    dest = prepare_destination(owner, dest)
    source = checked_tree(root, rel)
    shutil.copytree(source, dest, symlinks=True,
                    ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
    checked_tree(dest, '.')


def copy_file(root, rel, dest, owner):
    dest = prepare_destination(owner, dest)
    shutil.copy2(checked_path(root, rel), dest, follow_symlinks=False)
    checked_path(dest.parent, dest.name)


class InvestigationTests(unittest.TestCase):
    def symlink_or_skip(self, link, target, **kwargs):
        try:
            link.symlink_to(target, **kwargs)
        except NotImplementedError as exc:
            self.skipTest('symlink creation unavailable: ' + str(exc))
        except OSError as exc:
            unsupported = {errno.EPERM, errno.EACCES, errno.ENOSYS,
                           getattr(errno, 'ENOTSUP', errno.ENOSYS),
                           getattr(errno, 'EOPNOTSUPP', errno.ENOSYS)}
            if exc.errno in unsupported or getattr(exc, 'winerror', None) in (5, 1314):
                self.skipTest('symlink creation unavailable: ' + str(exc))
            raise

    def test_destination_reparse_and_existing_file_rejected_before_copy(self):
        with OwnedTempRoot() as owner:
            root = owner.path
            ancestor = root / 'ancestor'
            ancestor.mkdir()
            existing = ancestor / 'existing'
            existing.write_bytes(b'data')
            real_lstat = Path.lstat
            for bad, mode in ((ancestor, 'reparse'), (existing, 'reparse'), (existing, 'link')):
                for source in ('unreadable', 'unreadable/target'):
                    def fake_lstat(path, *args, **kwargs):
                        if path == root / 'unreadable':
                            raise PermissionError('source target or ancestor unreadable')
                        result = real_lstat(path, *args, **kwargs)
                        if path == bad:
                            return mock.Mock(st_mode=(stat.S_IFLNK if mode == 'link' else result.st_mode),
                                             st_file_attributes=(0 if mode == 'link' else 0x400))
                        return result
                    with self.subTest(bad=bad, mode=mode, source=source), mock.patch.object(Path, 'lstat', fake_lstat), \
                         mock.patch.object(shutil, 'copy2') as copy2, \
                         mock.patch.object(shutil, 'copytree') as copytree:
                        dest = ancestor / 'new' if bad == ancestor else existing
                        for operation in (copy_file, copy_snapshot):
                            if bad == ancestor:
                                with self.assertRaises(ValueError) as raised:
                                    operation(root, source, dest, owner)
                                self.assertEqual(str(raised.exception), 'unsafe destination ancestor: ' + str(ancestor))
                            else:
                                with self.assertRaises(FileExistsError) as raised:
                                    operation(root, source, dest, owner)
                                self.assertEqual(str(raised.exception), 'destination already exists: ' + str(dest))
                                self.assertIsNone(raised.exception.errno)
                                self.assertIsNone(raised.exception.filename)
                        copy2.assert_not_called()
                        copytree.assert_not_called()

    def test_destination_boundary_checked_before_mkdir(self):
        with OwnedTempRoot() as owner:
            root = owner.path
            real_lstat = Path.lstat
            for bad in (root, root.parent):
                def fake_lstat(path, *args, **kwargs):
                    result = real_lstat(path, *args, **kwargs)
                    if path == bad:
                        return mock.Mock(st_mode=result.st_mode, st_file_attributes=0x400)
                    return result
                with self.subTest(bad=bad), mock.patch.object(Path, 'lstat', fake_lstat), \
                     mock.patch.object(Path, 'mkdir') as mkdir, \
                     mock.patch.object(shutil, 'copy2') as copy2, \
                     mock.patch.object(shutil, 'copytree') as copytree:
                    for operation in (copy_file, copy_snapshot):
                        with self.assertRaises(ValueError) as raised:
                            operation(root, 'unreadable', root / 'missing' / 'out', owner)
                        self.assertEqual(str(raised.exception), 'unsafe destination ancestor: ' + str(bad))
                    mkdir.assert_not_called()
                    copy2.assert_not_called()
                    copytree.assert_not_called()
            outside = root.parent / 'outside'
            with self.assertRaises(ValueError) as raised:
                copy_file(root, 'unreadable', outside, owner)
            self.assertEqual(str(raised.exception), 'destination outside owned root: ' + str(outside))

    def test_destination_symlink_rejected_before_copy(self):
        with OwnedTempRoot() as owner:
            root = owner.path
            target = root / 'target'
            target.write_bytes(b'untouched')
            link = root / 'link'
            self.symlink_or_skip(link, target)
            with mock.patch.object(shutil, 'copy2') as copy2, \
                 mock.patch.object(shutil, 'copytree') as copytree:
                for operation in (copy_file, copy_snapshot):
                    with self.assertRaises(FileExistsError) as raised:
                        operation(root, 'unreadable', link, owner)
                    self.assertEqual(str(raised.exception), 'destination already exists: ' + str(link))
                    self.assertIsNone(raised.exception.errno)
                    self.assertIsNone(raised.exception.filename)
                copy2.assert_not_called()
                copytree.assert_not_called()
            self.assertEqual(target.read_bytes(), b'untouched')

    def assert_source_guard_before_io(self, owner, cases, fake_lstat):
        with mock.patch.object(Path, 'lstat', fake_lstat), \
             mock.patch.object(Path, 'read_bytes', side_effect=AssertionError('read attempted')) as read, \
             mock.patch.object(Path, 'open', side_effect=AssertionError('open attempted')) as path_open, \
             mock.patch('builtins.open', side_effect=AssertionError('open attempted')) as builtin_open, \
             mock.patch.object(shutil, 'copy2', side_effect=AssertionError('copy attempted')) as copy2, \
             mock.patch.object(shutil, 'copytree', side_effect=AssertionError('copy attempted')) as copytree:
            for operation, source, bad in cases:
                with self.subTest(operation=operation.__name__, source=source):
                    with self.assertRaises(ValueError) as raised:
                        operation(owner.path, source, owner.path / 'out', owner)
                    self.assertEqual(str(raised.exception), 'link or reparse point: ' + str(bad))
            read.assert_not_called()
            path_open.assert_not_called()
            builtin_open.assert_not_called()
            copy2.assert_not_called()
            copytree.assert_not_called()

    def test_copy_rejects_symlink_before_unreadable_target(self):
        with OwnedTempRoot() as owner:
            root = owner.path
            source = root / 'source'
            source.mkdir()
            target = root / 'unreadable-target'  # Deliberately does not exist.
            link = source / 'link'
            self.symlink_or_skip(link, target, target_is_directory=True)
            real_lstat = Path.lstat
            def fake_lstat(path, *args, **kwargs):
                if path == target or target in path.parents or link in path.parents:
                    raise PermissionError('target unreadable')
                return real_lstat(path, *args, **kwargs)
            self.assert_source_guard_before_io(owner, [
                (copy_file, 'source/link/file', link),
                (copy_file, 'source/link', link),
                (copy_snapshot, 'source/link/tree', link),
                (copy_snapshot, 'source', link),
            ], fake_lstat)
            with self.assertRaisesRegex(ValueError, 'unsafe path:'):
                checked_path(root, '../target')

    def test_mock_reparse_rejected_before_unreadable_target(self):
        with OwnedTempRoot() as owner:
            root = owner.path
            source = root / 'source'
            source.mkdir()
            reparse = source / 'reparse'
            reparse.mkdir()
            file_reparse = source / 'file'
            file_reparse.write_bytes(b'data')
            real_lstat = Path.lstat
            def fake_lstat(path, *args, **kwargs):
                if reparse in path.parents:
                    raise PermissionError('target unreadable')
                result = real_lstat(path, *args, **kwargs)
                if path in (reparse, file_reparse):
                    return mock.Mock(st_mode=result.st_mode, st_file_attributes=0x400)
                return result
            self.assert_source_guard_before_io(owner, [
                (copy_file, 'source/reparse/file', reparse),
                (copy_file, 'source/file', file_reparse),
                (copy_snapshot, 'source/reparse/tree', reparse),
                (copy_snapshot, 'source/reparse', reparse),
            ], fake_lstat)
            # Isolate the file so traversal cannot reject the directory first.
            file_tree = root / 'file-tree'
            file_tree.mkdir()
            inner_file = file_tree / 'file'
            inner_file.write_bytes(b'data')
            def fake_file_lstat(path, *args, **kwargs):
                result = real_lstat(path, *args, **kwargs)
                if path == inner_file:
                    return mock.Mock(st_mode=result.st_mode, st_file_attributes=0x400)
                return result
            self.assert_source_guard_before_io(owner, [
                (copy_snapshot, 'file-tree', inner_file),
            ], fake_file_lstat)

    def test_metadata_guards(self):
        with OwnedTempRoot() as owner:
            tree = owner.path / 'tree'
            for name in ('src', 'scripts', 'experiments', 'analysis'):
                copy_snapshot(investigate.ROOT, (investigate.REFERENCE / name).relative_to(investigate.ROOT), tree / name, owner)
            manifest_path = tree / 'src/source-manifest.json'
            manifest = json.loads(manifest_path.read_bytes())
            record = manifest['files'][0]
            command = [sys.executable] + (['-O'] if not __debug__ else []) + ['-B', str(tree / 'scripts/verify-curated-source.py')]

            def invoke():
                return subprocess.run(command, cwd=tree, capture_output=True, text=True)

            self.assertEqual(invoke().returncode, 0)
            for key in ('origin', 'destination'):
                path = tree / record[key]
                original = path.read_bytes()
                try:
                    path.write_bytes(original + b'\n/* changed */\n')
                    result = invoke()
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn('Source hash: ' + record['destination'], result.stderr)
                finally:
                    path.write_bytes(original)
            extra = tree / 'src/unexpected-baseline-test.c'
            try:
                extra.write_bytes(b'int unexpected;\n')
                result = invoke()
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('Complete curated C/C++ inventory', result.stderr)
            finally:
                extra.unlink()
            # A valid-JSON manifest substitution is caught by the outer fixed pin.
            original = manifest_path.read_bytes()
            altered = original + b'\n'
            with self.assertRaisesRegex(ValueError, 'pin mismatch: src/source-manifest.json'):
                investigate.check(altered, investigate.PINS['src/source-manifest.json'], 'src/source-manifest.json')
            self.assertEqual(manifest_path.read_bytes(), original)

    def test_entrypoint_rejects_mutated_pinned_inputs(self):
        # Recreate the input layout under a disposable ROOT; the real entry point
        # derives ROOT from its own location, with no production files changed.
        with OwnedTempRoot() as owner:
            root = owner.path
            script = root / 'experiments/v4160-a968-full-baseline-proof/investigate.py'
            copy_file(investigate.ROOT, Path(investigate.__file__).relative_to(investigate.ROOT), script, owner)
            reference = root / 'experiments/v4160-a968-source-path-integration/tree'
            copy_snapshot(investigate.ROOT, investigate.REFERENCE.relative_to(investigate.ROOT), reference, owner)
            pin_rel = 'experiments/v4160-a968-data-spec-baseline/local-observed-pins.json'
            specs = json.loads(checked_path(investigate.ROOT, pin_rel).read_bytes())
            for rel in [pin_rel, 'src/source-build-manifest.json', *specs]:
                dest = root / rel
                copy_file(investigate.ROOT, rel, dest, owner)
            inputs = [(root / pin_rel, 'local spec pins')]
            inputs += [(root / name if name == 'src/source-build-manifest.json' else reference / name, name)
                       for name in investigate.PINS]
            inputs += [(root / name, name) for name in specs]
            for path, label in inputs:
                with self.subTest(input=label):
                    original = path.read_bytes()
                    try:
                        path.write_bytes(original + b'\n')
                        command = [sys.executable] + (['-O'] if not __debug__ else []) + ['-B', str(script), str(root / 'unused-tools')]
                        result = subprocess.run(command, cwd=root, capture_output=True, text=True)
                        self.assertNotEqual(result.returncode, 0)
                        self.assertIn('FAIL CLOSED: pin mismatch: ' + label, result.stderr)
                    finally:
                        path.write_bytes(original)


if __name__ == '__main__':
    unittest.main()
