import hashlib
import unittest
from unittest.mock import patch
import continuous_zero as prior
import nonzero_decode as n

class Nonzero(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.raw = n.BIN.read_bytes()

    def state(self, gp=0x6000, byte=4):
        r = [0]*32
        r[1], r[2], r[3], r[8], r[10] = 0x7770, 0x4000, gp, 0x1234, 0x5000
        m = {a: 0 for a in range(0x3fe0,0x4000)}
        m.update({0x5000: 0x1c, 0x5001: 2, 0x5002: 99, 0x5003: byte, 0x2000bfb5: 3})
        m[(gp+193)&n.MASK] = 0xab
        return r,m

    def test_path_and_semantics(self):
        for gp in (0x6000, 0x3fec-193, 0xffffff80):
            with self.subTest(gp=gp):
                r,m = self.state(gp)
                earlier = prior.run(self.raw,r,m)
                self.assertEqual(earlier['pc'],0x1084c)
                before = list(earlier['registers'])
                out = n.run(self.raw, before, m)
                self.assertIs(out['memory'],m)
                self.assertEqual([x[0] for x in out['steps']], [0x1084c,0x1084e,0x820c,0x820e,0x8212,0x8216,0x8218,0x821c,0x10852,0x10854,0x10858,0x1085a,0x1085e,0x10862])
                self.assertEqual(out['events'],[(0x8218,'write',(gp+193)&n.MASK,1,0)])
                expected = before[:]
                expected[1],expected[10],expected[11],expected[12],expected[13],expected[15] = 0x10866,0x107c0,0,2000,0,(gp+192)&n.MASK
                self.assertEqual(out['registers'],expected)
                self.assertEqual(out['pc'],0x9124)
                self.assertEqual(m[(gp+193)&n.MASK],0)

    def test_reject(self):
        r,m = self.state(); state = prior.run(self.raw,r,m)
        for address in (0x1084c,0x1084e,0x820c,0x820e,0x8212,0x8216,0x8218,0x821c,0x10862):
            bad = bytearray(self.raw); bad[address-0x8000] ^= 1
            with self.subTest(address=address), self.assertRaisesRegex(ValueError,'image identity'):
                n.run(bad,state['registers'],m.copy())
        r2 = state['registers'][:]; r2[10]=0
        with self.assertRaisesRegex(ValueError,'nonzero entry'): n.run(self.raw,r2,m.copy())
        m2=m.copy(); del m2[0x6000+193]
        with self.assertRaisesRegex(ValueError,'unmapped'): n.run(self.raw,state['registers'],m2)
        with self.assertRaisesRegex(ValueError,'unknown PC'): n.decode(self.raw,0x9124)
        r,m = self.state(byte=3); self.assertEqual(prior.run(self.raw,r,m)['pc'],0x109bc)

    def test_boundaries_fail_closed(self):
        for start, data in n.WINDOWS.items():
            end = start + len(bytes.fromhex(data))
            for pc in range(start, end + 1):
                with self.subTest(pc=hex(pc)):
                    if pc in n.INSTRUCTIONS:
                        n.decode(self.raw, pc)
                        with self.assertRaisesRegex(ValueError, 'truncated instruction'):
                            n.decode(self.raw[:pc - 0x8000 + n.INSTRUCTIONS[pc] - 1], pc)
                    else:
                        with self.assertRaisesRegex(ValueError, 'unknown PC'):
                            n.decode(self.raw, pc)
        bad = bytearray(self.raw)
        bad[0x8212 - 0x8000] &= ~3
        with self.assertRaisesRegex(ValueError, 'instruction length'):
            n.decode(bad, 0x8212)

    def test_rehashed_mutants_reach_semantics(self):
        r, m = self.state()
        entry = prior.run(self.raw, r, m)['registers']
        baseline_memory = m.copy()
        baseline_memory[0x6000 + 194] = 0xcd
        baseline = n.run(self.raw, entry, baseline_memory.copy())
        for pc, offset, bits, outcome in ((0x8212, 2, 0x10, 'operand'),
                                          (0x8218, 1, 0x10, 'opcode')):
            with self.subTest(outcome=outcome):
                mutant = bytearray(self.raw)
                mutant[pc - 0x8000 + offset] ^= bits
                windows = dict(n.WINDOWS)
                start = 0x820c
                windows[start] = mutant[start - 0x8000:start - 0x8000 + len(bytes.fromhex(windows[start]))].hex()
                # Test-only identity for the in-memory mutant; never modify the BIN.
                with patch.object(n, 'SHA', hashlib.sha256(mutant).hexdigest()), patch.object(n, 'WINDOWS', windows):
                    n.verify(mutant)
                    if outcome == 'operand':
                        self.assertEqual(n.decode(mutant, pc), ('addi', 15, 3, 193, 4))
                        result = n.run(mutant, entry, baseline_memory.copy())
                        self.assertEqual(result['events'], [(0x8218, 'write', 0x6000 + 194, 1, 0)])
                        self.assertNotEqual(result['events'], baseline['events'])
                        self.assertNotEqual(result['memory'], baseline['memory'])
                    else:
                        with self.assertRaisesRegex(ValueError, 'unsupported instruction'):
                            n.run(mutant, entry, baseline_memory.copy())

    def test_independent_decodes(self):
        expected = {0x1084c:('addi',10,0,0,2), 0x1084e:('jal',1,0x820c,4),
                    0x820c:('addi',15,0,2,2), 0x820e:('bltu',15,10,0x821c,4),
                    0x8212:('addi',15,3,192,4), 0x8216:('add',15,15,10,2),
                    0x8218:('sb',15,0,1,4), 0x821c:('jalr',0,1,0,2),
                    0x10852:('addi',13,0,0,2), 0x10854:('addi',12,0,2000,4),
                    0x10858:('addi',11,0,0,2), 0x1085a:('auipc',10,0,4),
                    0x1085e:('addi',10,10,-154,4), 0x10862:('jal',1,0x9124,4)}
        n.verify(self.raw)
        for pc, ins in expected.items(): self.assertEqual(n.decode(self.raw,pc),ins)

if __name__ == '__main__': unittest.main()
