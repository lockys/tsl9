"""Offline negative controls for every fetched instruction on two real TX paths."""
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('tx_boundary_mutations', ROOT / 'scripts/verify-tx-call-boundary.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
REF = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
NATIVE = ROOT / 'artifacts/offline-images/ID2966-V4.1.60-tx-integrated/REBUILT-20261101-NOT-FLASH-VALIDATED.bin'


class TraceMutationTests(unittest.TestCase):
    def test_fetched_prefix_bytes_fail_closed(self):
        ref, native = (m.g.attr.window(path) for path in (REF, NATIVE))
        m.g.attr.attribute(ref, native)  # pin both windows before the mutations
        for code in (ref, native):
            for lane in (0, 1):
                regs = [0] * 32
                regs[1:4] = [0x12345679, 0x1020, 0x2000]
                regs[8:14] = [8, 9, 0x1234, 11, 12, 1]
                mem = {a: 0 for a in range(0x1000, 0x1020)}
                mem.update({a: 0 for a in range(0x2096, 0x209c)})
                mem.update({a: 0 for a in range(0x4013c, 0x40140)})
                if lane == 0:
                    mem[0x2096], mem[0x2097] = 0x34, 0x12
                mem[0x209a], mem[0x209b] = 0x34, 0x12
                for i, value in enumerate((0x79, 0x56, 0x34, 0x12)):
                    mem[0x4013c + i] = value
                result = m.execute(code, regs, mem)
                self.assertEqual(result['boundary'], 'opaque_call')
                for pc, _, _ in result['trace']:
                    # These prefix paths have identical logical and physical PCs.
                    self.assertLess(pc, 0x8b10)
                    offset = pc - m.g.START
                    size = 4 if code[offset] & 3 == 3 else 2
                    for byte in range(size):
                        mutated = bytearray(code)
                        mutated[offset + byte] ^= 1
                        with self.subTest(lane=lane, pc=hex(pc), byte=byte), self.assertRaises(ValueError):
                            m.execute(mutated, regs, mem)

    def test_unfetched_instruction_is_not_validated_by_execute(self):
        # The interpreter gates fetched bytes, not the entire window. A mutation
        # beyond an opaque call must not be mistaken for an unreachable proof.
        ref, native = (m.g.attr.window(path) for path in (REF, NATIVE))
        m.g.attr.attribute(ref, native)
        regs = [0] * 32
        regs[1:4] = [0x12345679, 0x1020, 0x2000]
        regs[8:14] = [8, 9, 0x1234, 11, 12, 1]
        mem = {a: 0 for a in range(0x1000, 0x1020)}
        mem.update({a: 0 for a in range(0x2096, 0x209c)})
        mem.update({a: 0 for a in range(0x4013c, 0x40140)})
        mem[0x2096], mem[0x2097] = 0x34, 0x12
        for i, value in enumerate((0x79, 0x56, 0x34, 0x12)):
            mem[0x4013c + i] = value
        for code in (ref, native):
            original = m.execute(code, regs, mem)
            self.assertEqual(original['boundary'], 'opaque_call')
            self.assertNotIn(0x8ace, [pc for pc, _, _ in original['trace']])
            mutated = bytearray(code)
            mutated[0x8ace - m.g.START] ^= 1
            self.assertEqual(m.execute(mutated, regs, mem), original)


if __name__ == '__main__':
    unittest.main()
