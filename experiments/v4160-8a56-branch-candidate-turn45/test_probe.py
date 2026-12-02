import json
import subprocess
import sys
import unittest
from unittest import mock
import probe


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = (probe.ROOT / probe.BIN).read_bytes()
        cls.source = (probe.ROOT / probe.SRC).read_bytes()
        cls.candidate = probe.CANDIDATE.read_bytes()

    def test_real(self):
        r = probe.run()
        self.assertTrue(r['static_checks_passed'], r['errors'])
        self.assertFalse(r['passed'])
        self.assertEqual(r['pre'], r['post'])
        e = probe.validate(self.data, self.source, self.candidate)
        self.assertEqual(e['instructions'][0]['fields'], ('addi', 15, 0, 1039))
        self.assertEqual(e['instructions'][1]['fields'], ('bltu', 15, 13, 274, 0x8b6c))

    def test_all_actual_window_bits(self):
        for bit in range(64):
            with self.subTest(bit=bit):
                data = bytearray(self.data)
                data[0x8a56 - 0x8000 + bit // 8] ^= 1 << (bit % 8)
                with self.assertRaises(ValueError):
                    probe.validate(data, self.source, self.candidate)

    def test_direct_source_and_candidate_guards(self):
        for original, changes, which in (
            (self.source, [(b'bltu a5, a3', b'bgeu a5, a3'),
                           (b'__asm__("a5") = 1039', b'__asm__("a5") = 1038'),
                           (probe.NODE, probe.NODE + b'\n' + probe.NODE)], 'source'),
            (self.candidate, [(b'(uintmax_t)a3', b'(int32_t)a3'),
                              (b' < ', b' <= '), (b'? TAKEN : FALLTHROUGH', b'? FALLTHROUGH : TAKEN'),
                              (b'CHAR_BIT != 8', b'CHAR_BIT != 16'),
                              (b'UINT32_C(1039)', b'UINT32_C(1038)'),
                              (b'return result;', b'return result; /* changed */')], 'candidate')):
            for old, new in changes:
                with self.subTest(which=which, old=old):
                    self.assertIn(old, original)
                    changed = original.replace(old, new, 1)
                    with self.assertRaises(ValueError):
                        probe.validate(self.data, changed if which == 'source' else self.source,
                                       changed if which == 'candidate' else self.candidate)

    def test_post_on_error_and_cli(self):
        with mock.patch.object(probe, 'validate', side_effect=ValueError('injected')):
            r = probe.run()
        self.assertEqual(r['pre'], r['post'])
        self.assertFalse(r['static_checks_passed'])
        self.assertIn('injected', r['errors'])
        for args in ([], ['--unknown'], ['anything', 'else']):
            p = subprocess.run([sys.executable, '-B', str(probe.Path(probe.__file__)), *args], capture_output=True, text=True)
            self.assertEqual(p.returncode, 1)
            r = json.loads(p.stdout)
            self.assertFalse(r['passed'])
            self.assertEqual(r['static_checks_passed'], not args)
            self.assertEqual(r['pre'], r['post'])

if __name__ == '__main__':
    unittest.main()
