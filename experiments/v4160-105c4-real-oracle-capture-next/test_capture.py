import base64
import hashlib
import importlib.util
import os
import struct
import subprocess
import tempfile
from types import SimpleNamespace
from pathlib import Path
import unittest
from unittest import mock

path = Path(__file__).with_name('capture.py')
spec = importlib.util.spec_from_file_location('capture', path)
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)


def fixture():
    name = b'\0tsl9_feature_state_records_provider_105c4\0'
    sym = (56 + len(name) + 3) & ~3
    data = bytearray(sym + 32 + 4 * 40)
    data[:52] = struct.pack('<16sHHIIIIIHHHHHH', b'\x7fELF\x01\x01\x01', 1, 243, 1, 0, 0,
                            sym + 32, 0, 52, 0, 0, 40, 4, 0)
    data[56:56 + len(name)] = name
    struct.pack_into('<IIIBBH', data, sym + 16, 1, 0, 4, 0x12, 0, 1)
    table = sym + 32
    struct.pack_into('<10I', data, table + 40, 0, 1, 6, 0, 52, 4, 0, 0, 1, 0)
    struct.pack_into('<10I', data, table + 80, 0, 3, 0, 0, 56, len(name), 0, 0, 1, 0)
    struct.pack_into('<10I', data, table + 120, 0, 2, 0, 0, sym, 32, 2, 0, 4, 16)
    return data, sym, table


class CaptureTests(unittest.TestCase):
    def test_object_failure_isolation(self):
        original, sym, table = fixture()
        self.assertEqual(c.validate_object(original)['symbol_size'], 4)
        cases = [('class', 4, b'\x02'), ('endian', 5, b'\x02'),
                 ('type', 16, b'\x02\0'), ('machine', 18, b'\x03\0'),
                 ('undefined', sym + 30, b'\0\0'),
                 ('local function', sym + 28, b'\x02'),
                 ('weak function', sym + 28, b'\x22'),
                 ('global object', sym + 28, b'\x11'),
                 ('non-progbits', table + 44, struct.pack('<I', 8)),
                 ('not alloc', table + 48, struct.pack('<I', 4)),
                 ('not executable', table + 48, struct.pack('<I', 2)),
                 ('range', sym + 24, struct.pack('<I', 5)),
                 ('section', table + 40 + 16, struct.pack('<I', len(original)))]
        for label, offset, replacement in cases:
            with self.subTest(label=label):
                data = original.copy()
                data[offset:offset + len(replacement)] = replacement
                with self.assertRaises(ValueError):
                    c.validate_object(data)
        data = original.copy()
        data[sym:sym + 16] = data[sym + 16:sym + 32]
        with self.assertRaisesRegex(ValueError, 'one definition'):
            c.validate_object(data)
        with self.assertRaises(ValueError):
            c.validate_object(original[:-1])

    def test_failure_cleanup_and_pin_checks(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            source = root / 'src/native/receive/feature_state_records.c'
            manifest = root / 'src/source-build-manifest.json'
            source.parent.mkdir(parents=True)
            source.write_bytes(b'source')
            manifest.write_text('{"code_profiles":{"queue-consumer-a0-a5":{"c":[]}}}')
            clang, header = root / 'clang', root / 'stdint.h'
            clang.write_bytes(b'compiler')
            header.write_bytes(b'header')
            pins = {p: c.digest(p.read_bytes()) for p in (source, manifest, clang, header)}
            helper = SimpleNamespace(CLANG=clang, HEADER=header, RESOURCE=root, PINS=pins)
            helper.validate = mock.Mock(return_value=[])
            real_temp = tempfile.TemporaryDirectory
            for failure in ('compiler', 'depfile', 'object', 'source pre', 'header pre',
                            'compiler pre', 'source post', 'header post', 'compiler post'):
                with self.subTest(failure=failure):
                    created = []
                    checks = []
                    def temp_dir(*args, **kwargs):
                        directory = real_temp(*args, **kwargs)
                        created.append(Path(directory.name))
                        return directory
                    def check_pins(actual):
                        checks.append(actual)
                        phase = 'pre' if len(checks) == 2 else 'post' if len(checks) == 3 else ''
                        if failure.endswith(phase) and phase:
                            target = {'source': source, 'header': header, 'compiler': clang}[failure.split()[0]]
                            self.assertIn(target, actual)
                            target.write_bytes(b'mutated')
                        for target, expected in actual.items():
                            if c.digest(target.read_bytes()) != expected:
                                raise ValueError('pin mismatch: ' + str(target))
                    def run(argv, **kwargs):
                        cwd = Path(kwargs['cwd'])
                        (cwd / 'owner.d').write_bytes(b'depfile')
                        (cwd / 'owner.o').write_bytes(fixture()[0])
                        return subprocess.CompletedProcess(argv, int(failure == 'compiler'), b'', b'failed')
                    helper.check_pins = check_pins
                    helper.validate.reset_mock()
                    helper.validate.side_effect = ValueError('depfile') if failure == 'depfile' else None
                    fake_os = SimpleNamespace(name='nt', environ=os.environ)
                    with mock.patch.object(c, 'ROOT', root), mock.patch.object(c, 'os', fake_os), \
                         mock.patch.object(c, 'load_helper', return_value=helper), \
                         mock.patch.object(c.tempfile, 'TemporaryDirectory', side_effect=temp_dir), \
                         mock.patch.object(c.subprocess, 'run', side_effect=run), \
                         mock.patch.object(c, 'validate_object', side_effect=ValueError('object') if failure == 'object' else c.validate_object):
                        with self.assertRaises(ValueError):
                            c.capture()
                    for target, contents in ((source, b'source'), (header, b'header'), (clang, b'compiler')):
                        target.write_bytes(contents)
                    self.assertEqual(len(created), 1)
                    self.assertFalse(created[0].exists())
                    self.assertEqual(len(checks), 3 if failure.endswith('post') else 2)

    @unittest.skipUnless(os.name == 'nt', 'pinned Windows compiler required')
    def test_compiler_failure_is_not_capture(self):
        failed = subprocess.CompletedProcess([], 1, b'', b'intentional')
        with mock.patch.object(c.subprocess, 'run', return_value=failed):
            with self.assertRaisesRegex(ValueError, 'compiler failed'):
                c.capture()

    @unittest.skipUnless(os.name == 'nt', 'pinned Windows compiler required')
    def test_depfile_failure_is_not_capture(self):
        h = c.load_helper()
        with mock.patch.object(c, 'load_helper', return_value=h), mock.patch.object(h, 'validate', side_effect=ValueError('bad depfile')):
            with self.assertRaisesRegex(ValueError, 'bad depfile'):
                c.capture()

    def test_helper_pin_rejects_mutation(self):
        with mock.patch.object(c, 'HELPER_SHA256', '0' * 64):
            with self.assertRaisesRegex(ValueError, 'helper pin'):
                c.load_helper()

    def test_need_is_not_an_assert(self):
        with self.assertRaises(ValueError):
            c.need(False, 'rejected')

    @unittest.skipUnless(os.name == 'nt', 'pinned Windows compiler required')
    def test_config_flag_supported(self):
        h = c.load_helper()
        h.check_pins({h.CLANG: h.PINS[h.CLANG]})
        result = subprocess.run([str(h.CLANG), '--help'], capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0)
        self.assertIn(b'--no-default-config', result.stdout)

    @unittest.skipUnless(os.name == 'nt', 'pinned Windows compiler required')
    def test_object_check_failure_is_not_capture(self):
        with mock.patch.object(c, 'validate_object', side_effect=ValueError('bad object')):
            with self.assertRaisesRegex(ValueError, 'bad object'):
                c.capture()

    @unittest.skipUnless(os.name == 'nt', 'pinned Windows compiler required')
    def test_real_capture(self):
        result = c.capture()
        obj = base64.b64decode(result['object_base64'], validate=True)
        self.assertEqual(hashlib.sha256(obj).hexdigest(), result['object_sha256'])
        self.assertEqual(obj[:4], b'\x7fELF')
        self.assertEqual(result['status'], 'CAPTURED_COMPARISON_UNFINISHED')
        self.assertEqual(result['argv'][1:1 + len(result['formal_c_profile'])], result['formal_c_profile'])
        self.assertIn('-nostdinc', result['diagnostic_flags'])
        self.assertIn('--no-default-config', result['diagnostic_flags'])
        self.assertEqual(len(result['pins']), 4)
        self.assertGreater(result['object_check']['symbol_size'], 0)
        self.assertEqual(len(result['dependencies']), 2)
        self.assertFalse(Path(result['cwd']).exists())


if __name__ == '__main__':
    unittest.main()
