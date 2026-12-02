import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('boundary', ROOT / 'scripts/verify-tx-call-boundary.py')
boundary = importlib.util.module_from_spec(spec)
spec.loader.exec_module(boundary)
REF = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
NATIVE = ROOT / 'artifacts/offline-images/ID2966-V4.1.60-tx-integrated/REBUILT-20261101-NOT-FLASH-VALIDATED.bin'


class IndirectOpcodeTests(unittest.TestCase):
    def test_register_target_link_and_fail_closed(self):
        # C.JALR x5 reads x5 before writing RA; C.JALR ra must do likewise.
        for raw, rs, target in (('8292', 5, 0x12345678), ('8290', 1, 0x12345678)):
            regs = [0] * 32
            regs[rs] = 0x12345679
            self.assertEqual(boundary.execute_indirect(bytes.fromhex(raw), regs, 0xfffffffe), target)
            self.assertEqual(regs[1], 0)
        regs = [0] * 32
        regs[6], regs[1] = 0xffffffff, 0x12345679
        self.assertEqual(boundary.execute_indirect(bytes.fromhex('0283'), regs, 0x100), 0xfffffffe)
        self.assertEqual(regs[1], 0x12345679)
        self.assertEqual(boundary.execute_indirect(bytes.fromhex('8280'), regs, 0x100), 0x12345678)
        for raw in ('0290', '0280', '0692', '0100', '829200', ''):
            regs = list(range(32)); before = regs[:]
            with self.subTest(raw=raw), self.assertRaisesRegex(ValueError, 'unsupported indirect'):
                boundary.execute_indirect(bytes.fromhex(raw), regs, 0)
            self.assertEqual(regs, before)


class LoadOpcodeTests(unittest.TestCase):
    def test_decoding_and_fail_closed(self):
        memory = {0xff: 0x80, 0x100: 0xff, 0x101: 0x12, 0x102: 0x34}
        def access(addr, size):
            if any((addr + i) not in memory for i in range(size)):
                raise ValueError('unmapped memory')
            return sum(memory[addr + i] << (8*i) for i in range(size))
        # lb/lh/lw/lbu/lhu x5,-1(x7), and C.LWSP x9,4(sp).
        for raw, expected in [('8382f3ff', 0xffffff80), ('8392f3ff', 0xffffff80),
                              ('83a2f3ff', 0x3412ff80), ('83c2f3ff', 0x80),
                              ('83d2f3ff', 0xff80)]:
            regs = [0]*32; regs[7] = 0x100
            boundary.execute_load(bytes.fromhex(raw), regs, access)
            self.assertEqual(regs[5], expected)
        regs = [0]*32; regs[2] = 0xfb
        boundary.execute_load(bytes.fromhex('9244'), regs, access)
        self.assertEqual(regs[9], 0x3412ff80)
        for raw in ('83b2f3ff', '83e2f3ff', '0240', '0000', '8300'):
            with self.subTest(raw=raw), self.assertRaisesRegex(ValueError, 'unsupported load'):
                boundary.execute_load(bytes.fromhex(raw), [0]*32, access)
        with self.assertRaisesRegex(ValueError, 'unmapped memory'):
            boundary.execute_load(bytes.fromhex('83a2f3ff'), [0]*32, access)
        # A load into x0 still performs the memory access.
        regs = [0]*32; regs[7] = 0x100
        boundary.execute_load(bytes.fromhex('0380f3ff'), regs, access)
        self.assertEqual(regs[0], 0)


class UpperOpcodeTests(unittest.TestCase):
    def test_upper_fields_and_rejections(self):
        for raw, pc, dst, expected in (
            ('b7523480', 0, 5, 0x80345000),  # lui x5,0x80345
            ('9702ffff', 0x100, 5, 0xffff0100),  # auipc x5,-16 pages
            ('97120000', 0xfffff800, 5, 0x800),  # wrap
            ('fd72', 0, 5, 0xfffff000),  # c.lui x5,-1
            ('37100000', 0, 0, 0),  # lui x0
            ('17100000', 0xffffffff, 0, 0),
        ):
            with self.subTest(raw=raw):
                regs = [123] * 32
                boundary.execute_upper(bytes.fromhex(raw), regs, pc)
                self.assertEqual(regs[dst], expected)
                self.assertEqual(regs[0], 0)
        for raw in ('0160', '0560', '0561', '8502', '93020000', 'b75234', ''):
            with self.subTest(raw=raw), self.assertRaisesRegex(ValueError, 'unsupported upper'):
                boundary.execute_upper(bytes.fromhex(raw), [0]*32, 0)

    def test_physical_pc_for_pack_auipc(self):
        regs = [0]*32
        boundary.execute_pack_op(0x8ad6, bytes.fromhex('97260020'), regs, 0xfffff800)
        self.assertEqual(regs[13], 0x20001800)
        with self.assertRaisesRegex(ValueError, 'unsupported pack'):
            boundary.execute_pack_op(0x8ad7, bytes.fromhex('97260020'), regs, 0xfffff800)


class PackOpcodeTests(unittest.TestCase):
    def test_independent_mul_addi_decode(self):
        # Hand-encoded instructions exercise fields not present in the PC allowlist.
        cases = [
            ('93020180', {3: 0}, 5, 0xfffff800),  # addi x5,x3,-2048
            ('9302f17f', {2: 1}, 5, 2048),          # addi x5,x2,2047
            ('b3023102', {2: 0xffffffff, 3: 2}, 5, 0xfffffffe),
            ('b3023102', {2: 0x80000000, 3: 2}, 5, 0),
            ('9302f0ff', {0: 123}, 5, 0xffffffff), # addi x5,x0,-1
            ('b3020102', {0: 123, 2: 9}, 5, 0),  # mul x5,x2,x0
            ('1300f17f', {2: 4}, 0, 0),          # addi x0,x2,2047
        ]
        for raw, inputs, dst, expected in cases:
            with self.subTest(raw=raw, inputs=inputs):
                regs = [0] * 32
                for reg, value in inputs.items(): regs[reg] = value
                boundary.execute_mul_addi(bytes.fromhex(raw), regs)
                self.assertEqual(regs[dst], expected)
                self.assertEqual(regs[0], 0)
        for raw in ('b3123102', 'b3023100', '93120180', '930201', '00000000'):
            with self.subTest(raw=raw), self.assertRaisesRegex(ValueError, 'unsupported arithmetic'):
                boundary.execute_mul_addi(bytes.fromhex(raw), [0] * 32)

    def test_arithmetic_and_rejections(self):
        cases = [
            (0x8ace, '93076042', 15, 1062),
            (0x8ad2, 'b307f602', 15, (0xfffffffc * 3) & boundary.MASK),
            (0x8ad2, 'b387c702', 15, (0xfffffffc * 3) & boundary.MASK),
            (0x8ad6, '97260020', 13, 0x2000aad6),
            (0x8ada, '9386666b', 13, 1717),
            (0x8ade, '6177', 14, 0xffff8000),
            (0x8ae0, '134757f5', 14, 0x55),
            (0x8ae4, '9375f40f', 11, 0x34),
            (0x8ae8, '9907', 15, 2),
            (0x8aea, 'b697', 15, 0xfffffffb),
        ]
        for pc, raw, dst, expected in cases:
            with self.subTest(pc=hex(pc)):
                r = [0] * 32
                r[8], r[12], r[13], r[14], r[15] = 0x1234, 3, 0xffffffff, 0xffffff00, 0xfffffffc
                boundary.execute_pack_op(pc, bytes.fromhex(raw), r)
                self.assertEqual(r[dst], expected)
                bad = bytearray.fromhex(raw); bad[0] ^= 4
                with self.assertRaises(ValueError): boundary.execute_pack_op(pc, bad, r)
                with self.assertRaises(ValueError): boundary.execute_pack_op(pc + 1, bytes.fromhex(raw), r)


    def test_multiply_signed_wrap_and_mutation(self):
        # Fixed RV32 MUL encodings from the two success-path layouts.
        for raw in ('b307f602', 'b387c702'):
            for lhs, rhs, expected in ((0xffffffff, 2, 0xfffffffe),
                                       (0x80000000, 2, 0),
                                       (0x7fffffff, 2, 0xfffffffe)):
                with self.subTest(raw=raw, lhs=lhs):
                    regs = list(range(32))
                    regs[12], regs[15] = lhs, rhs
                    before = regs[:]
                    boundary.execute_pack_op(0x8ad2, bytes.fromhex(raw), regs)
                    before[15] = expected
                    self.assertEqual(regs, before)
                    bad = bytearray.fromhex(raw)
                    bad[0] ^= 4
                    with self.assertRaisesRegex(ValueError, 'unsupported pack instruction'):
                        boundary.execute_pack_op(0x8ad2, bad, regs)

    def test_pack_wraparound(self):
        r = [0]*32
        r[12], r[15] = 0xffffffff, 0x80000000
        boundary.execute_pack_op(0x8ad2, bytes.fromhex('b307f602'), r)
        self.assertEqual(r[15], 0x80000000)
        r[15] = 0xfffffffd
        boundary.execute_pack_op(0x8ae8, bytes.fromhex('9907'), r)
        self.assertEqual(r[15], 3)


class CallBoundaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not REF.is_file() or not NATIVE.is_file():
            raise unittest.SkipTest('local diagnostic images unavailable')
        cls.ref = boundary.g.attr.window(REF)
        cls.native = boundary.g.attr.window(NATIVE)

    def test_matrix(self):
        self.assertEqual(boundary.verify(self.ref, self.native)['cases'], 6)

    def test_opaque_stub_continuation(self):
        r = [0]*32
        r[1:4] = [0x12345679, 0x1020, 0x2000]
        r[10] = 0x1234
        mem = {a: 0 for a in range(0x1000, 0x1020)}
        mem.update({a: 0 for a in range(0x2096, 0x209c)})
        mem.update({a: 0 for a in range(0x4013c, 0x40140)})
        mem[0x2096], mem[0x2097] = 0x34, 0x12
        mem[0x4013c] = 0x78
        for second in (False, True):
            mem[0x209a], mem[0x209b] = ((0x34, 0x12) if second else (0, 0))
            for value in (0, 2, 0xffffffff):
                stub = {'target': 0x78, 'return': value, 'writes': [(0x2098, 1, 0xaa)]}
                a = boundary.execute(self.ref, r, mem, stub=stub)
                b = boundary.execute(self.native, r, mem, stub=stub)
                self.assertEqual(a, b)
                self.assertEqual(a['pc'], 0x8ab4 if second else 0x8aca)
                self.assertEqual(a['memory'][0x2098], 0xaa)
            with self.assertRaises(ValueError):
                boundary.execute(self.ref, r, mem, stub={'target': 0, 'return': 0, 'writes': []})
            for code in (self.ref, self.native):
                with self.assertRaisesRegex(ValueError, 'unmapped memory'):
                    boundary.execute(code, r, mem, stub={'target': 0x78, 'return': 1, 'writes': []})
                if not second:
                    bad = bytearray(code); bad[0x8acc-boundary.g.START] ^= 4
                    with self.assertRaisesRegex(ValueError, 'unsupported instruction'):
                        boundary.execute(bad, r, mem, stub={'target': 0x78, 'return': 1, 'writes': []})

    def test_success_to_tail_boundary(self):
        for length in (0, 1, 1039):
            for lane in (0, 1):
                with self.subTest(length=length, lane=lane):
                    r = [0]*32
                    r[1:4] = [0x12345679, 0x1020, 0x2000]
                    r[10:14] = [0x1234, 0xab, 0x3000, length]
                    mem = {a: 0 for a in range(0x1000, 0x1020)}
                    mem.update({a: 0 for a in range(0x2094, 0x209c)})
                    mem.update({a: (a & 255) for a in range(0x3000, 0x3000+length)})
                    mem.update({a: 0 for a in range(0x2000b18c+lane*1062, 0x2000b18c+lane*1062+length+12)})
                    mem.update({a: 0 for a in range(0x40050, 0x40054)})
                    mem.update({a: 0 for a in range(0x4013c, 0x40140)})
                    mem[0x2096], mem[0x2097] = ((0x34, 0x12) if lane == 0 else (0, 0))
                    mem[0x209a], mem[0x209b] = 0x34, 0x12
                    mem[0x4013c], mem[0x40050] = 0x78, 0x40
                    stub = {'target': 0x78, 'return': 1, 'writes': []}
                    a = boundary.execute(self.ref, r, mem, stub=stub)
                    b = boundary.execute(self.native, r, mem, stub=stub)
                    self.assertEqual((a['writes'], a['memory'], a['target'], a['calls']),
                                     (b['writes'], b['memory'], b['target'], b['calls']))
                    self.assertEqual((a['pc'], b['pc'], a['target']), (0x8b50, 0x8b6a, 0x40))
                    self.assertEqual((a['boundary'], b['boundary']), ('opaque_tail', 'opaque_tail'))
                    for reg in (1, 2, 8, 9, 10, 11, 12, 13, 18, 19):
                        self.assertEqual(a['registers'][reg], b['registers'][reg])
                    self.assertEqual(a['registers'][2], 0x1020)
                    packet = 0x2000b18c + lane*1062 + 6
                    self.assertEqual([a['memory'][packet+i] for i in range(5)],
                                     [0x55, 0x7f, 0xab, length >> 8, length & 255])
                    self.assertEqual(a['memory'][packet+5+length],
                                     ((length & 255) + (length >> 8) + 0xab + sum(range(length)) ) & 255)
                    for code, address in ((self.ref, 0x8aec), (self.native, 0x8b2e)):
                        bad = bytearray(code); bad[address-boundary.g.START] ^= 4
                        with self.assertRaisesRegex(ValueError, 'unsupported instruction'):
                            boundary.execute(bad, r, mem, stub=stub)
                    missing = dict(mem); del missing[packet]
                    with self.assertRaisesRegex(ValueError, 'unmapped memory'):
                        boundary.execute(self.ref, r, missing, stub=stub)

    def test_overlength_returns_without_memory_access(self):
        for length in (1040, 0xffffffff):
            r = [0] * 32
            r[1], r[10], r[13] = 0x12345679, 0x4321, length
            for code in (self.ref, self.native):
                result = boundary.execute(code, r, {})
                self.assertEqual(result['return_pc'], 0x12345678)
                self.assertEqual(result['boundary'], 'opaque_return')
                self.assertEqual(result['registers'][1], 0x12345679)
                self.assertEqual(result['registers'][10], 0x4321)
                self.assertEqual(result['writes'], [])
                self.assertEqual(result['calls'], [])
                self.assertEqual([t[0] for t in result['trace']], [0x8a56, 0x8a5a, 0x8b6c])
                with self.assertRaises(ValueError):
                    boundary.execute(code, r, {}, limit=2)

    def test_fail_closed(self):
        r = [0]*32
        r[2], r[3] = 0x1020, 0x2000
        mem = {a: 0 for a in range(0x1000, 0x1020)}
        mem.update({a: 0 for a in range(0x2096, 0x2098)})
        mem.update({a: 0 for a in range(0x4013c, 0x40140)})
        for code in (self.ref, self.native):
            result = boundary.execute(code, r, mem)
            self.assertEqual(result['pc'], 0x8a8e)
            self.assertEqual(result['boundary'], 'opaque_call')
            self.assertEqual(result['registers'][1], 0x8a90)
            self.assertEqual(len(result['writes']), 5)
            for address in (0x1018, 0x2096, 0x4013c):
                missing = dict(mem); del missing[address]
                with self.assertRaises(ValueError): boundary.execute(code, r, missing)
            with self.assertRaises(ValueError): boundary.execute(code, r, mem, limit=1)
            bad = bytearray(code); bad[0x8a86-boundary.g.START] ^= 1
            with self.assertRaises(ValueError): boundary.execute(bad, r, mem)
        self.assertEqual(mem[0x1018], 0)  # execution copies caller memory


if __name__ == '__main__': unittest.main()
