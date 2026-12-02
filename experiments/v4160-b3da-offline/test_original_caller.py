"""Syntactic direct-JAL inventory, not an exhaustive call graph."""
import hashlib
import sys
import unittest
from pathlib import Path
import verify_compiled as leaf
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'v4160-ab68-offline'))
import caller_sites

class Caller(unittest.TestCase):
    def test_pinned_site_and_halfword_scan(self):
        image=leaf.IMAGE.read_bytes()
        self.assertEqual(hashlib.sha256(image).hexdigest(),leaf.verify.IMAGE_SHA256)
        pc=0x13a2e
        raw=image[pc-leaf.verify.IMAGE_BASE:pc-leaf.verify.IMAGE_BASE+4]
        self.assertEqual(raw,bytes.fromhex('ef70df9a'))
        self.assertEqual(caller_sites.decode_jal(pc,raw),leaf.PC)
        hits=[]
        for offset in range(0,len(image)-3,2):
            address=leaf.verify.IMAGE_BASE+offset
            try: target=caller_sites.decode_jal(address,image[offset:offset+4])
            except ValueError: continue
            if target==leaf.PC: hits.append(address)
        self.assertIn(pc,hits)
        print('syntactic JAL hits:',[hex(x) for x in hits])

    def test_altered_opcode_is_rejected(self):
        data=bytearray.fromhex('ef70df9a'); data[0]^=1
        with self.assertRaises(ValueError): caller_sites.decode_jal(0x13a2e,data)

if __name__=='__main__': unittest.main()
