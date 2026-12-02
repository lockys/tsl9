import json
import subprocess
import sys
import unittest
from unittest.mock import patch

import probe


class TestProbe(unittest.TestCase):
    def test_actual(self):
        result = probe.run()
        self.assertTrue(result['static_checks_passed'], result['error'])
        self.assertFalse(result['passed'])
        self.assertEqual(result['evidence']['entry'][1]['fields'], ('bltu', 15, 13, 274, 0x8b6c, 4))
        self.assertEqual(result['sha256'][str(probe.BIN)]['pre'], result['sha256'][str(probe.BIN)]['post'])

    def test_mutations(self):
        cases = [(0x14738, 7, ('jal', 0, -48354, 0x8a56, 4)),
                 (0x8a56, 7, ('addi', 14, 0, 1039, 4)),
                 (0x8a56, 20, ('addi', 15, 0, 1038, 4)),
                 (0x8a5a, 15, ('bltu', 14, 13, 274, 0x8b6c, 4)),
                 (0x8a5a, 20, ('bltu', 15, 12, 274, 0x8b6c, 4)),
                 (0x8a5a, 8, ('bltu', 15, 13, 272, 0x8b6a, 4)),
                 (0x8a5a, 12, ('bgeu', 15, 13, 274, 0x8b6c, 4))]
        original = probe.BIN.read_bytes()
        source = probe.SOURCE.read_bytes()
        for pc, bit, expected in cases:
            with self.subTest(pc=pc, bit=bit):
                data = bytearray(original)
                data[pc - 0x8000 + bit // 8] ^= 1 << (bit % 8)
                self.assertEqual(probe.decode(data[pc - 0x8000:][:4], pc), expected)
                with self.assertRaisesRegex(ValueError, 'caller fields|callee fields'):
                    probe.validate(data, source)
        for raw, message in [(b'', 'truncated'), (b'\x00\x00', 'unsupported compressed'),
                             (bytes.fromhex('1f00'), 'unsupported instruction length'),
                             (bytes.fromhex('9307'), 'truncated 32-bit'),
                             (bytes.fromhex('6329d710'), 'unsupported 32-bit')]:
            with self.assertRaisesRegex(ValueError, message):
                probe.decode(raw, 0x8a56)
        with self.assertRaisesRegex(ValueError, 'source caller marker'):
            probe.validate(original, source.replace(b'0xb1ef40ef', b'0xb1ef40ee'))

    def test_post_hash_on_failure(self):
        with patch.object(probe, 'validate', side_effect=ValueError('injected')):
            result = probe.run()
        self.assertIn('injected', result['error'])
        for path, digest in probe.PINS.items():
            self.assertEqual(result['sha256'][str(path)], {'pre': digest, 'post': digest})
        with patch.dict(probe.PINS, {probe.BIN: '0' * 64}, clear=False):
            result = probe.run()
        self.assertIn('pre pin', result['error'])
        self.assertIn('post pin', result['error'])
        self.assertIn('post', result['sha256'][str(probe.SOURCE)])

    def test_cli(self):
        for args in ([], ['--help'], ['anything', '--bad']):
            proc = subprocess.run([sys.executable, '-B', str(probe.Path(probe.__file__))] + args,
                                  capture_output=True, text=True, check=False)
            self.assertEqual(proc.returncode, 1)
            result = json.loads(proc.stdout)
            self.assertIs(result['passed'], False)
            self.assertEqual(result['static_checks_passed'], not args)
            self.assertEqual(len(result['sha256']), 2)


if __name__ == '__main__':
    unittest.main()
