import unittest
import caller_pack_projection as p

class CallerPack(unittest.TestCase):
    def test_original_and_all_halfwords(self):
        report=p.experiment()
        self.assertEqual(report['cases'],266752)

    def test_original_field_reconstruction_and_preservation(self):
        for h in (0,7,8,2047,2048,0xffff):
            for old in range(256):
                mem,_=p.execute(p.CODE,h,old)
                low,high=mem[0x20010025],mem[0x20010026]
                self.assertEqual(low&31,old&31)
                self.assertEqual((low>>5)|(high<<3),h&0x7ff)

    def test_instruction_mutations_not_silently_accepted(self):
        # A valid changed ANDI changes semantics; a changed compressed opcode
        # is explicitly unsupported by the narrow decoder.
        changed=bytearray(p.CODE); changed[2]=0x35
        self.assertNotEqual(p.execute(changed,4,0),p.oracle(4,0,0x20010000))
        changed=bytearray(p.CODE); changed[12]^=4
        with self.assertRaises(ValueError): p.execute(changed,0,0)
        with self.assertRaises(ValueError): p.execute(p.CODE[:-1],0,0)

    def test_identity(self):
        image=bytearray(p.v.IMAGE.read_bytes())
        self.assertEqual(p.code_from(image),p.CODE)
        image[p.START-0x8000]^=1
        with self.assertRaises(ValueError): p.code_from(image)

if __name__=='__main__': unittest.main()
