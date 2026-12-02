import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('proof', HERE / 'probe.py')
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)


class ProofTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = p.BIN.read_bytes()

    def mutation(self, pc, mask):
        data = bytearray(self.data)
        data[pc - p.BASE] ^= mask
        return data

    def test_every_guarded_byte_is_real_memory(self):
        for pc, text in p.SITES.items():
            for offset in range(len(bytes.fromhex(text))):
                with self.subTest(pc=hex(pc), offset=offset):
                    with self.assertRaisesRegex(ValueError, 'bytes at'):
                        p.evidence(self.mutation(pc + offset, 1))

    def test_pair_pc_immediate_opcode_and_register_guards(self):
        for pc, rd, target in ((0x1094c, 10, p.LEAF), (0x10bc6, 13, 0x1056e), (0x10be4, 13, p.LEAF)):
            with self.subTest(pc=hex(pc)):
                self.assertEqual(p.pair(self.data, pc), (rd, target))
                shifted = bytearray(self.data)
                off = pc - p.BASE
                shifted[off+2:off+10] = self.data[off:off+8]
                self.assertEqual(p.pair(shifted, pc+2), (rd, target + 2))
                changed_lo = {0x1094c: 0x106c4, 0x10bc6: 0x1046e, 0x10be4: 0x104c4}
                self.assertEqual(p.pair(self.mutation(pc+7, 0x10), pc), (rd, changed_lo[pc]))
                self.assertEqual(p.pair(self.mutation(pc+2, 0x10), pc), (rd, target + 0x100000))
                with self.assertRaisesRegex(ValueError, 'pair opcode'):
                    p.pair(self.mutation(pc, 1), pc)
                with self.assertRaisesRegex(ValueError, 'pair opcode'):
                    p.pair(self.mutation(pc+4, 1), pc)
                with self.assertRaisesRegex(ValueError, 'pair registers'):
                    p.pair(self.mutation(pc+5, 0x80), pc)

    def test_jal_pc_immediate_opcode_rd_guards(self):
        for pc, rd, target in ((0x10956, 1, 0x1083c), (0x10bda, 1, 0x107c6), (0x10bbe, 0, 0x107c6)):
            with self.subTest(pc=hex(pc)):
                self.assertEqual(p.jal(self.data, pc), (rd, target))
                data = bytearray(self.data); off = pc-p.BASE
                data[off+2:off+6] = self.data[off:off+4]
                self.assertNotEqual(p.jal(data, pc+2)[1], target)
                self.assertNotEqual(p.jal(self.mutation(pc+2, 0x10), pc)[1], target)
                self.assertNotEqual(p.jal(self.mutation(pc, 0x80), pc)[0], rd)
                with self.assertRaisesRegex(ValueError, 'jal opcode'):
                    p.jal(self.mutation(pc, 1), pc)

    def test_compressed_guards(self):
        pc = 0x10bf6
        self.assertEqual(p.cj(self.data, pc), 0x10bbe)
        self.assertNotEqual(p.cj(self.mutation(pc, 4), pc), 0x10bbe)
        with self.assertRaisesRegex(ValueError, 'c.j opcode'):
            p.cj(self.mutation(pc, 1), pc)
        for pc, rs in ((0x10846, 15), (0x107d6, 13)):
            with self.assertRaisesRegex(ValueError, 'c.jalr fields'):
                p.cjalr(self.mutation(pc, 0x80), pc, rs, p.LEAF)
        with self.assertRaisesRegex(ValueError, 'c.mv fields'):
            p.cmv(self.mutation(0x1083e, 4), 0x1083e, 15, 10)

    def test_pointer_construction_independent_fields_and_guards(self):
        pc = 0x10bc6
        raw = p.at(self.data, pc, 8)
        self.assertEqual(raw.hex(), '970600009386869a')
        u = int.from_bytes(raw[:4], 'little')
        i = int.from_bytes(raw[4:], 'little')
        self.assertEqual((u & 0x7f, (u >> 7) & 31, u >> 12), (0x17, 13, 0))
        self.assertEqual((i & 0x707f, (i >> 7) & 31, (i >> 15) & 31), (0x13, 13, 13))
        imm = (i >> 20) - 0x1000
        self.assertEqual(imm, -0x658)
        self.assertEqual(pc + imm, 0x1056e)
        for offset, mask, error in ((0, 1, 'pair opcode'), (4, 1, 'pair opcode'),
                                    (0, 0x80, 'pair registers'), (4, 0x80, 'pair registers'),
                                    (5, 0x80, 'pair registers')):
            with self.subTest(offset=offset, mask=mask):
                mutated = self.mutation(pc + offset, mask)
                with self.assertRaisesRegex(ValueError, '^' + error + '$'):
                    p.pair(mutated, pc)
                with self.assertRaisesRegex(ValueError, '^bytes at 0x10bc6$'):
                    p.evidence(mutated)
        for offset, mask in ((2, 0x10), (7, 0x10)):
            with self.assertRaisesRegex(ValueError, '^bytes at 0x10bc6$'):
                p.evidence(self.mutation(pc + offset, mask))
        shifted = bytearray(self.data)
        off = pc - p.BASE
        shifted[off + 2:off + 10] = self.data[off:off + 8]
        self.assertEqual(p.pair(shifted, pc + 2), (13, 0x10570))
        with self.assertRaisesRegex(ValueError, '^bytes at 0x10bc6$'):
            p.evidence(shifted)

    def test_cjalr_synthetic_odd_even_target_and_ra(self):
        for pc, rs, ra in ((0x10846, 15, 0x10848), (0x107d6, 13, 0x107d8)):
            for value, target in ((0x12345678, 0x12345678), (0x12345679, 0x12345678),
                                  (0xffffffff, 0xfffffffe)):
                with self.subTest(pc=hex(pc), value=hex(value)):
                    self.assertEqual(p.cjalr(self.data, pc, rs, value), (target, ra))
            with self.assertRaisesRegex(ValueError, '^c.jalr fields$'):
                p.cjalr(self.mutation(pc, 1), pc, rs, 0)

    def test_scan_detects_mutated_reference(self):
        self.assertTrue(p.scan(self.data))
        for pc in (0x1094c, 0x10be4):
            with self.assertRaisesRegex(ValueError, 'bounded pair scan'):
                p.scan(self.mutation(pc+7, 0x10))

    def test_cli_normal_and_optimized_and_false_exit_one(self):
        for flags in ([], ['-O']):
            result = subprocess.run([sys.executable, *flags, str(HERE/'probe.py')], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('"passed": true', result.stdout)
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                script = root/'experiments'/'proof'/'probe.py'
                script.parent.mkdir(parents=True)
                script.write_bytes((HERE/'probe.py').read_bytes())
                fake = root/'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
                fake.parent.mkdir(parents=True)
                fake.write_bytes(self.mutation(0x1094c, 1))
                result = subprocess.run([sys.executable, *flags, str(script)], capture_output=True, text=True)
                self.assertEqual(result.returncode, 1)
                self.assertIn('BIN identity', result.stderr)
                self.assertNotIn('"passed": true', result.stdout)


if __name__ == '__main__':
    unittest.main()
