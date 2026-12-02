"""Offline bounded RV32C caller-to-writer slice; RAM and faults are synthetic.

Entry at 0xc884 is assumed, not evidence for preceding conditions or reachability.
The original caller always stores zero and takes only the not-taken branch;
incoming values test overwriting, not nonzero writer inputs. Mutations are
synthetic controls, not evidence of reachable firmware behavior. RAM omissions
are synthetic faults, not hardware traps or shared-memory interactions. This is
a Python model, not a CPU emulator. Branch destinations are not executed.
"""
from pathlib import Path
import subprocess
import unittest

from test_writer import BASE, BIN, MASK, SLOT, decode, identity, signed

ENTRY = 0xc884
EXPECTED = {
    0xc884: ('li', 10, 0, 2),
    0xc886: ('jal', 1, 0xc7aa, 2),
    0xc7aa: ('auipc', 14, 0x1ffff000, 4),
    0xc7ae: ('sb', 10, 14, 1916, 4),
    0xc7b2: ('bnez', 10, 0xc7e6, 2),
}


def decode_instruction(code, pc):
    if len(code) < 2:
        raise ValueError('truncated instruction')
    h = int.from_bytes(code[:2], 'little')
    if h & 0xe003 == 0x4001:  # C.LI: signed six-bit immediate
        rd = (h >> 7) & 31
        if rd == 0:
            raise ValueError('unsupported C.LI destination')
        imm = ((h >> 12) & 1) << 5 | (h >> 2) & 31
        return ('li', rd, signed(imm, 6), 2)
    if h & 0xe003 == 0x2001:  # RV32 C.JAL: signed CJ immediate
        imm = (((h >> 12) & 1) << 11 | ((h >> 11) & 1) << 4 |
               ((h >> 9) & 3) << 8 | ((h >> 8) & 1) << 10 |
               ((h >> 7) & 1) << 6 | ((h >> 6) & 1) << 7 |
               ((h >> 3) & 7) << 1 | ((h >> 2) & 1) << 5)
        return ('jal', 1, (pc + signed(imm, 12)) & MASK, 2)
    return decode(code, pc)


class Stop(ValueError):
    def __init__(self, message, pc, events):
        super().__init__(message)
        self.pc, self.events = pc, tuple(events)


def run(image, regs, ram, budget=5, *, guard=True):
    """Bounded model; guard=False permits mutation controls at known PCs only."""
    if (len(regs) != 32 or regs[0] != 0 or
            any(type(v) is not int or not 0 <= v <= MASK for v in regs)):
        raise ValueError('invalid registers')
    if any(type(a) is not int or not 0 <= a <= MASK or
           type(v) is not int or not 0 <= v <= 255 for a, v in ram.items()):
        raise ValueError('invalid RAM')
    pc, events = ENTRY, []
    for _ in range(budget):
        if pc not in EXPECTED:
            raise Stop('unexpected PC', pc, events)
        offset = pc - BASE
        try:
            if offset < 0:
                raise ValueError('truncated instruction')
            ins = decode_instruction(image[offset:offset + 4], pc)
        except ValueError as exc:
            raise Stop(str(exc), pc, events) from exc
        if guard and ins != EXPECTED[pc]:
            raise Stop('instruction semantic mismatch', pc, events)
        events.append(('insn', pc, ins))
        nextpc = (pc + ins[-1]) & MASK
        if ins[0] == 'li':
            regs[ins[1]] = ins[2] & MASK
            events.append(('reg', ins[1], regs[ins[1]]))
        elif ins[0] == 'jal':
            regs[ins[1]] = nextpc
            nextpc = ins[2]
            events.extend((('reg', ins[1], regs[ins[1]]), ('call', nextpc)))
        elif ins[0] == 'auipc':
            regs[ins[1]] = (pc + ins[2]) & MASK
            events.append(('reg', ins[1], regs[ins[1]]))
        elif ins[0] == 'sb':
            addr = (regs[ins[2]] + ins[3]) & MASK
            value = regs[ins[1]] & 255
            events.append(('store-attempt', addr, value))
            if addr not in ram:
                raise Stop('unmapped store', pc, events)
            ram[addr] = value
            events.append(('store', addr, value))
        else:
            taken = regs[ins[1]] != 0
            nextpc = ins[2] if taken else nextpc
            events.append(('branch', taken, nextpc))
            return nextpc, events
        pc = nextpc
    raise Stop('instruction budget exceeded', pc, events)


class ZeroCallerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = BIN.read_bytes()
        identity(cls.image)

    def test_identity_and_decoded_semantics(self):
        for altered in (self.image[:-1], self.image + b'\0',
                        bytes([self.image[0] ^ 1]) + self.image[1:]):
            with self.assertRaisesRegex(ValueError, '^BIN identity mismatch$'):
                identity(altered)
        for pc, expected in EXPECTED.items():
            with self.subTest(pc=hex(pc)):
                code = self.image[pc - BASE:pc - BASE + expected[-1]]
                self.assertEqual(decode_instruction(code, pc), expected)
        self.assertEqual(self.image[ENTRY - BASE:ENTRY - BASE + 4].hex(), '01451537')

    def test_independent_caller_disassembly(self):
        # Indexed rasm2 only; absence is reported, failures or unexpected output fail.
        tool = Path(r'C:\Users\locky\Tools\radare2\bin\rasm2.exe')
        if not tool.is_file():
            self.skipTest('indexed rasm2 unavailable; caller not independently disassembled')
        result = subprocess.run(
            [str(tool), '-a', 'riscv', '-b', '32', '-d', '-s', '0xc884',
             self.image[ENTRY - BASE:ENTRY - BASE + 4].hex()],
            capture_output=True, text=True, timeout=10, check=True)
        self.assertEqual(result.stdout.splitlines(), ['li a0, 0', 'jal 0xc7aa'])
        self.assertEqual(result.stderr.strip(), '')

    def test_shared_state_and_order(self):
        for value in (0, 1, 0x100, 0xffffff00, 0xffffffff):
            with self.subTest(incoming_a0=value):
                regs = [((i * 0x1020304) & MASK) for i in range(32)]
                regs[0], regs[10] = 0, value
                original = regs.copy()
                ram = {SLOT - 1: 0x12, SLOT: 0xa5, SLOT + 1: 0x34}
                pc, events = run(self.image, regs, ram)
                original[10], original[1], original[14] = 0, 0xc888, 0x2000b7aa
                self.assertEqual(regs, original)
                self.assertEqual(ram, {SLOT - 1: 0x12, SLOT: 0, SLOT + 1: 0x34})
                self.assertEqual(pc, 0xc7b4)
                self.assertEqual(events, [
                    ('insn', 0xc884, ('li', 10, 0, 2)), ('reg', 10, 0),
                    ('insn', 0xc886, ('jal', 1, 0xc7aa, 2)), ('reg', 1, 0xc888), ('call', 0xc7aa),
                    ('insn', 0xc7aa, ('auipc', 14, 0x1ffff000, 4)), ('reg', 14, 0x2000b7aa),
                    ('insn', 0xc7ae, ('sb', 10, 14, 1916, 4)), ('store-attempt', 0x2000bf26, 0),
                    ('store', 0x2000bf26, 0), ('insn', 0xc7b2, ('bnez', 10, 0xc7e6, 2)),
                    ('branch', False, 0xc7b4)])

    def test_signed_and_call_mutations(self):
        # Decode changed immediates, then ensure execution rejects them before effects.
        for pc, mask, decoded in (
            (0xc884, 0x1000, ('li', 10, -32, 2)),
            (0xc884, 0x0004, ('li', 10, 1, 2)),
            (0xc886, 0x1000, ('jal', 1, 0xcfaa, 2)),
            (0xc886, 0x0004, ('jal', 1, 0xc78a, 2)),
        ):
            with self.subTest(pc=hex(pc), mask=hex(mask)):
                image = bytearray(self.image)
                off = pc - BASE
                h = int.from_bytes(image[off:off + 2], 'little') ^ mask
                image[off:off + 2] = h.to_bytes(2, 'little')
                self.assertEqual(decode_instruction(image[off:off + 2], pc), decoded)
                regs, ram = [0] * 32, {SLOT: 0xa5}
                regs[10] = 0x100
                with self.assertRaises(Stop) as caught:
                    run(image, regs, ram)
                self.assertEqual((str(caught.exception), caught.exception.pc),
                                 ('instruction semantic mismatch', pc))
                self.assertEqual(regs[10], 0x100 if pc == ENTRY else 0)
                self.assertEqual(regs[1], 0)
                self.assertEqual(ram[SLOT], 0xa5)

    def test_unguarded_li_mutations(self):
        # Only the in-memory immediate changes; execute through the branch boundary.
        for mask, value, byte in ((0x1000, 0xffffffe0, 0xe0), (0x0004, 1, 1)):
            with self.subTest(mask=hex(mask)):
                image = bytearray(self.image)
                off = 0xc884 - BASE
                image[off:off + 2] = (int.from_bytes(image[off:off + 2], 'little') ^ mask).to_bytes(2, 'little')
                regs, ram = [0] * 32, {0x2000bf26: 0xa5, 0x2000bf27: 0x34}
                pc, events = run(image, regs, ram, budget=5, guard=False)
                expected_regs = [0] * 32
                expected_regs[1], expected_regs[10], expected_regs[14] = 0xc888, value, 0x2000b7aa
                self.assertEqual(regs, expected_regs)
                self.assertEqual(ram, {0x2000bf26: byte, 0x2000bf27: 0x34})
                self.assertEqual(pc, 0xc7e6)
                self.assertEqual(events[-3:], [('store', 0x2000bf26, byte),
                    ('insn', 0xc7b2, ('bnez', 10, 0xc7e6, 2)), ('branch', True, 0xc7e6)])

    def test_unguarded_jal_mutations(self):
        # Stop after the call, before fetching the mutated destination.
        for mask, target in ((0x1000, 0xcfaa), (0x0004, 0xc78a)):
            with self.subTest(mask=hex(mask)):
                image = bytearray(self.image)
                off = 0xc886 - BASE
                image[off:off + 2] = (int.from_bytes(image[off:off + 2], 'little') ^ mask).to_bytes(2, 'little')
                regs, ram = [0] * 32, {0x2000bf26: 0xa5}
                regs[10] = 0x100
                with self.assertRaises(Stop) as caught:
                    run(image, regs, ram, budget=2, guard=False)
                self.assertEqual((str(caught.exception), caught.exception.pc),
                                 ('instruction budget exceeded', target))
                expected_regs = [0] * 32
                expected_regs[1] = 0xc888
                self.assertEqual(regs, expected_regs)
                self.assertEqual(ram, {0x2000bf26: 0xa5})
                self.assertEqual(caught.exception.events, (
                    ('insn', 0xc884, ('li', 10, 0, 2)), ('reg', 10, 0),
                    ('insn', 0xc886, ('jal', 1, target, 2)),
                    ('reg', 1, 0xc888), ('call', target)))

    def test_fault_and_budget_boundaries(self):
        pcs = tuple(EXPECTED)
        for budget, pc in enumerate(pcs):
            with self.subTest(budget=budget):
                regs, ram = [0] * 32, {SLOT: 0xa5}
                regs[10] = 0x100
                with self.assertRaises(Stop) as caught:
                    run(self.image, regs, ram, budget)
                self.assertEqual((str(caught.exception), caught.exception.pc),
                                 ('instruction budget exceeded', pc))
                self.assertEqual(regs[10], 0x100 if budget == 0 else 0)
                self.assertEqual(regs[1], 0xc888 if budget >= 2 else 0)
                self.assertEqual(regs[14], 0x2000b7aa if budget >= 3 else 0)
                self.assertEqual(ram[SLOT], 0 if budget >= 4 else 0xa5)
        regs, ram = [0] * 32, {SLOT - 1: 0x12}
        with self.assertRaises(Stop) as caught:
            run(self.image, regs, ram)
        self.assertEqual((str(caught.exception), caught.exception.pc), ('unmapped store', 0xc7ae))
        self.assertEqual(caught.exception.events[-1], ('store-attempt', SLOT, 0))
        self.assertEqual(ram, {SLOT - 1: 0x12})
        self.assertEqual((regs[10], regs[1], regs[14]), (0, 0xc888, 0x2000b7aa))
        # Truncating the high-address caller cannot reach the lower writer.
        for pc in (0xc884, 0xc886):
            for remaining in (0, 1):
                with self.subTest(pc=hex(pc), remaining=remaining):
                    with self.assertRaises(Stop) as caught:
                        run(self.image[:pc - BASE + remaining], [0] * 32, {SLOT: 1})
                    self.assertEqual((str(caught.exception), caught.exception.pc),
                                     ('truncated instruction', pc))


if __name__ == '__main__':
    unittest.main()
