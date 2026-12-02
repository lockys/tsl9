#!/usr/bin/env python3
import importlib.util
import json
import os
from pathlib import Path
import unittest

s=importlib.util.spec_from_file_location('prefix',Path(__file__).with_name('tx_prefix_correspondence.py'))
p=importlib.util.module_from_spec(s); s.loader.exec_module(p)

class PrefixTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw=(Path(os.environ['TEMP'])/'tsl9-10408-byte-diff.json').read_bytes()
        data=json.loads(raw.decode('utf-16' if raw.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8'))
        cls.a,cls.b,_=p.m.construct(p.m.BIN.read_bytes(),data)

    def test_original(self):
        self.assertEqual(p.check(self.a,self.b),4)

    def test_candidate_other_instruction_mutation(self):
        b=bytearray(self.b); b[0x8a6a-p.m.START]^=1
        with self.assertRaises(ValueError): p.check(self.a,b)

    def test_shared_predecessor_mutation(self):
        a,b=bytearray(self.a),bytearray(self.b)
        i=0x8a76-p.m.START+1
        a[i]^=0x10; b[i]^=0x10
        with self.assertRaises(ValueError): p.check(a,b)

    def test_shared_sentinel_mutation(self):
        a,b=bytearray(self.a),bytearray(self.b)
        i=0x8a7a-p.m.START
        a[i]^=1; b[i]^=1
        with self.assertRaises(ValueError): p.check(a,b)

if __name__=='__main__': unittest.main()
