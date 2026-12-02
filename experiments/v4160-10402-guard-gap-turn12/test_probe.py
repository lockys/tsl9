import json
import subprocess
import sys
import unittest
import probe

class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=probe.snapshot()
        probe.pins(cls.data)

    def test_positive(self):
        e=probe.analyze(self.data)
        self.assertEqual(e['caller']['target'],'0x10402')
        self.assertEqual(e['caller']['signed_immediate'],-110)
        self.assertEqual(e['caller']['file_offset'],'0x8470')

    def test_real_bin_byte_mutation(self):
        b=bytearray(self.data[probe.BIN]); b[0x8470] ^= 1
        with self.assertRaisesRegex(ValueError, '^caller JAL mismatch$'):
            probe.caller_window(bytes(b),self.data[probe.CALLER])

    def test_boundary_mutation(self):
        b=bytearray(self.data[probe.BIN])
        # Reclassify 0x1046c as 16-bit; 0x1046e then starts a 32-bit
        # instruction whose second half contains the unchanged JAL bytes.
        b[0x846c] &= 0xfc
        self.assertEqual(b[0x8470:0x8474], bytes.fromhex('eff03ff9'))
        with self.assertRaisesRegex(ValueError, '^caller instruction boundary mismatch$'):
            probe.caller_window(bytes(b),self.data[probe.CALLER])

    def test_full_file_pins(self):
        for path in (probe.BIN, probe.CALLER, probe.GUARD):
            with self.subTest(path=path):
                data=dict(self.data)
                b=bytearray(data[path]); b[0] ^= 1; data[path]=bytes(b)
                with self.assertRaises(ValueError) as error:
                    probe.pins(data)
                self.assertEqual(str(error.exception), 'pin mismatch: '+path)

    def test_real_guard_ast_mutation(self):
        raw=self.data[probe.GUARD]
        old=probe.CHECK.encode(); new=old.replace(b' == ', b' != ')
        self.assertEqual(raw.count(old),1)
        with self.assertRaisesRegex(ValueError, '^exact adaptation guard AST mismatch$'):
            probe.guard_ast(raw.replace(old,new))

    def test_cli_both_modes(self):
        for opt in ([],['-O']):
            p=subprocess.run([sys.executable,*opt,'-B',probe.__file__],capture_output=True,text=True)
            self.assertEqual(p.returncode,1)
            obj=json.loads(p.stdout)
            self.assertIs(obj['passed'],False)
            self.assertIs(obj['model_complete'],False)
            self.assertEqual(obj['evidence']['caller']['target'],'0x10402')

if __name__=='__main__': unittest.main()
