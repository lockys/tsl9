"""Bounded guard tests; these do not establish firmware equivalence."""
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import types
import unittest
from unittest import mock

PATH = Path(__file__).with_name('probe.py')
probe = types.ModuleType('cf96_codegen_probe')
probe.__file__ = str(PATH)
exec(compile(PATH.read_bytes(), str(PATH), 'exec'), probe.__dict__)


class ProbeGuardTests(unittest.TestCase):
    def test_checked_bytes_and_streamed_hash(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'input'
            data = bytes(range(256)) * 5000  # crosses the one-MiB hash chunk boundary
            path.write_bytes(data)
            digest = hashlib.sha256(data).hexdigest()
            self.assertEqual(probe.checked(path, digest), data)
            self.assertIsNone(probe.checked_file_hash(path, digest))
            for function in (probe.checked, probe.checked_file_hash):
                with self.subTest(function=function.__name__):
                    with self.assertRaisesRegex(ValueError, 'SHA-256 mismatch'):
                        function(path, '0' * 64)
                    with self.assertRaises(FileNotFoundError):
                        function(path.with_name('missing'), digest)

    def test_bounded_read_exact_limit_and_overflow(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'data'
            for size in (0, 9, 10):
                path.write_bytes(b'x' * size)
                self.assertEqual(probe.bounded_read(path, 10), b'x' * size)
            path.write_bytes(b'x' * 11)
            with self.assertRaisesRegex(ValueError, 'file exceeds byte limit'):
                probe.bounded_read(path, 10)
            with mock.patch.object(Path, 'open', wraps=None) as opened:
                stream = opened.return_value.__enter__.return_value
                stream.read.return_value = b'x' * 11
                with self.assertRaisesRegex(ValueError, 'file exceeds byte limit'):
                    probe.bounded_read(path, 10)
                stream.read.assert_called_once_with(11)

    def test_checked_configured_input_boundary(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'input'
            data = b'x' * probe.INPUT_LIMIT
            path.write_bytes(data)
            self.assertEqual(probe.checked(path, hashlib.sha256(data).hexdigest()), data)
            path.write_bytes(data + b'x')
            with self.assertRaisesRegex(ValueError, 'file exceeds byte limit'):
                probe.checked(path, hashlib.sha256(data + b'x').hexdigest())

    def test_function_metadata_requires_allocated_executable_progbits(self):
        sym = {'section': 3, 'info': 0x12}
        sec = {'index': 3, 'type': 1, 'flags': 6}
        self.assertIsNone(probe.validate_function_metadata(sym, sec))
        for field, value in (('flags', 0), ('flags', 2), ('flags', 4), ('flags', 0x806),
                             ('type', 8), ('index', 4)):
            with self.subTest(field=field, value=value):
                with self.assertRaisesRegex(ValueError, 'unexpected function metadata'):
                    probe.validate_function_metadata(sym, {**sec, field: value})
        for field, value in (('section', 4), ('info', 0x11)):
            with self.subTest(field=field, value=value):
                with self.assertRaisesRegex(ValueError, 'unexpected function metadata'):
                    probe.validate_function_metadata({**sym, field: value}, sec)
        self.assertIsNone(probe.validate_function_metadata(sym, {**sec, 'flags': 7}))

    def test_main_enforces_section_flags(self):
        elf_source = b'''\nclass ELF:\n    def __init__(self, data):\n        self.header = [1]\n        self.symbols = [{'name': 'cf96_prefix', 'section': 3, 'info': 0x12, 'value': 0, 'size': 1}]\n        self.relocations = []\n    def section(self, name):\n        return {'index': 3, 'type': 1, 'flags': FLAGS}\n    def data(self, sec):\n        return b'X'\n'''
        for flags, object_size in ((4, 11), (6, 11), (0x806, 11),
                                   (6, probe.OBJECT_LIMIT), (6, probe.OBJECT_LIMIT + 1)):
            oversized = object_size > probe.OBJECT_LIMIT
            inputs = {
                'fixture.bin': bytes(76800),
                'src/source-build-manifest.json': b'{"code_profiles":{"queue-consumer-a0-a5":{"c":[]}}}',
                'experiments/v4160-bf13-backed-release/elf.py': b'FLAGS = ' + str(flags).encode() + elf_source,
                'experiments/v4160-cf96-prefix-host/model.c': b'',
                'experiments/v4160-cf96-prefix-host/model.h': b'',
            }
            def fake_run(cmd, **kwargs):
                Path(cmd[-1]).write_bytes(b'x' * object_size)
                return types.SimpleNamespace(returncode=0, stdout='', stderr='')
            with self.subTest(flags=flags, object_size=object_size), \
                 mock.patch.object(probe, 'INPUTS', dict.fromkeys(inputs, 'unused')), \
                 mock.patch.object(probe, 'checked', side_effect=lambda path, digest: inputs[path.relative_to(probe.ROOT).as_posix()]), \
                 mock.patch.object(probe, 'checked_file_hash'), \
                 mock.patch.object(probe.subprocess, 'run', side_effect=fake_run):
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    code = probe.main()
                report = json.loads(output.getvalue())
                self.assertEqual(code, 2)
                self.assertIs(report['passed'], False)
                self.assertIs(report['checks_completed'], flags == 6 and not oversized)
                if oversized:
                    self.assertIn('file exceeds byte limit', report['error'])
                elif flags != 6:
                    self.assertEqual(report['error'], 'unexpected function metadata')

    def test_missing_compiler_is_incomplete(self):
        with tempfile.TemporaryDirectory() as temp:
            with mock.patch.dict(os.environ, {'TSL9_NDK_BIN': temp}), \
                 mock.patch.object(probe, 'INPUTS', {'fixture.bin': 'unused'}), \
                 mock.patch.object(probe, 'checked', return_value=bytes(76800)), \
                 mock.patch.object(probe.subprocess, 'run') as run:
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    code = probe.main()
                run.assert_not_called()
        report = json.loads(output.getvalue())
        self.assertEqual(code, 2)
        self.assertEqual(report['status'], 'INCOMPLETE_FAIL_CLOSED')
        self.assertIs(report['passed'], False)
        self.assertIs(report['checks_completed'], False)
        self.assertIn('clang.exe', report['error'])
        self.assertEqual(report['commands'], [])

    def test_oversized_input_stops_before_compiler(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'large').write_bytes(b'x' * (probe.INPUT_LIMIT + 1))
            with mock.patch.object(probe, 'INPUTS', {'large': '0' * 64}), \
                 mock.patch.object(probe, 'ROOT', root), \
                 mock.patch.object(probe.subprocess, 'run') as run:
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    code = probe.main()
                run.assert_not_called()
        report = json.loads(output.getvalue())
        self.assertEqual(code, 2)
        self.assertFalse(report['checks_completed'])
        self.assertIn('file exceeds byte limit', report['error'])

    def test_bad_input_fails_before_compiler(self):
        with mock.patch.object(probe, 'INPUTS', {'absent': '0' * 64}):
            with tempfile.TemporaryDirectory() as temp:
                with mock.patch.object(probe, 'ROOT', Path(temp)), \
                     mock.patch.object(probe.subprocess, 'run') as run:
                    output = io.StringIO()
                    with contextlib.redirect_stdout(output):
                        code = probe.main()
                    run.assert_not_called()
        report = json.loads(output.getvalue())
        self.assertEqual(code, 2)
        self.assertIs(report['checks_completed'], False)
        self.assertIs(report['passed'], False)
        self.assertIn('absent', report['error'])
        self.assertEqual(report['commands'], [])


if __name__ == '__main__':
    unittest.main()
