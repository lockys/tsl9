#!/usr/bin/env python3
"""Pinned JAL and scan over halfword boundaries, not a full call graph."""
import hashlib
from pathlib import Path
import sys
import unittest
import verify_compiled as candidate

sys.path.insert(0, str(candidate.HERE.parent / 'v4160-ab68-offline'))
import caller_sites

class CallerInstruction(unittest.TestCase):
    def test_pinned_site_and_syntactic_scan(self):
        image = candidate.IMAGE.read_bytes()
        self.assertEqual(hashlib.sha256(image).hexdigest(), candidate.verify.IMAGE_SHA256)
        site = image[0x13af0-0x8000:0x13af4-0x8000]
        self.assertEqual(site, bytes.fromhex('ef702f88'))
        self.assertEqual(caller_sites.decode_jal(0x13af0, site), candidate.PC)
        hits = []
        for offset in range(0, len(image)-3, 2):
            word = int.from_bytes(image[offset:offset+4], 'little')
            if word & 0xfff == 0xef:
                pc = 0x8000 + offset
                if caller_sites.decode_jal(pc, image[offset:offset+4]) == candidate.PC:
                    hits.append(pc)
        self.assertEqual(hits, [0x13af0])

    def test_wrong_link_register_and_opcode_rejected(self):
        code = bytearray.fromhex('ef702f88')
        for offset,mask in ((0,1),(0,0x80)):
            altered=bytearray(code)
            altered[offset] ^= mask
            with self.subTest(offset=offset,mask=mask), self.assertRaises(ValueError):
                caller_sites.decode_jal(0x13af0,altered)

if __name__ == '__main__':
    unittest.main()
