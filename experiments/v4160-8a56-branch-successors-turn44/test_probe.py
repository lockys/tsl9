import json
import subprocess
import sys
import unittest
from unittest.mock import patch

import probe


def independent_fields(raw):
    # String slices follow the printed instruction bit numbering, independently
    # of probe's shifts; also handle signed I and J immediates and destination.
    bits = format(int.from_bytes(raw, 'little'), '032b')
    def field(hi, lo):
        return bits[31-hi:32-lo]
    def signed_bits(s):
        return int(s, 2) - (1 << len(s)) if s[0] == '1' else int(s, 2)
    b = field(31, 31) + field(7, 7) + field(30, 25) + field(11, 8) + '0'
    j = field(31, 31) + field(19, 12) + field(20, 20) + field(30, 21) + '0'
    return {'rd': int(field(11, 7), 2), 'rs1': int(field(19, 15), 2),
            'rs2': int(field(24, 20), 2), 'b': signed_bits(b),
            'i': signed_bits(field(31, 20)), 'j': signed_bits(j)}


class Tests(unittest.TestCase):
    def test_actual(self):
        r = probe.run()
        self.assertTrue(r['static_checks_passed'], r['error'])
        self.assertFalse(r['passed'])
        self.assertEqual(r['evidence']['fallthrough']['fields'], ('c.addi', 2, -32, 2))
        self.assertEqual(r['evidence']['taken']['fields'], ('c.jr', 1, 2))
        for path, digest in probe.PINS.items():
            self.assertEqual(r['sha256'][str(path)], {'pre': digest, 'post': digest})

    def test_all_branch_bits(self):
        data, source = probe.BIN.read_bytes(), probe.SOURCE.read_bytes()
        pc = 0x8a5a
        raw = data[pc-0x8000:pc-0x8000+4]
        self.assertEqual(raw.hex(), '63e9d710')
        # Independent bit-to-semantic delta oracle, not a second copy of the decoder.
        offsets = {7: 2048, 8: -2, 9: 4, 10: 8, 11: -16,
                   25: 32, 26: 64, 27: 128, 28: -256, 29: 512, 30: 1024, 31: -4096}
        for bit in range(32):
            with self.subTest(bit=bit):
                changed = bytearray(data)
                changed[pc-0x8000+bit//8] ^= 1 << (bit % 8)
                word = changed[pc-0x8000:pc-0x8000+4]
                fields = independent_fields(word)
                if bit in offsets:
                    self.assertEqual(fields['b'], 274 + offsets[bit])
                    off = 274 + offsets[bit]
                    self.assertEqual(probe.decode(word, pc), ('bltu', 15, 13, off, pc+off, 4))
                elif 15 <= bit <= 19:
                    self.assertEqual(fields['rs1'], 15 ^ (1 << (bit-15)))
                    self.assertEqual(probe.decode(word, pc), ('bltu', 15 ^ (1 << (bit-15)), 13, 274, 0x8b6c, 4))
                elif 20 <= bit <= 24:
                    self.assertEqual(fields['rs2'], 13 ^ (1 << (bit-20)))
                    self.assertEqual(probe.decode(word, pc), ('bltu', 15, 13 ^ (1 << (bit-20)), 274, 0x8b6c, 4))
                else:
                    with self.assertRaises(ValueError):
                        probe.decode(word, pc)
                with self.assertRaises(ValueError):
                    probe.validate(changed, source)

    def test_independent_signed_and_register_fields(self):
        self.assertEqual(independent_fields(bytes.fromhex('9307f040'))['rd'], 15)
        self.assertEqual(independent_fields(bytes.fromhex('9307f040'))['i'], 1039)
        self.assertEqual(independent_fields(bytes.fromhex('ef40efb1'))['rd'], 1)
        self.assertEqual(independent_fields(bytes.fromhex('ef40efb1'))['j'], -48354)
        self.assertEqual(probe.sign(0x800, 12), -2048)
        self.assertEqual(probe.sign(0x7ff, 12), 2047)
        self.assertEqual(probe.decode(bytes.fromhex('9307f040'), 0), ('addi', 15, 0, 1039, 4))
        self.assertEqual(probe.decode(bytes.fromhex('ef40efb1'), 0x14738), ('jal', 1, -48354, 0x8a56, 4))
        for raw in (b'', b'\x1f\x00', b'\x93\x07', b'\x00\x00', b'\x02\x80'):
            with self.assertRaises(ValueError):
                probe.decode(raw, 0)
        with self.assertRaisesRegex(ValueError, 'source caller marker'):
            probe.validate(probe.BIN.read_bytes(), probe.SOURCE.read_bytes().replace(b'0xb1ef40ef', b'0xb1ef40ee'))

    def test_failure_post_hashes(self):
        with patch.object(probe, 'validate', side_effect=RuntimeError('injected')):
            r = probe.run()
        self.assertIn('injected', r['error'])
        for path, digest in probe.PINS.items():
            self.assertEqual(r['sha256'][str(path)], {'pre': digest, 'post': digest})
        with patch.dict(probe.PINS, {probe.BIN: '0'*64}):
            r = probe.run()
        self.assertIn('pre pin', r['error'])
        self.assertIn('post pin', r['error'])
        self.assertIn('post', r['sha256'][str(probe.SOURCE)])

    def test_cli(self):
        for opt in ([], ['-O']):
            for args in ([], ['--help']):
                p = subprocess.run([sys.executable, '-B'] + opt + [probe.__file__] + args,
                                   capture_output=True, text=True, check=False)
                self.assertEqual(p.returncode, 1)
                r = json.loads(p.stdout)
                self.assertIs(r['passed'], False)
                self.assertEqual(r['static_checks_passed'], not args)
                self.assertEqual(len(r['sha256']), 2)


if __name__ == '__main__':
    unittest.main()
