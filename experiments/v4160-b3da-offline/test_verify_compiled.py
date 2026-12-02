import unittest
import verify_compiled as probe

class Candidate(unittest.TestCase):
    def test_compilation_and_negative_controls(self):
        result=probe.experiment()
        self.assertTrue(result['isolated_checks_passed'])
        self.assertFalse(result['passed'])
        for mode in ('c','c++'):
            cases=result['cases'][mode]
            self.assertEqual(cases['original-correct']['bytes'],probe.EXPECTED.hex())
            self.assertTrue(cases['original-correct']['matches'])
            for key in ('original-wrong-address','signed-correct','increment-correct','constant-correct'):
                self.assertFalse(cases[key]['matches'])

    def test_decoder_length_opcode_and_immediate(self):
        self.assertEqual(probe.decode_leaf(probe.EXPECTED),probe.TARGET)
        for offset in (0,4,8):
            altered=bytearray(probe.EXPECTED); altered[offset]^=1
            with self.subTest(offset=offset),self.assertRaises(ValueError):
                probe.decode_leaf(altered)
        with self.assertRaises(ValueError): probe.decode_leaf(probe.EXPECTED[:-1])
        altered=bytearray(probe.EXPECTED); altered[6]^=0x10
        self.assertNotEqual(probe.decode_leaf(altered),probe.TARGET)

if __name__=='__main__': unittest.main()
