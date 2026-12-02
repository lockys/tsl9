import contextlib
import errno
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import probe


def check_capture(calls, records):
    """Validate observed subprocess argv against independently pinned snapshot records."""
    snapshots = [r for r in records if 'snapshot' in r]
    raw = (Path(__file__).parent / 'expected-manifest.json').read_bytes()
    if hashlib.sha256(raw).hexdigest() != '6faeec1ea938fafd0c70b9d999566a0336bd664ef4f7514845c943ff9df613c5':
        raise ValueError('fixture sha256 mismatch')
    expected = [(entry['group'], entry['name'], entry['sha256']) for entry in json.loads(raw)]
    if len(snapshots) != 16 or len(expected) != 16:
        raise ValueError('snapshot count')
    snapshot_root = Path(snapshots[0]['snapshot']).parent.parent
    for index, (record, (group, name, pin)) in enumerate(zip(snapshots, expected)):
        source = probe.ROOT / 'experiments' / group / 'aggregate' / name
        if record['source'] != str(source) or record['sha256'] != pin:
            raise ValueError('snapshot order or pin mapping')
        if Path(record['snapshot']) != snapshot_root / str(index // 4) / name:
            raise ValueError('snapshot path')
    links = [argv for argv in calls if len(argv) > 1 and argv[1] == '-r']
    if len(links) != 16 or len(calls) != 17 or calls[0][1:] != ['--version']:
        raise ValueError('link count')
    sources = [r['source'].casefold() for r in snapshots]
    for index, (argv, record) in enumerate(zip(links, snapshots)):
        if any(source in str(arg).casefold() for arg in argv for source in sources):
            raise ValueError('source in argv')
        snap = Path(record['snapshot'])
        output = snap.parent / ('test-%d.o' % (index % 4))
        if argv != [calls[0][0], '-r', str(snap), '-o', str(output)]:
            raise ValueError('link argv mismatch')


class Integration(unittest.TestCase):
    def tool_dir(self):
        default = 'C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin'
        tool_dir = Path(os.environ.get('SNAPSHOT_TEST_TOOL_DIR', default))
        if not (tool_dir / ('ld.lld.exe' if os.name == 'nt' else 'ld.lld')).is_file():
            self.skipTest('set SNAPSHOT_TEST_TOOL_DIR to a directory containing ld.lld')
        return tool_dir

    def test_real_main_and_mutations(self):
        tool_dir = self.tool_dir()
        calls = []
        link_hashes = []
        real_run = subprocess.run

        def capture(argv, *args, **kwargs):
            calls.append(list(argv))
            if len(argv) > 1 and argv[1] == '-r':
                path = Path(argv[2])
                before = hashlib.sha256(path.read_bytes()).hexdigest()
                result = real_run(argv, *args, **kwargs)
                after = hashlib.sha256(path.read_bytes()).hexdigest()
                link_hashes.append((before, after))
                return result
            return real_run(argv, *args, **kwargs)

        stdout = io.StringIO()
        with mock.patch.object(sys, 'argv', ['probe.py', '--tool-dir', str(tool_dir)]), \
             mock.patch.object(probe.subprocess, 'run', side_effect=capture), \
             contextlib.redirect_stdout(stdout):
            probe.main()
        records = [json.loads(line) for line in stdout.getvalue().splitlines()]
        check_capture(calls, records)
        snapshots = [r for r in records if 'snapshot' in r]
        self.assertEqual(link_hashes, [(r['sha256'], r['sha256']) for r in snapshots])
        self.assertEqual(len([r for r in records if 'output_sha256' in r]), 16)
        self.assertTrue(all(not Path(r['snapshot']).exists() for r in snapshots))

        mutated = [a.copy() for a in calls]
        mutated[1][2] = snapshots[0]['source']
        with self.assertRaisesRegex(ValueError, '^source in argv$'):
            check_capture(mutated, records)
        mutated = [a.copy() for a in calls]
        mutated[1][2] = snapshots[1]['snapshot']
        with self.assertRaisesRegex(ValueError, '^link argv mismatch$'):
            check_capture(mutated, records)
        with self.assertRaisesRegex(ValueError, '^link count$'):
            check_capture(calls + [calls[1]], records)
        with self.assertRaisesRegex(ValueError, '^link count$'):
            check_capture(calls[:-1], records)
        mutated = [a.copy() for a in calls]
        mutated[2] = mutated[1].copy()
        with self.assertRaisesRegex(ValueError, '^link argv mismatch$'):
            check_capture(mutated, records)
        altered = [dict(r) for r in records]
        first = next(r for r in altered if 'snapshot' in r)
        first['sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, '^snapshot order or pin mapping$'):
            check_capture(calls, altered)

    def test_link_failure_preserves_receipt_and_stops(self):
        tool_dir = self.tool_dir()
        real_run = subprocess.run
        calls = []
        def capture(argv, *args, **kwargs):
            calls.append(list(argv))
            if len(calls) == 3:
                return subprocess.CompletedProcess(argv, 37, 'injected stdout', 'injected stderr')
            return real_run(argv, *args, **kwargs)
        stdout = io.StringIO()
        with mock.patch.object(sys, 'argv', ['probe.py', '--tool-dir', str(tool_dir)]), \
             mock.patch.object(probe.subprocess, 'run', side_effect=capture), \
             contextlib.redirect_stdout(stdout):
            with self.assertRaisesRegex(ValueError, '^tool failed: ') as error:
                probe.main()
        receipt = json.loads(str(error.exception).removeprefix('tool failed: '))
        self.assertEqual(receipt, {'argv': calls[2], 'returncode': 37,
                                   'stdout': 'injected stdout', 'stderr': 'injected stderr'})
        records = [json.loads(line) for line in stdout.getvalue().splitlines()]
        self.assertEqual(records[-1], receipt)
        self.assertEqual(len(calls), 3)
        self.assertEqual(len([r for r in records if 'output_sha256' in r]), 1)

    def test_persistent_link_input_modification_rejected(self):
        tool_dir = self.tool_dir()
        real_run = subprocess.run
        calls = []
        def capture(argv, *args, **kwargs):
            calls.append(list(argv))
            result = real_run(argv, *args, **kwargs)
            if len(calls) == 2 and result.returncode == 0:
                path = Path(argv[2])
                path.write_bytes(path.read_bytes() + b'modified')
            return result
        stdout = io.StringIO()
        with mock.patch.object(sys, 'argv', ['probe.py', '--tool-dir', str(tool_dir)]), \
             mock.patch.object(probe.subprocess, 'run', side_effect=capture), \
             contextlib.redirect_stdout(stdout):
            with self.assertRaisesRegex(ValueError, '^snapshot differs$'):
                probe.main()
        records = [json.loads(line) for line in stdout.getvalue().splitlines()]
        self.assertEqual(len(calls), 2)
        self.assertEqual(records[-1]['returncode'], 0)
        self.assertFalse(any('output_sha256' in r for r in records))

class Guards(unittest.TestCase):
    def test_guards(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            src = root / 'src'; src.mkdir()
            dst = root / 'dst'; dst.mkdir()
            data = b'\x7fELF\x01\x01' + bytes(10) + b'\x01\x00' + b'test'
            (src / 'x.o').write_bytes(data)
            pin = probe.digest(data)
            with self.assertRaisesRegex(ValueError, 'pin mismatch'):
                probe.snapshot(src, [('x.o', '0' * 64)], dst)
            with self.assertRaises(FileNotFoundError):
                probe.snapshot(src, [('missing.o', pin)], dst)
            for name in ('../x.o', 'sub/x.o', 'sub\\x.o', str((root / 'x.o').absolute()), '..'):
                with self.subTest(name=name), self.assertRaisesRegex(ValueError, '^relative escape$'):
                    probe.snapshot(src, [(name, pin)], dst)
            with self.assertRaisesRegex(ValueError, 'duplicate input'):
                probe.snapshot(src, [('x.o', pin), ('x.o', pin)], dst)
            with self.assertRaises(FileExistsError):
                probe.snapshot(src, [('x.o', pin)], dst)
            replacement = root / 'replacement'
            replacement.write_bytes(b'changed')
            os.replace(replacement, dst / 'x.o')
            with self.assertRaisesRegex(ValueError, '^snapshot differs$'):
                probe.verify(dst / 'x.o', data)
            (src / 'x.o').write_bytes(data + b'changed')
            with self.assertRaisesRegex(ValueError, 'pin mismatch'):
                probe.snapshot(src, [('x.o', pin)], dst)
    def test_symlink(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); (root / 'file').write_bytes(b'x')
            try:
                os.symlink(root / 'file', root / 'link')
            except NotImplementedError as e:
                self.skipTest('symlink unavailable: ' + str(e))
            except OSError as e:
                if e.errno not in (errno.EPERM, errno.EACCES, errno.ENOSYS, errno.ENOTSUP) and getattr(e, 'winerror', None) != 1314:
                    raise
                self.skipTest('symlink unavailable: ' + str(e))
            with self.assertRaisesRegex(ValueError, '^symlink/reparse: '):
                probe.checked(root / 'link')
            with self.assertRaisesRegex(ValueError, '^symlink/reparse: '):
                probe.verify(root / 'link', b'x')
            dest = root / 'dest'; dest.mkdir()
            with self.assertRaisesRegex(ValueError, '^symlink/reparse: '):
                probe.snapshot(root, [('link', probe.digest(b'x'))], dest)

if __name__ == '__main__':
    unittest.main()
