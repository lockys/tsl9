import unittest
import scan


class ScanTests(unittest.TestCase):
    def test_pinned_surveys(self):
        expected = {'BOOT': (4, '0x1c52'), 'APP': (49, '0x14342')}
        for name, (file, base, digest) in scan.IMAGES.items():
            data = (scan.DIR / file).read_bytes()
            scan.pinned(data, digest)
            found = scan.scan(data, base)
            self.assertEqual(len(found), expected[name][0])
            self.assertIn(expected[name][1], [row['load'] for row in found])
            for bad in (data[:-1], bytes([data[0] ^ 1]) + data[1:]):
                with self.assertRaisesRegex(ValueError, 'digest mismatch'):
                    scan.pinned(bad, digest)

    def test_compressed_and_standard_and_mutants(self):
        compressed = bytes.fromhex('b7070400fc47')
        standard = bytes.fromhex('b707040003a3c704')
        self.assertEqual(len(scan.scan(compressed, 0)), 1)
        self.assertEqual(scan.scan(standard, 0)[0]['loaded_register'], 6)
        # Alter LUI base register, load offset, opcode, or truncate either instruction.
        for raw in ('37070400fc47', 'b7070400bc47', 'b707040003b3c704',
                    'b7070400fc', 'b70704'):
            self.assertEqual(scan.scan(bytes.fromhex(raw), 0), [])

    def test_gap_and_nonflow_limit(self):
        # A register-clobbering instruction is deliberately not analysed.
        raw = bytes.fromhex('b707040093070000fc47')
        self.assertEqual(scan.scan(raw, 0)[0]['gap_bytes'], 4)
        self.assertEqual(scan.scan(raw[:4] + b'\x01\x00' * 9 + raw[-2:], 0), [])

    def test_signed_and_compressed_decoding(self):
        self.assertEqual(scan.loads(bytes.fromhex('fc47'), 0), (15, 15, 76, 2))
        self.assertEqual(scan.loads(bytes.fromhex('03a3c704'), 0), (15, 6, 76, 4))
        self.assertEqual(scan.loads(bytes.fromhex('03a3c7ffc0'), 0), (15, 6, -4, 4))
        self.assertIsNone(scan.loads(b'\x03\xa3', 0))


if __name__ == '__main__':
    unittest.main()
