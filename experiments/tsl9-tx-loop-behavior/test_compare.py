import tempfile
import unittest
from pathlib import Path
from compare import REF, CAND, HASHES, check_image, run
from code_alias import witness


def fixture(n, lane=0, source=0x2000):
    state = dict(a1=0, a2=lane, a3=0x3000, a4=0xf9, a5=0x3006,
                 s0=n, s1=source, s2=0x1234, s3=0x56, sp=0x7000,
                 gp=0x8000, ra=0x12345678, a0=0, a6=0, t1=0)
    memory = {i: ((i * 37 + (i >> 3)) & 255)
              for start, end in [(0x2000, 0x4000), (0x7000, 0x7020),
                                 (0x8000, 0x8200), (0x40050, 0x40054)]
              for i in range(start, end)}
    return state, memory


class Compare(unittest.TestCase):
    def test_pinned_instructions(self):
        check_image(REF, HASHES[0]); check_image(CAND, HASHES[1])

    def test_loop_tail_and_expected_effects(self):
        for n in (0, 1, 2, 255, 256, 1039):
            for lane in (0, 1):
                with self.subTest(n=n, lane=lane):
                    state, mem = fixture(n, lane)
                    ref = run('ref', state, mem)
                    cand = run('candidate', state, mem)
                    self.assertEqual(ref, cand)
                    regs, out, events, iterations = ref
                    self.assertEqual(iterations, n)
                    self.assertEqual(bytes(out[0x300b+i] for i in range(n)),
                                     bytes(mem[0x2000+i] for i in range(n)))
                    self.assertEqual(out[0x300b+n], (0xf9 + sum(mem[0x2000+i] for i in range(n))) & 255)
                    desc = 0x3000 + lane*0x426
                    self.assertEqual(out[desc+2] | (out[desc+3] << 8), n+6)
                    self.assertEqual((out[desc+4], out[desc+5]), (0, 0))
                    self.assertEqual(regs['a0'], mem[0x8094+4*lane])
                    self.assertEqual(regs['t1'], sum(mem[0x40050+i] << (8*i) for i in range(4)))
                    self.assertEqual(regs['sp'], 0x7020)
                    self.assertEqual(len(events), 2*n+10)

    def test_overlapping_source_destination(self):
        state, mem = fixture(20, source=0x300a)
        a = run('ref', state, mem); b = run('candidate', state, mem)
        self.assertEqual(a, b)
        self.assertEqual(bytes(a[1][0x300b+i] for i in range(20)), bytes([mem[0x300a]])*20)

    def test_code_as_payload_counterexample(self):
        ref, cand = witness()
        self.assertEqual((ref[0], ref[1], ref[3]), (0xa2, 0xa2, 1))
        self.assertEqual((cand[0], cand[1], cand[3]), (0x33, 0x33, 1))
        self.assertEqual(ref[2][0], ('read', 0x8b14, 1, 0xa2))
        self.assertEqual(cand[2][0], ('read', 0x8b14, 1, 0x33))

    def test_witness_rejects_modified_image(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'image.bin'
            data = bytearray(REF.read_bytes())
            data[0xb14] ^= 1
            p.write_bytes(data)
            with self.assertRaises(ValueError): witness(p, CAND)
            data = bytearray(CAND.read_bytes())
            data[0xb14] ^= 1
            p.write_bytes(data)
            with self.assertRaises(ValueError): witness(REF, p)

    def test_negative_mutant_detected(self):
        s, m = fixture(4)
        self.assertNotEqual(run('ref', s, m), run('candidate', s, m, mutant=True))

    def test_budget_and_unmapped(self):
        s, m = fixture(2)
        with self.assertRaises(RuntimeError): run('ref', s, m, budget=1)
        del m[0x2000]
        with self.assertRaises(KeyError): run('candidate', s, m)

    def test_changed_and_short_window_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'image.bin'
            data = bytearray(76800)
            with REF.open('rb') as f:
                f.seek(0x8b0a-0x8000); data[0xb0a:0xb6c] = f.read(0x62)
            p.write_bytes(data); check_image(p, HASHES[0])
            data[0xb14] ^= 1; p.write_bytes(data)
            with self.assertRaises(ValueError): check_image(p, HASHES[0])
            p.write_bytes(data[:-1])
            with self.assertRaises(ValueError): check_image(p, HASHES[0])


if __name__ == '__main__': unittest.main()
