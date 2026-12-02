#!/usr/bin/env python3
"""Bounded offline instruction semantics; not an integration or C ABI proof."""
import importlib.util
import json
import struct
import tempfile
import unittest
from pathlib import Path
from types import MappingProxyType

HERE = Path(__file__).resolve().parent
s = importlib.util.spec_from_file_location('offline_probe', HERE / 'probe.py')
p = importlib.util.module_from_spec(s)
s.loader.exec_module(p)
MASK = 0xffffffff

class Fault(Exception):
    def __init__(self, reason, pc, regs, reads):
        super().__init__(reason)
        self.pc = pc
        self.regs = tuple(regs)
        self.reads = tuple(reads)

def validate_elf(e):
    """Validate executable leaf and, when present, its PT_LOAD mapping."""
    def need(ok, msg):
        if not ok: raise ValueError(msg)
    sec = e.section('.leaf')
    need(e.header[0] == 2 and e.header[3] == p.PC, 'type/entry')
    need(sec['type'] == 1 and sec['flags'] & 6 == 6 and sec['address'] == p.PC and sec['size'] > 0, 'section')
    syms = [x for x in e.symbols if x['name'] == p.NAME and x['value'] == p.PC and x['section'] == sec['index'] and x['size'] == sec['size'] and x['info'] & 15 == 2]
    need(len(syms) == 1 and not any(x['name'] and x['section'] == 0 for x in e.symbols), 'symbol')
    loads = [ph for ph in e.program_headers if ph[0] == 1]
    matches = []
    for _, off, va, pa, filesz, memsz, flags, align in loads:
        need(filesz <= memsz and off + filesz <= len(e.raw) and va + memsz <= 0x100000000, 'segment extent')
        need(align in (0, 1) or (align & (align - 1) == 0 and (va - off) % align == 0), 'segment alignment')
        # Ignore physical address: execution is in the virtual address space.
        if va <= sec['address'] and sec['address'] + sec['size'] <= va + filesz:
            need(flags & 1 and sec['offset'] == off + sec['address'] - va, 'segment mapping')
            matches.append((va, va + memsz))
    if loads:
        need(len(matches) == 1, 'missing/ambiguous executable mapping')
    for r in e.relocations:
        need(r['section'] != sec['index'], 'leaf relocation')
        if loads:
            need(not any(start <= r['offset'] < end for start, end in matches), 'segment relocation')
    return 'load-mapped' if loads else 'section-only'

def execute(code, initial, memory, fail=False):
    """Only AUIPC, LUI, LB/LBU and C.JR ra; fail closed otherwise."""
    regs = list(initial); regs[0] = 0
    reads = []; pc = p.PC
    def fault(reason):
        raise Fault(reason, pc, regs, reads)
    for _ in range(8):
        off = pc - p.PC
        if off < 0 or off + 2 > len(code):
            fault('fetch outside leaf')
        half = int.from_bytes(code[off:off+2], 'little')
        if half & 3 != 3:
            if half != 0x8082:
                fault('unsupported compressed instruction')
            return regs, reads, (regs[1] & ~1), off + 2
        if off + 4 > len(code):
            fault('truncated instruction')
        w = int.from_bytes(code[off:off+4], 'little')
        op = w & 127; rd = (w >> 7) & 31
        if op in (0x17, 0x37):
            value = ((w & 0xfffff000) + (pc if op == 0x17 else 0)) & MASK
        elif op == 3 and (w >> 12) & 7 in (0, 4):
            rs = (w >> 15) & 31; imm = w >> 20
            imm -= 4096 if imm & 2048 else 0
            address = (regs[rs] + imm) & MASK
            reads.append((address, 1))
            if fail or address not in memory:
                fault(('read', address, 1, tuple(reads)))
            value = memory[address]
            if (w >> 12) & 7 == 0 and value & 0x80:
                value |= 0xffffff00
        else:
            fault('unsupported instruction')
        if rd:
            regs[rd] = value
        pc += 4
    fault('instruction budget')

class Semantics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = {name: (p.ROOT / name).read_bytes() for name in (p.BIN, p.SPEC, p.READER)}
        for name, raw in data.items():
            if p.sha(raw) != p.PINS[name]:
                raise RuntimeError('identity mismatch: ' + name)
        spec = json.loads(data[p.SPEC])
        for tool in (p.CLANG, p.LD):
            if p.sha(tool.read_bytes()) != spec['tools'][tool.name]:
                raise RuntimeError('tool identity mismatch')
        ns = {'__name__': 'reader'}
        exec(compile(data[p.READER], p.READER, 'exec'), ns)
        cls.ELF = ns['ELF']
        cls.original = data[p.BIN][p.PC-0x8000:p.PC-0x8000+10]
        if cls.original != p.REF:
            raise RuntimeError('original slice mismatch')
        cls.tmp = tempfile.TemporaryDirectory(prefix='c35a-semantics-')
        d = Path(cls.tmp.name); cls.cases = {}
        for lang in ('c', 'cpp'):
            p.verify_stdint(p.CLANG, spec['flags'][lang], spec['stdint_sha256'], d)
            for form in ('volatile_scalar', 'scalar'):
                decl, expr = p.FORMS[form]
                source = ('#include <stdint.h>\n#ifdef __cplusplus\nextern "C" {\n#endif\n' + decl +
                    '\n__attribute__((section(".leaf"),used,noinline,aligned(2))) unsigned char ' + p.NAME +
                    '(void) { return ' + expr + '; }\n#ifdef __cplusplus\n}\n#endif\n')
                src = d / 'leaf.c'; src.write_text(source, encoding='ascii')
                obj = d / 'leaf.o'; elf = d / 'leaf.elf'; ld = d / 'layout.ld'
                ld.write_text('ENTRY('+p.NAME+')\nflag = 0x2000bf12;\nSECTIONS { .leaf 0xc35a : { KEEP(*(.leaf)) } }\n', encoding='ascii')
                for cmd in ([p.CLANG, *spec['flags'][lang], '-c', src, '-o', obj],
                            [p.LD, '--no-relax', '-T', ld, '-o', elf, obj]):
                    result = p.run(cmd, d)
                    if result['rc'] != 0:
                        raise RuntimeError('compile/link failed')
                raw = elf.read_bytes(); e = cls.ELF(raw); sec = e.section('.leaf')
                validate_elf(e)
                cls.cases[lang, form] = (raw, sec['offset'], e.data(sec))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def check_case(self, code, byte, a0, seed, fail=False):
        initial = [((i * 0x1020304) ^ seed) & MASK for i in range(32)]
        initial[0] = 0; initial[1] = 0xf0000001; initial[2] = 0x80001000; initial[10] = a0
        memory = {p.ADDR: byte, p.ADDR-1: seed & 255, p.ADDR+1: (seed >> 8) & 255,
                  0xfffffff0: seed & 255, 0x80000000: (seed >> 16) & 255}
        before = memory.copy()
        memory = MappingProxyType(memory)
        if fail:
            with self.assertRaises(Fault) as ctx:
                execute(code, initial, memory, True)
            fault = ctx.exception
            self.assertEqual(fault.args[0], ('read', p.ADDR, 1, ((p.ADDR, 1),)))
            self.assertEqual(fault.pc, p.PC + 4)
            expected = initial.copy()
            expected[10] = 0x2000c35a if code == self.original else 0x2000c000
            self.assertEqual(fault.regs, tuple(expected))
            self.assertEqual(fault.reads, ((p.ADDR, 1),))
        else:
            regs, reads, dest, end = execute(code, initial, memory)
            self.assertEqual(regs[10], byte)  # independent zero-extension oracle
            self.assertEqual(reads, [(p.ADDR, 1)])
            self.assertEqual(dest, 0xf0000000)
            self.assertEqual(end, len(code))
            self.assertEqual(regs[1], initial[1]); self.assertEqual(regs[2], initial[2])
            self.assertEqual([regs[i] for i in range(32) if i not in (0, 10)],
                             [initial[i] for i in range(32) if i not in (0, 10)])
        self.assertEqual(memory, before)

    def test_all_bytes_and_contexts(self):
        codes = [self.original] + [v[2] for v in self.cases.values()]
        for code in codes:
            for byte in range(256):
                for a0, seed in ((0, 0), (0xffffffff, 0xdeadbeef), (0x80000000, 0x87654321)):
                    with self.subTest(code=code.hex(), byte=byte, a0=a0):
                        self.check_case(code, byte, a0, seed)
            self.check_case(code, 0x80, 0xabcdef01, 0xfedcba98, True)
        for _, _, code in self.cases.values():
            self.assertNotEqual(code, self.original)

    def test_mutated_real_elf_rejected(self):
        for raw, offset, code in self.cases.values():
            # Execute a real ELF's LBU -> LB mutation, then reject its wrong result.
            changed = bytearray(raw); changed[offset + 5] ^= 0x40
            e = self.ELF(bytes(changed)); validate_elf(e); mutated = e.data('.leaf')
            regs = [0] * 32; regs[1] = 0x1234
            result, reads, dest, end = execute(mutated, regs, {p.ADDR: 0x80})
            self.assertEqual((result[10], reads, dest, end), (0xffffff80, [(p.ADDR, 1)], 0x1234, len(mutated)))
            with self.assertRaises(AssertionError):
                self.check_case(mutated, 0x80, 0xffffffff, 0xdeadbeef)
            for index, mask in ((2, 0x10), (8, 1)):
                changed = bytearray(raw); changed[offset + index] ^= mask
                mutated = self.ELF(bytes(changed)).data('.leaf')
                self.assertNotEqual(mutated, code)
                with self.assertRaises((AssertionError, Fault)):
                    self.check_case(mutated, 0x80, 0xffffffff, 0xdeadbeef)

    def test_elf_validation_controls(self):
        for raw, _, _ in self.cases.values():
            e = self.ELF(raw)
            sec = e.section('.leaf')
            mode = validate_elf(e)
            self.assertIn(mode, ('load-mapped', 'section-only'))
            for offset, fmt, value in ((16, '<H', 1), (24, '<I', p.PC + 2)):
                b = bytearray(raw); struct.pack_into(fmt, b, offset, value)
                with self.assertRaises(ValueError): validate_elf(self.ELF(bytes(b)))
            b = bytearray(raw)
            shoff = struct.unpack_from('<I', raw, 32)[0]
            struct.pack_into('<I', b, shoff + sec['index'] * 40 + 8, 2)  # remove EXEC
            with self.assertRaises(ValueError): validate_elf(self.ELF(bytes(b)))
            e.relocations.append({'section': sec['index'], 'offset': p.PC, 'type': 1, 'symbol': 0, 'addend': 0})
            with self.assertRaises(ValueError): validate_elf(e)
            loads = [(i, ph) for i, ph in enumerate(self.ELF(raw).program_headers) if ph[0] == 1]
            if loads:
                phoff = struct.unpack_from('<I', raw, 28)[0]
                covering = [(i, ph) for i, ph in loads if ph[2] <= p.PC < ph[2] + ph[4]]
                self.assertEqual(len(covering), 1)
                i, ph = covering[0]
                b = bytearray(raw); struct.pack_into('<I', b, phoff + i * 32 + 24, ph[6] & ~1)
                with self.assertRaises(ValueError): validate_elf(self.ELF(bytes(b)))
                b = bytearray(raw); struct.pack_into('<I', b, phoff + i * 32 + 4, ph[1] + 1)
                with self.assertRaises(ValueError): validate_elf(self.ELF(bytes(b)))
                e = self.ELF(raw)
                e.relocations.append({'section': 0, 'offset': p.PC, 'type': 1, 'symbol': 0, 'addend': 0})
                with self.assertRaises(ValueError): validate_elf(e)
                b = bytearray(raw)
                for i, _ in loads: struct.pack_into('<I', b, phoff + i * 32, 0)
                self.assertEqual(validate_elf(self.ELF(bytes(b))), 'section-only')

    def test_boundary_and_memory_fault(self):
        regs = [0] * 32; regs[1] = 0x1235
        for code in (self.original, *(v[2] for v in self.cases.values())):
            with self.assertRaises(Fault): execute(code[:-1], regs, {p.ADDR: 3})
            with self.assertRaises(Fault) as ctx: execute(code, regs, {})
            self.assertEqual(ctx.exception.args[0], ('read', p.ADDR, 1, ((p.ADDR, 1),)))
            result = execute(code + b'\x00\x00', regs, {p.ADDR: 3})
            self.assertEqual(result[2:], (0x1234, len(code)))

    def test_access_and_prototype_limits(self):
        for lang in ('c', 'cpp'):
            self.assertEqual(self.cases[lang, 'scalar'][2], self.cases[lang, 'volatile_scalar'][2])
        # A direct return is not a license to declare the old void/noreturn port as a getter.
        owner = (p.ROOT / p.SRC).read_bytes()
        self.assertEqual(p.sha(owner), p.PINS[p.SRC])
        self.assertIn(b'noreturn', owner)
        self.assertIn(p.NAME.encode(), owner)
        spec = json.loads((p.ROOT / p.SPEC).read_bytes())
        d = Path(self.tmp.name)
        for lang in ('c', 'cpp'):
            src = d / 'limit.c'; obj = d / 'limit.o'
            src.write_text('void f(void); unsigned char f(void) { return 0; }\n', encoding='ascii')
            self.assertNotEqual(p.run([p.CLANG, *spec['flags'][lang], '-c', src, '-o', obj], d)['rc'], 0)
            generated = []
            for qualifier in ('volatile ', ''):
                src.write_text('#ifdef __cplusplus\nextern "C" {\n#endif\nextern '+qualifier+'unsigned char flag;\nunsigned int f(void) { return flag + flag; }\n#ifdef __cplusplus\n}\n#endif\n', encoding='ascii')
                self.assertEqual(p.run([p.CLANG, *spec['flags'][lang], '-c', src, '-o', obj], d)['rc'], 0)
                generated.append(self.ELF(obj.read_bytes()).data('.text.f'))
            self.assertNotEqual(*generated)

if __name__ == '__main__':
    unittest.main()
