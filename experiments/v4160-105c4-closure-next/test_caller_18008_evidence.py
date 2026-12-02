#!/usr/bin/env python3
import hashlib
import unittest
import caller_18008_evidence as e


class EvidenceTest(unittest.TestCase):
    def test_reference_and_flow(self):
        e.validate(e.BIN.read_bytes(), e.SOURCE.read_bytes())
        for word in (0, 1, 0xffffffff):
            for a in range(256):
                for b in range(256):
                    path, delay, arg = e.local_flow(word, a, b)
                    if a < b:
                        self.assertEqual((path, delay, arg),
                            ('17fd8', 20, 0) if word == 0 else ('17ff8', 100, 0))
                    else:
                        self.assertEqual(path, '17fde' if word == 0 else '1800e')

    def test_rehashed_binary_mutants(self):
        original = e.BIN.read_bytes()
        for address in (0x17fc0, 0x17fc4, 0x17fd6, 0x17fd8, 0x17fda,
                        0x17ff4, 0x17ff8, 0x17ffe, 0x18008, 0x1802a):
            mutant = bytearray(original)
            mutant[address - 0x8000] ^= 1
            with self.subTest(address=address), self.assertRaises(ValueError):
                e.validate(bytes(mutant), e.SOURCE.read_bytes(), hashlib.sha256(mutant).hexdigest())

    def test_rehashed_source_mutant(self):
        source = e.SOURCE.read_bytes().replace(b'0x00000014', b'0x00000015', 1)
        self.assertNotEqual(source, e.SOURCE.read_bytes())
        with self.assertRaises(ValueError):
            e.validate(e.BIN.read_bytes(), source, source_sha=hashlib.sha256(source).hexdigest())


if __name__ == '__main__':
    unittest.main()
