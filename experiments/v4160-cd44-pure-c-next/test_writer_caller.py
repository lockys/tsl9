"""Offline RV32 slice: synthetic caller context through the writer branch.

Addresses use the assumed linear BIN base. No branch destination is executed;
synthetic RAM, including stack aliases, is not a claim about device state.
Word-store atomicity on mapping faults is synthetic, not hardware evidence.
The ledger shares instruction identities with the interpreter; no independent
decoder validates the hard-coded effects against the instruction encodings.
"""
import unittest

from test_writer import BASE, BIN, MASK, SLOT, identity, signed, window, decode

CLEAR = 0x2000bf29
OPS = {
    0xcc8c: '0111', 0xcc8e: '22cc', 0xcc90: '2ec6', 0xcc92: '06ce',
    0xcc94: '2a84', 0xcc96: '97f7ff1f', 0xcc9a: 'a3890728',
    0xcc9e: 'eff0dfb0', 0xc7aa: '17f7ff1f', 0xc7ae: '230ea776',
    0xc7b2: '15e9',
}


class Stop(ValueError):
    """Execution stop with the faulting/next PC and ordered event trace."""
    def __init__(self, message, pc, events):
        super().__init__(message)
        self.pc = pc
        self.events = tuple(events)


def run(image, regs, ram, budget=11, start=0xcc8c):
    """Mutate caller-provided registers and byte RAM, in instruction order."""
    if (len(regs) != 32 or regs[0] != 0 or
            any(type(v) is not int or not 0 <= v <= MASK for v in regs)):
        raise ValueError('invalid registers')
    if any(type(a) is not int or not 0 <= a <= MASK or
           type(v) is not int or not 0 <= v <= 255 for a, v in ram.items()):
        raise ValueError('invalid RAM')
    pc, events = start, []
    for _ in range(budget):
        if pc not in OPS:
            raise Stop('unexpected PC', pc, events)
        off = pc - BASE
        if off < 0 or off + 2 > len(image):
            raise Stop('truncated instruction', pc, events)
        size = 4 if image[off] & 3 == 3 else 2
        code = bytes(image[off:off + size])
        if len(code) != size:
            raise Stop('truncated instruction', pc, events)
        if code.hex() != OPS[pc]:
            raise Stop('instruction mismatch at %#x' % pc, pc, events)
        events.append(('insn', pc, code.hex()))
        nextpc = (pc + size) & MASK
        if pc == 0xcc8c:
            regs[2] = (regs[2] - 32) & MASK
            events.append(('reg', 2, regs[2]))
        elif pc in (0xcc8e, 0xcc90, 0xcc92):
            source, displacement = {0xcc8e: (8, 24), 0xcc90: (11, 12),
                                    0xcc92: (1, 28)}[pc]
            addr = (regs[2] + displacement) & MASK
            addresses = [(addr + i) & MASK for i in range(4)]
            events.append(('store-attempt', addr, 4, regs[source]))
            if any(a not in ram for a in addresses):
                raise Stop('unmapped store at %#x' % pc, pc, events)
            for i, a in enumerate(addresses):
                ram[a] = (regs[source] >> (8 * i)) & 255
            events.append(('store', addr, 4, regs[source]))
        elif pc == 0xcc94:
            regs[8] = regs[10]
            events.append(('reg', 8, regs[8]))
        elif pc in (0xcc96, 0xc7aa):
            ins = decode(code, pc)
            regs[ins[1]] = (pc + ins[2]) & MASK
            events.append(('reg', ins[1], regs[ins[1]]))
        elif pc in (0xcc9a, 0xc7ae):
            ins = decode(code, pc)
            addr = (regs[ins[2]] + ins[3]) & MASK
            value = regs[ins[1]] & 255
            events.append(('store-attempt', addr, 1, value))
            if addr not in ram:
                raise Stop('unmapped store at %#x' % pc, pc, events)
            ram[addr] = value
            events.append(('store', addr, 1, value))
        elif pc == 0xcc9e:
            w = int.from_bytes(code, 'little')
            imm = ((w >> 31) << 20 | ((w >> 12) & 255) << 12 |
                   ((w >> 20) & 1) << 11 | ((w >> 21) & 1023) << 1)
            regs[(w >> 7) & 31] = nextpc
            nextpc = (pc + signed(imm, 21)) & MASK
            events.append(('reg', 1, regs[1]))
            events.append(('call', nextpc))
        else:
            ins = decode(code, pc)
            taken = regs[ins[1]] != 0
            nextpc = ins[2] if taken else nextpc
            events.append(('branch', taken, nextpc))
            return nextpc, events
        pc = nextpc
    raise Stop('instruction budget exceeded', pc, events)


def expected(regs, ram, stop_before=None, start=0xcc8c):
    """Effect ledger independent of execution, but sharing pinned OPS identities."""
    r, mem, trace = regs.copy(), ram.copy(), []
    sp, value = (r[2] - 32) & MASK, r[10]
    class LedgerStop(Exception):
        pass
    def ins(pc):
        if pc == stop_before:
            raise LedgerStop
        trace.append(('insn', pc, OPS[pc]))
    def store(addr, width, v):
        trace.append(('store-attempt', addr, width, v))
        addresses = [(addr + i) & MASK for i in range(width)]
        if any(a not in mem for a in addresses):
            raise LedgerStop
        trace.append(('store', addr, width, v))
        for i, a in enumerate(addresses):
            mem[a] = (v >> (8 * i)) & 255
    try:
        if start == 0xcc8c:
            ins(0xcc8c); r[2] = sp; trace.append(('reg', 2, sp))
            for pc, offset, reg in ((0xcc8e, 24, 8), (0xcc90, 12, 11), (0xcc92, 28, 1)):
                ins(pc); store((sp + offset) & MASK, 4, r[reg])
            ins(0xcc94); r[8] = value; trace.append(('reg', 8, value))
            ins(0xcc96); r[15] = 0x2000bc96; trace.append(('reg', 15, r[15]))
            ins(0xcc9a); store(CLEAR, 1, 0)
            ins(0xcc9e); r[1] = 0xcca2; trace.extend([('reg', 1, r[1]), ('call', 0xc7aa)])
        ins(0xc7aa); r[14] = 0x2000b7aa; trace.append(('reg', 14, r[14]))
        ins(0xc7ae); store(SLOT, 1, value & 255)
        dest = 0xc7e6 if value else 0xc7b4
        ins(0xc7b2); trace.append(('branch', value != 0, dest))
        return dest, trace, r, mem
    except LedgerStop:
        return None, trace, r, mem


def context(sp, value, seed):
    regs = [((i * 0x1020304) ^ seed) & MASK for i in range(32)]
    regs[0], regs[2], regs[10] = 0, sp, value
    mem = {((sp - 32 + i) & MASK): (i * 13 + 0x47) & 255 for i in range(32)}
    mem.update({SLOT: 0xa5, CLEAR: 0x5a, SLOT - 1: 0x37, CLEAR + 1: 0x91})
    return regs, mem


class WriterCallerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = BIN.read_bytes()
        identity(cls.image)
        cls.assertions = tuple((pc, bytes.fromhex(op)) for pc, op in OPS.items())

    def test_windows_and_pin(self):
        for pc, code in self.assertions:
            self.assertEqual(window(self.image, pc, len(code)), code)
        with self.assertRaisesRegex(ValueError, '^BIN identity mismatch$'):
            identity(self.image[:-1])

    def test_full_trace_and_aliases(self):
        # Include wraparound, stack aliases with the writer and clear bytes,
        # and varied incoming register values, without asserting alignment validity.
        for value in (0, 1, 0xff, 0x100, 0xffffffff):
            for sp in (0, 0xffffffff, 0x20002000, SLOT + 8, CLEAR + 4):
                for seed in (0, 0xffffffff):
                    with self.subTest(value=value, sp=sp, seed=seed):
                        r, mem = context(sp, value, seed)
                        dest, trace, want_r, want_mem = expected(r, mem)
                        actual, events = run(self.image, r, mem)
                        self.assertEqual((actual, events, r, mem), (dest, trace, want_r, want_mem))

    def check_stop(self, image, r, mem, pc, message, *, budget=11, start=0xcc8c,
                   fault=False):
        _, trace, want_r, want_mem = expected(r, mem, None if fault else pc, start)
        with self.assertRaises(Stop) as caught:
            run(image, r, mem, budget=budget, start=start)
        self.assertEqual(str(caught.exception), message)
        self.assertEqual(caught.exception.pc, pc)
        self.assertEqual(caught.exception.events, tuple(trace))
        self.assertEqual((r, mem), (want_r, want_mem))
        if fault:
            self.assertEqual(trace[-1][0], 'store-attempt')

    def test_single_bit_mutations_all_instruction_bytes(self):
        # Exactly one flipped bit at a time, not arbitrary multi-bit mutations.
        for pc, code in self.assertions:
            for byte in range(len(code)):
                for bit in range(8):
                    with self.subTest(pc=hex(pc), byte=byte, bit=bit):
                        image = bytearray(self.image)
                        image[pc - BASE + byte] ^= 1 << bit
                        r, mem = context(0x20002000, 1, 0)
                        self.check_stop(image, r, mem, pc,
                                        'instruction mismatch at %#x' % pc)

    def test_truncated_instruction_prefixes(self):
        # Caller entry cannot reach lower-address writer through a truncated image.
        # Enter the writer explicitly for its three truncation boundaries instead.
        for pc, code in self.assertions:
            start = 0xc7aa if pc < 0xcc8c else 0xcc8c
            for remaining in range(len(code)):
                with self.subTest(pc=hex(pc), remaining=remaining):
                    r, mem = context(0x20002000, 1, 0)
                    self.check_stop(self.image[:pc - BASE + remaining], r, mem,
                                    pc, 'truncated instruction', start=start)

    def test_synthetic_mapping_faults_and_budget(self):
        # All four missing bytes of each word, including a word that wraps 2^32.
        for sp in (0x20002000, 7):
            for pc, offset in ((0xcc8e, 24), (0xcc90, 12), (0xcc92, 28)):
                addr = (sp - 32 + offset) & MASK
                for missing in range(4):
                    with self.subTest(sp=hex(sp), pc=hex(pc), missing=missing):
                        r, mem = context(sp, 0x100, 0x12345678)
                        del mem[(addr + missing) & MASK]
                        self.check_stop(self.image, r, mem, pc,
                                        'unmapped store at %#x' % pc, fault=True)
        for addr, pc, sp in ((CLEAR, 0xcc9a, 0x20002000),
                             (SLOT, 0xc7ae, 0x20002000),
                             (SLOT, 0xc7ae, CLEAR + 8)):
            with self.subTest(pc=hex(pc), sp=hex(sp)):
                r, mem = context(sp, 0x100, 0x12345678)
                del mem[addr]
                self.check_stop(self.image, r, mem, pc,
                                'unmapped store at %#x' % pc, fault=True)
                if sp == CLEAR + 8:
                    # Earlier stack store touched CLEAR, then the clear overwrote it.
                    self.assertEqual(mem[CLEAR], 0)
                    self.assertNotEqual(mem[CLEAR + 1], 0x91)
        for budget, pc in enumerate(OPS):
            with self.subTest(budget=budget):
                r, mem = context(0x20002000, 0, 0)
                self.check_stop(self.image, r, mem, pc,
                                'instruction budget exceeded', budget=budget)
        r, mem = context(0x20002000, 0, 0)
        r[0] = 1
        with self.assertRaisesRegex(ValueError, '^invalid registers$'):
            run(self.image, r, mem)


if __name__ == '__main__':
    unittest.main()
