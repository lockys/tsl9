"""Differential execution of the linked ELF continuation after a synthetic return."""
import random
import unittest
from pathlib import Path

import after_167a6 as model
import existing_link_probe as link
import test_existing_execution as existing
import test_getter_composition as ref
import test_projection as projection

M = 0xffffffff


def continuation(code, registers, memory):
    """Fetch and step the RV32/RVC subset from ELF, stopping before c.jr ra."""
    r, m, events, pcs = list(registers), dict(memory), [], []
    pc = 0xabac
    for _ in range(32):
        pcs.append(pc)
        h = code[pc] | code[pc + 1] << 8
        width = 4 if h & 3 == 3 else 2
        w = h if width == 2 else h | code[pc+2] << 16 | code[pc+3] << 24
        if pc == 0xabbe:
            if width != 2 or w != 0x8082:
                raise ValueError('invalid ret instruction at 0xabbe')
            return dict(registers=r, memory=m, events=events, pcs=pcs,
                        pc=pc, boundary='indirect', target=r[1] & ~1)
        here = pc
        pc = (pc + width) & M
        rd = (w >> 7) & 31
        if width == 4 and w & 127 == 0x17:
            r[rd] = (here + (w & 0xfffff000)) & M
        elif width == 4 and w & 0x707f == 0x23:
            base, src = (w >> 15) & 31, (w >> 20) & 31
            imm = existing.signed(((w >> 25) << 5) | ((w >> 7) & 31), 12)
            addr = (r[base] + imm) & M
            m[addr] = r[src] & 255
            events.append(('write', addr, 1, m[addr]))
        elif width == 2 and w & 0xe003 == 0x4001 and rd:
            r[rd] = existing.signed(((w >> 12) & 1) << 5 | ((w >> 2) & 31), 6) & M
        elif width == 2 and w & 0xe003 == 0x4002 and rd:
            off = ((w >> 12) & 1) << 5 | ((w >> 4) & 7) << 2 | ((w >> 2) & 3) << 6
            addr = (r[2] + off) & M
            r[rd] = sum(m[(addr+i) & M] << (8*i) for i in range(4))
            events.append(('read', addr, 4, r[rd]))
        elif width == 2 and w & 0xe003 == 0x0001 and rd:
            imm = existing.signed(((w >> 12) & 1) << 5 | ((w >> 2) & 31), 6)
            r[rd] = (r[rd] + imm) & M
        else:
            raise ValueError('unsupported instruction at %#x' % here)
        r[0] = 0
    raise ValueError('instruction budget')


class ExistingReturnExecution(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Reuse the real-source C/C++ link and actual ELF section extraction.
        existing.ExistingExecution.setUpClass()
        cls.codes = existing.ExistingExecution.codes
        cls.tmp = existing.ExistingExecution.tmp
        cls.model_code = model.decode(model.BIN.read_bytes())

    @classmethod
    def tearDownClass(cls):
        existing.ExistingExecution.tearDownClass()

    def case(self, code, sp, low):
        rng = random.Random(sp ^ low ^ 0x167a6)
        regs = [rng.getrandbits(32) for _ in range(32)]
        regs[0] = 0; regs[2] = 0x1000; regs[10] = 1
        mem = {ref.A: 2, ref.G: 1, 0xdead: 0x42}
        boundary_regs, boundary_mem, boundary, prefix = existing.execute(code, regs, mem)
        self.assertEqual(boundary, [0xaba8, 0x167a6, 1])
        # JAL executes at the boundary; the unknown callee is NOT executed.
        injected = list(boundary_regs); injected[1] = 0xabac
        changes = {1: 0xfeedface, 2: sp, 8: 0x12345600 | low, 9: 0xfedcba98,
                   10: 0x11223344, 31: 0xabcdef01}
        writes = {(sp+i) & M: rng.randrange(256) for i in range(4, 16)}
        writes[(sp+12) & M] = (writes[(sp+12) & M] & 0xfe) | (low & 1)
        def callback(r, m):
            self.assertEqual(r, injected)
            self.assertEqual(m, boundary_mem)
            for k, v in changes.items(): r[k] = v
            m.update(writes)
            return 0xabac
        expected = model.run(self.model_code, boundary_mem, boundary_regs, callback)
        actual_regs = injected.copy()
        for k, v in changes.items(): actual_regs[k] = v
        actual_mem = boundary_mem.copy(); actual_mem.update(writes)
        actual = continuation(code, actual_regs, actual_mem)
        actual['events'] = [('call', 0xaba8, 0x167a6, 0xabac), ('return', 0xabac)] + actual['events']
        actual['pcs'] = [0xaba8] + actual['pcs']
        for dll in existing.ExistingExecution.dlls.values():
            self.assertEqual((boundary_regs, boundary_mem, boundary, prefix),
                             projection.execute(dll, regs, mem))
        return actual, expected

    def test_real_elf_return(self):
        for mode, code in self.codes.items():
            for sp in [0, 1, 0xfffffff4, 0xfffffff8, 0xffffffff, 0x1000] + [(ref.A-i) & M for i in range(4, 16)]:
                for low in (0x22, 0x23):
                    with self.subTest(mode=mode, sp=hex(sp), low=low):
                        actual, expected = self.case(code, sp, low)
                        self.assertEqual(actual, expected)
                        self.assertEqual(actual['pcs'], [0xaba8, 0xabac, 0xabb0, 0xabb4, 0xabb6, 0xabb8, 0xabba, 0xabbc, 0xabbe])
                        self.assertEqual([e[0] for e in actual['events']], ['call', 'return', 'write', 'read', 'read', 'read'])
                        self.assertEqual(actual['target'], actual['registers'][1] & ~1)

    def test_elf_mutations_rejected(self):
        for mode, code in self.codes.items():
            path = Path(self.tmp.name) / (mode + '.elf')
            elf = link.ELF(path)
            for address, bit, reason in ((0xabb4, 0x04, 'changed a0'), (0xabbe, 0x04, 'invalid ret')):
                with self.subTest(mode=mode, address=hex(address)):
                    sec = next(s for s in elf.sections if s['address'] <= address < s['address'] + s['size'])
                    raw = bytearray(path.read_bytes())
                    raw[sec['offset'] + address - sec['address']] ^= bit
                    patched = Path(self.tmp.name) / ('%s-%x.elf' % (mode, address))
                    patched.write_bytes(raw)
                    changed = link.ELF(patched)
                    mutant = dict(code)
                    for i in range(len(link.NAMES)):
                        region = changed.byname['.region%d' % i]
                        mutant.update({region['address']+j:b for j,b in enumerate(changed.data(region))})
                    good, expected = self.case(code, 0x1000, 0x23)
                    self.assertEqual(good, expected)
                    if reason == 'invalid ret':
                        with self.assertRaisesRegex(ValueError, 'invalid ret instruction at 0xabbe'):
                            self.case(mutant, 0x1000, 0x23)
                    else:
                        actual, expected = self.case(mutant, 0x1000, 0x23)
                        self.assertNotEqual(actual['registers'][10], expected['registers'][10], reason)
                        self.assertNotEqual(actual, expected, reason)


if __name__ == '__main__':
    unittest.main()
