import errno
import hashlib
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import probe


class Tests(unittest.TestCase):
    def test_verified_bytes_after_original_changed(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / 'script.py'
            p.write_bytes(probe.SCRIPT.read_bytes())
            data = probe.snapshot(p)
            p.write_text('raise RuntimeError("untrusted path executed")')
            self.assertEqual(probe.branch_check(data, bytes.fromhex('63618504'), bytes.fromhex('637f8500')), 'branch check passed')
            with self.assertRaisesRegex(ValueError, '^script pin mismatch$'):
                probe.snapshot(p)

    def test_unpinned_nested_import_and_subprocess(self):
        original = probe.snapshot(probe.SCRIPT)
        for extra in (b'\nimport nested_unpinned\n', b'\nimport subprocess; subprocess.run(["unexpected"])\n', b'\nexec("pass")\n'):
            with self.subTest(extra=extra), patch('subprocess.Popen', side_effect=RuntimeError('unexpected subprocess')):
                with self.assertRaisesRegex(ValueError, '^script pin mismatch$'):
                    probe.branch_check(original + extra, b'', b'')

    def test_untrusted_argument_types_rejected_before_execution(self):
        effects = []
        class EvilBytes(bytes):
            def __len__(self):
                effects.append('len')
                return super().__len__()
            def __bytes__(self):
                effects.append('bytes')
                return b''
        class EvilObject:
            def __len__(self):
                effects.append('len')
                return 4
            def __bytes__(self):
                effects.append('bytes')
                return b''
        data = probe.snapshot(probe.SCRIPT)
        ref = bytes.fromhex('63618504')
        candidate = bytes.fromhex('637f8500')
        for index in range(3):
            for bad in (EvilBytes(b'bad'), EvilObject()):
                args = [data, ref, candidate]
                args[index] = bad
                with self.subTest(index=index, kind=type(bad).__name__), \
                     patch('builtins.exec', side_effect=AssertionError('executed')):
                    with self.assertRaisesRegex(TypeError, '^data, ref and candidate must be exact bytes$'):
                        probe.branch_check(*args)
                self.assertEqual(effects, [])

    def test_missing_checker_with_controlled_pin(self):
        data = b'other_symbol = 1\n'
        with patch.object(probe, 'PIN', hashlib.sha256(data).hexdigest()):
            with self.assertRaisesRegex(ValueError, '^missing callable check_branches$'):
                probe.branch_check(data, b'', b'')

    def test_wrong_branch(self):
        data = probe.snapshot(probe.SCRIPT)
        with self.assertRaisesRegex(ValueError, '^not BLTU/BGEU$'):
            probe.branch_check(data, b'\x00'*4, bytes.fromhex('637f8500'))

    def test_symlink(self):
        with tempfile.TemporaryDirectory() as td:
            link = Path(td) / 'link.py'
            try:
                os.symlink(probe.SCRIPT, link)
            except OSError as ex:
                if getattr(ex, 'winerror', None) == 1314 or ex.errno in (errno.EPERM, errno.EACCES, errno.ENOSYS, errno.ENOTSUP):
                    self.skipTest('symlink unavailable: ' + str(ex))
                raise
            with self.assertRaisesRegex(ValueError, '^symlink/reparse$'):
                probe.snapshot(link)

    def test_ancestor_symlink(self):
        with tempfile.TemporaryDirectory() as td:
            target = Path(td) / 'target'
            target.mkdir()
            (target / 'script.py').write_bytes(probe.SCRIPT.read_bytes())
            link = Path(td) / 'link'
            try:
                os.symlink(target, link, target_is_directory=True)
            except OSError as ex:
                if getattr(ex, 'winerror', None) == 1314 or ex.errno in (errno.EPERM, errno.EACCES, errno.ENOSYS, errno.ENOTSUP):
                    self.skipTest('directory symlink unavailable: ' + str(ex))
                raise
            with self.assertRaisesRegex(ValueError, '^symlink/reparse$'):
                probe.snapshot(link / 'script.py')

    def test_ancestor_reparse_guard(self):
        real = Path.lstat
        ancestor = probe.SCRIPT.parent
        def fake(path):
            value = real(path)
            if path == ancestor:
                class Wrapped:
                    st_mode = value.st_mode
                    st_file_attributes = 0x400
                return Wrapped()
            return value
        with patch.object(Path, 'lstat', fake):
            with self.assertRaisesRegex(ValueError, '^symlink/reparse$'):
                probe.snapshot(probe.SCRIPT)

    def test_reparse_guard(self):
        # Synthetic lstat attribute exercises the Windows guard; not an OS junction test.
        real = Path.lstat
        def fake(path):
            value = real(path)
            if path == probe.SCRIPT:
                class Wrapped:
                    st_mode = value.st_mode
                    st_file_attributes = 0x400
                return Wrapped()
            return value
        with patch.object(Path, 'lstat', fake):
            with self.assertRaisesRegex(ValueError, '^symlink/reparse$'):
                probe.snapshot(probe.SCRIPT)

if __name__ == '__main__':
    unittest.main()
