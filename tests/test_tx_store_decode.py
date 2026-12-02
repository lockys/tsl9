import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('tx_call', Path(__file__).resolve().parents[1] / 'scripts/verify-tx-call-boundary.py')
tx = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tx)


def store(rs1, rs2, imm, funct3):
    imm &= 0xfff
    return (((imm >> 5) << 25) | (rs2 << 20) | (rs1 << 15) |
            (funct3 << 12) | ((imm & 31) << 7) | 0x23).to_bytes(4, 'little')


class StoreDecodeTests(unittest.TestCase):
    def test_registers_offsets_and_widths(self):
        regs = [0xabcdef00 + i for i in range(32)]
        for base in range(32):
            for src in range(32):
                for imm in (-2048, -1, 0, 2047):
                    for f in range(3):
                        writes = []
                        tx.execute_store(store(base, src, imm, f), regs, lambda *args: writes.append(args))
                        size = 1 << f
                        self.assertEqual(writes, [(((regs[base] if base else 0) + imm) & tx.MASK,
                                                   size, (regs[src] if src else 0) & ((1 << (size * 8)) - 1))])

    def test_wrap_and_unmapped(self):
        regs = [0] * 32
        regs[1] = 0xffffffff
        writes = []
        tx.execute_store(store(1, 1, 1, 0), regs, lambda *args: writes.append(args))
        self.assertEqual(writes, [(0, 1, 255)])
        def unmapped(*args):
            raise ValueError('unmapped memory')
        with self.assertRaisesRegex(ValueError, 'unmapped'):
            tx.execute_store(store(1, 1, -1, 2), regs, unmapped)

    def test_c_swsp_handencoded(self):
        regs = [0xdeadbeef] * 32
        regs[2], regs[8] = 0xfffffff0, 0x12345678
        writes = []
        # C.SWSP x8,24(sp); x0,252(sp), including address wrap.
        for insn in (bytes.fromhex('22cc'), bytes.fromhex('82df')):
            tx.execute_store(insn, regs, lambda *args: writes.append(args))
        self.assertEqual(writes, [(8, 4, 0x12345678), (0xec, 4, 0)])
        # C.SWSP has no reserved or hint source/immediate combinations.
        for bad in (bytes.fromhex('22c8')[:1], bytes.fromhex('228c'), bytes.fromhex('23cc')):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, 'unsupported store'):
                tx.execute_store(bad, regs, lambda *args: self.fail('write'))

    def test_invalid_and_mutated_encodings(self):
        insn = store(1, 2, 0, 0)
        for bad in (insn[:3], bytes([insn[0] ^ 1]) + insn[1:], store(1, 2, 0, 3)):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, 'unsupported store'):
                tx.execute_store(bad, [0] * 32, lambda *args: self.fail('write'))


if __name__ == '__main__':
    unittest.main()
