import contextlib
import io
import json
import subprocess
import sys
import unittest
from unittest.mock import patch
import probe as p

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = p.BIN.read_bytes()

    def test_real_and_corruption(self):
        result = p.analyze(self.data)
        self.assertEqual(result['leaf']['target'], 0x2000bf64)
        self.assertEqual(result['leaf']['offset'], -1404)
        self.assertEqual([x['pc'] for x in result['raw_candidate_jal']], [0x13870, 0x146fc])
        for pc, text in p.WINDOWS.items():
            for i in range(len(bytes.fromhex(text))):
                bad = bytearray(self.data)
                bad[pc-p.BASE+i] ^= 1
                with self.assertRaisesRegex(ValueError, 'window'):
                    p.analyze(bad)

    def test_pair_fields_and_wrap(self):
        def word(x): return x.to_bytes(4, 'little')
        def lui(reg, imm): return word((imm & 0xfffff000) | reg << 7 | 0x37)
        def lbu(base, dest, imm): return word((imm & 4095) << 20 | base << 15 | 4 << 12 | dest << 7 | 3)
        def sb(base, src, imm):
            imm &= 4095
            return word((imm >> 5) << 25 | src << 20 | base << 15 | (imm & 31) << 7 | 0x23)
        x = p.pair(lui(3, 0xfffff000) + lbu(3, 4, -1), 0, 0)
        self.assertEqual((x['target'], x['data_register'], x['offset']), (0xffffefff, 4, -1))
        x = p.pair(lui(3, 0x1000) + sb(3, 7, -2048), 0, 0)
        self.assertEqual((x['target'], x['data_register']), (0x800, 7))
        auipc = word(0x00000097) + lbu(1, 2, -1)
        self.assertEqual(p.pair(auipc, 0xffffffff, 0xffffffff)['target'], 0xfffffffe)
        for raw in [lui(0, 0) + lbu(0, 1, 0), lui(3, 0) + lbu(4, 1, 0),
                    word(0x13) + lbu(3, 1, 0), lui(3, 0) + word(3), auipc[:-1]]:
            with self.assertRaises(ValueError): p.pair(raw, 0, 0)

    def test_jal_and_bounds(self):
        for pc, displacement in ((0x13870, -25488), (0x146fc, -29212)):
            x = p.jal(self.data, pc)
            self.assertEqual((x['rd'], x['offset'], x['target']), (1, displacement, p.LEAF))
        # jal x0,+2 at the top of the address space wraps to zero.
        self.assertEqual(p.jal(bytes.fromhex('6f002000'), 0xfffffffe, 0xfffffffe)['target'], 0)
        for raw in (b'\x6f\x00\x00', b'\x13\x00\x00\x00'):
            with self.assertRaises(ValueError): p.jal(raw, 0, 0)
        with self.assertRaises(ValueError): p.read(self.data, p.BASE-1, 4)

    def test_conditional_walks_and_exact_fields(self):
        self.assertEqual(p.boundaries(self.data, 0x1386c, 0x13870), [[0x1386c, 4]])
        self.assertEqual([n for _, n in p.boundaries(self.data, 0x146e8, 0x146fc)], [2, 4, 2, 4, 2, 2, 2, 2])
        for pc, op, reg, datareg, imm in ((0xd4a8, 'lbu', 13, 13, -1348), (0xd4c0, 'sb', 13, 15, -1372), (0xd4e0, 'lbu', 10, 10, -1404)):
            x = p.pair(self.data, pc)
            self.assertEqual((x['upper'], x['operation'], x['base_register'], x['data_register'], x['offset'], x['target']), ('auipc', op, reg, datareg, imm, p.TARGET))
        for start, end in ((0x1386c, 0x1386e), (0x1386d, 0x13870), (0x13870, 0x1386c), (p.BASE+p.SIZE-2, p.BASE+p.SIZE+2)):
            with self.assertRaises(ValueError): p.boundaries(self.data, start, end)
        with self.assertRaises(ValueError): p.boundaries(bytes.fromhex('1f00'), 0, 2, 0)
        with self.assertRaises(ValueError): p.read(self.data, p.BASE+p.SIZE, 1)

    def test_identity_and_cli(self):
        original_read = p.Path.read_bytes
        for path in [p.BIN, *(p.ROOT / name for name in p.SOURCES)]:
            def corrupted(self):
                data = original_read(self)
                return data[:-1] + bytes([data[-1] ^ 1]) if self == path else data
            with patch.object(p.Path, 'read_bytes', corrupted), contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(p.cli(), 1)
            self.assertIn('identity:', json.loads(output.getvalue())['error'])
        for flags in ([], ['-O']):
            result = subprocess.run([sys.executable, *flags, '-B', str(p.Path(p.__file__))], capture_output=True, text=True)
            self.assertEqual(result.returncode, 1, result.stderr)
            obj = json.loads(result.stdout)
            self.assertFalse(obj['passed'])
            self.assertTrue(obj['bounded_scan_checks_passed'])
        old = p.SHA
        try:
            p.SHA = '0'*64
            with contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(p.cli(), 1)
            self.assertFalse(json.loads(output.getvalue())['bounded_scan_checks_passed'])
        finally:
            p.SHA = old

if __name__ == '__main__': unittest.main()
