#!/usr/bin/env python3
import importlib.util
import ast
import hashlib
import errno
import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from unittest.mock import patch, mock_open
from pathlib import Path

FILE = Path(__file__).with_name('verify.py')
spec = importlib.util.spec_from_file_location('inventory', FILE)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class MissingImageTests(unittest.TestCase):
    def test_missing_image_without_reference_fixture(self):
        flags = ['-O'] if sys.flags.optimize else []
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = root / 'experiments' / 'inventory' / 'verify.py'
            script.parent.mkdir(parents=True)
            script.write_bytes(FILE.read_bytes())
            image = root / m.IMAGE.relative_to(m.ROOT)
            self.assertFalse(image.exists())
            p = subprocess.run([sys.executable, *flags, str(script)],
                               capture_output=True, text=True, check=False)
            self.assertEqual(p.returncode, 1)
            self.assertEqual(p.stderr, '')
            result = json.loads(p.stdout)
            self.assertEqual(result['status'], 'INCOMPLETE_FAIL_CLOSED')
            self.assertIs(result['passed'], False)
            self.assertEqual(result['error_type'], 'FileNotFoundError')
            self.assertEqual(result['errno'], errno.ENOENT)
            self.assertEqual(Path(result['filename']), image.relative_to(root))
            self.assertNotIn(str(root), p.stdout)
            self.assertNotIn('reference_window_inventory', result)

    def test_other_io_errors_are_fail_closed_and_redacted(self):
        cases = [
            ('open', PermissionError(errno.EACCES, 'private detail', str(m.IMAGE)), errno.EACCES),
            ('read', OSError(errno.EIO, 'private detail'), errno.EIO),
        ]
        for stage, error, number in cases:
            with self.subTest(stage=stage):
                out, err = io.StringIO(), io.StringIO()
                opener = mock_open()
                if stage == 'open':
                    opener.side_effect = error
                else:
                    opener.return_value.__enter__.return_value.read.side_effect = [b'partial', error]
                with patch.object(Path, 'open', opener), patch.object(sys, 'argv', ['verify.py']), \
                     redirect_stdout(out), redirect_stderr(err):
                    code = m.main()
                opener.assert_called_once_with('rb')
                if stage == 'read':
                    self.assertEqual(opener.return_value.__enter__.return_value.read.call_count, 2)
                result = json.loads(out.getvalue())
                self.assertEqual(code, 1)
                self.assertEqual(err.getvalue(), '')
                self.assertEqual(result['status'], 'INCOMPLETE_FAIL_CLOSED')
                self.assertIs(result['passed'], False)
                self.assertEqual(result['error_type'], type(error).__name__)
                self.assertEqual(result['errno'], number)
                self.assertEqual(result['filename'], str(m.IMAGE.relative_to(m.ROOT)) if stage == 'open' else None)
                self.assertNotIn('reference_window_inventory', result)
                self.assertNotIn('private detail', out.getvalue())
                self.assertNotIn(str(m.ROOT), out.getvalue())

    def test_broken_stdout_is_not_reported_as_image_error(self):
        class BrokenOutput:
            def write(self, text):
                raise OSError(errno.EPIPE, 'private output error')

        stderr = io.StringIO()
        with patch.object(sys, 'argv', ['verify.py', 'unexpected']), \
             patch.object(sys, 'stdout', BrokenOutput()), redirect_stderr(stderr):
            self.assertEqual(m.main(), 1)
        self.assertEqual(stderr.getvalue(), '')

    def test_read_value_error_is_redacted(self):
        for message in ('private detail: C:\\secret', 'reference image identity mismatch'):
            with self.subTest(message=message):
                opener = mock_open()
                opener.return_value.__enter__.return_value.read.side_effect = ValueError(message)
                out = io.StringIO()
                with patch.object(Path, 'open', opener), patch.object(sys, 'argv', ['verify.py']), redirect_stdout(out):
                    self.assertEqual(m.main(), 1)
                self.assertEqual(json.loads(out.getvalue())['error'], 'input error')
                self.assertNotIn('private detail', out.getvalue())

    def test_closed_stdout(self):
        out = io.StringIO()
        out.close()
        with patch.object(sys, 'argv', ['verify.py', 'unexpected']), redirect_stdout(out):
            self.assertEqual(m.main(), 1)


class InventoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with m.IMAGE.open('rb') as stream:
            cls.image = m.read_reference(stream)
        if len(cls.image) != m.SIZE:
            raise ValueError('unexpected fixture size')

    def test_reference(self):
        result = m.inspect(self.image)
        expected = ((0x81aa, 6), (0x820c, 18), (0x9124, 22), (0xd272, 22),
                    (0x105c4, 12), (0x1074c, 12), (0x107c0, 6), (0x107c6, 18),
                    (0x107d8, 2), (0x107da, 16), (0x107ea, 4), (0x107ee, 10),
                    (0x107f8, 10), (0x10802, 14), (0x10810, 6), (0x1083c, 12),
                    (0x10848, 4), (0x1084c, 6), (0x10852, 20), (0x10866, 10),
                    (0x10944, 22), (0x1095a, 2), (0x1095c, 10), (0x10966, 86),
                    (0x109bc, 8), (0x10bbe, 4), (0x10bde, 26), (0x12a08, 12))
        self.assertEqual(sorted((int(row['address'], 16), row['size']) for row in result), list(expected))
        self.assertEqual(sum(row['size'] for row in result), 400)
        self.assertEqual(next(row['bytes'] for row in result if row['address'] == '0x105c4'),
                         '034535007115133515008280')
        # Independently transcribed linked bytes from the documented local study;
        # this checks the historical record against the reference, not a new link.
        support = {
            '0x81aa': '03c5710a8280',
            '0x820c': '894763e7a7009387010caa97a38007008280',
            '0x9124': '01114ac806ce22cc26ca4ec652c417390020130969cd',
            '0xd272': 'b707040003a387044d46814517f5ff1f1305a5cc0283',
            '0x1074c': '411106c622c42a84efc0ffb1',
            '0x107c0': '01456ff0bff8',
            '0x12a08': '797122d406d62a84ef50aff9',
        }
        by_address = {row['address']: row['bytes'] for row in result}
        self.assertEqual({address: by_address[address] for address in support}, support)
        for row in result:
            address = int(row['address'], 16)
            self.assertEqual(bytes.fromhex(row['bytes']), self.image[address - 0x8000:address - 0x8000 + row['size']])

    def test_bounded_short_reads(self):
        class ShortReader(io.BytesIO):
            def read(self, count=-1):
                return super().read(min(count, 17))

        for data in (self.image, self.image[:-1], self.image + b'X' * 100):
            with self.subTest(length=len(data)):
                reader = ShortReader(data)
                self.assertEqual(m.read_reference(reader), data[:m.SIZE + 1])
                self.assertLessEqual(reader.tell(), m.SIZE + 1)
        class BrokenReader:
            def read(self, count):
                return b'X' * (count + 1)
        with self.assertRaisesRegex(ValueError, 'stream exceeded bounded read'):
            m.read_reference(BrokenReader())

    def test_wrong_image(self):
        for data in (self.image[:-1], self.image + b'\0', bytes([self.image[0] ^ 1]) + self.image[1:]):
            with self.subTest(length=len(data)), self.assertRaisesRegex(ValueError, 'identity'):
                m.inspect(data)

    def test_published_return_windows_match(self):
        prior = m.ROOT / 'experiments/v4160-105c4-return-window-replay/verify.py'
        source = prior.read_bytes()
        self.assertEqual(hashlib.sha256(source).hexdigest(),
                         '87bc9053b7035985839b713100d7f7841dded80d684d1cb82863a0894f81b549')
        tree = ast.parse(source)
        definitions = [node.value for node in tree.body if isinstance(node, ast.Assign)
                       and any(isinstance(target, ast.Name) and target.id == 'WINDOWS'
                               for target in node.targets)]
        self.assertEqual(len(definitions), 1)
        prior_windows = ast.literal_eval(definitions[0])
        self.assertEqual(len(prior_windows), 15)
        self.assertEqual(sum(len(bytes.fromhex(row[2])) for row in prior_windows), 208)
        rows = {int(row['address'], 16): row for row in m.inspect(self.image)}
        for name, address, expected_hex in prior_windows:
            with self.subTest(name=name):
                self.assertIn(address, rows)
                self.assertEqual(rows[address]['size'], len(bytes.fromhex(expected_hex)))
                self.assertEqual(rows[address]['bytes'], expected_hex)

    def test_bad_inventory(self):
        windows = list(m.WINDOWS)
        variants = [windows[:-1], windows + [windows[0]],
                    [(m.BASE - 1, windows[0][1]), *windows[1:]],
                    [(m.BASE + m.SIZE, windows[0][1]), *windows[1:]]]
        for variant in variants:
            with self.subTest(variant=variant), self.assertRaises(ValueError):
                m.inspect(self.image, variant)
        overlapping = windows.copy()
        overlapping[0] = (windows[1][0], windows[0][1])
        with self.assertRaisesRegex(ValueError, 'overlapping windows'):
            m.inspect(self.image, overlapping)
        for length in (0, -1):
            bad = windows.copy()
            bad[0] = (windows[0][0], length)
            bad[1] = (windows[1][0], windows[1][1] + windows[0][1] - length)
            with self.subTest(length=length), self.assertRaisesRegex(ValueError, 'out of bounds'):
                m.inspect(self.image, bad)
        boundary = windows.copy()
        boundary[0] = (m.BASE, windows[0][1])
        boundary[-1] = (m.BASE + m.SIZE - windows[-1][1], windows[-1][1])
        self.assertEqual(len(m.inspect(self.image, boundary)), 28)

    def test_cli_missing_and_changed_image(self):
        flags = ['-O'] if sys.flags.optimize else []
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = root / 'experiments' / 'inventory' / 'verify.py'
            script.parent.mkdir(parents=True)
            script.write_bytes(FILE.read_bytes())
            image = root / m.IMAGE.relative_to(m.ROOT)
            image.parent.mkdir(parents=True)
            for data in (None, self.image[:-1], self.image + b'X',
                         bytes([self.image[0] ^ 1]) + self.image[1:]):
                with self.subTest(length=None if data is None else len(data)):
                    if data is None:
                        image.unlink(missing_ok=True)
                    else:
                        image.write_bytes(data)
                    p = subprocess.run([sys.executable, *flags, str(script)],
                                       capture_output=True, text=True, check=False)
                    self.assertEqual(p.returncode, 1)
                    self.assertEqual(p.stderr, '')
                    result = json.loads(p.stdout)
                    self.assertEqual(result['status'], 'INCOMPLETE_FAIL_CLOSED')
                    self.assertIs(result['passed'], False)
                    self.assertIn('error', result)
                    self.assertNotIn('reference_window_inventory', result)
                    if data is None:
                        self.assertEqual(result['error_type'], 'FileNotFoundError')
                        self.assertEqual(result['errno'], errno.ENOENT)
                        self.assertEqual(Path(result['filename']), image.relative_to(root))
                        self.assertNotIn(str(root), p.stdout)
                    else:
                        self.assertEqual(result['error'], 'reference image identity mismatch')

    def test_cli_fails_closed(self):
        flags = ['-O'] if sys.flags.optimize else []
        for args in ([], ['--formal']):
            p = subprocess.run([sys.executable, *flags, str(FILE), *args], capture_output=True, text=True, check=False)
            self.assertEqual(p.returncode, 1)
            self.assertEqual(p.stderr, '')
            result = json.loads(p.stdout)
            self.assertEqual(result['status'], 'INCOMPLETE_FAIL_CLOSED')
            self.assertIs(result['passed'], False)
            if args:
                self.assertEqual(result['error'], 'no arguments supported')
            else:
                self.assertEqual(len(result['reference_window_inventory']), 28)


if __name__ == '__main__':
    unittest.main(verbosity=2)
