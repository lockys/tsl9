#!/usr/bin/env python3
"""Real BIN and fresh linked-ELF caller replay with independent expectations."""
import importlib.util
import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module

p = load('probe', HERE / 'probe.py')
s = load('semantics', HERE / 'test_semantics.py')
m = load('projection', HERE / 'caller_projection.py')

class CallerProjection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = {}
        for path in (p.BIN, p.READER, p.SPEC):
            data[path] = (p.ROOT / path).read_bytes()
            if p.sha(data[path]) != p.PINS[path]: raise RuntimeError('identity: ' + path)
        spec = json.loads(data[p.SPEC]); ns = {'__name__': 'reader'}
        exec(compile(data[p.READER], p.READER, 'exec'), ns); cls.ELF = ns['ELF']
        for tool in (p.CLANG, p.LD):
            if p.sha(tool.read_bytes()) != spec['tools'][tool.name]: raise RuntimeError('tool identity')
        binary = data[p.BIN]
        cls.caller = binary[m.START-0x8000:m.STOP-0x8000]
        if cls.caller.hex() != 'ef807fed834761021a055d8d2303a102': raise RuntimeError('caller bytes')
        original = binary[p.PC-0x8000:p.PC-0x8000+10]
        if original != p.REF: raise RuntimeError('leaf bytes')
        cls.leaves = [('BIN', original, None)]
        cls.elf_reports = []
        cls.tmp = tempfile.TemporaryDirectory(prefix='caller-projection-'); d = Path(cls.tmp.name)
        for lang in ('c', 'cpp'):
            p.verify_stdint(p.CLANG, spec['flags'][lang], spec['stdint_sha256'], d)
            source = ('#ifdef __cplusplus\nextern "C" {\n#endif\n'
                'extern volatile unsigned char flag;\n'
                '__attribute__((section(".leaf"),used,noinline,aligned(2))) unsigned char '
                + p.NAME + '(void) { return flag; }\n#ifdef __cplusplus\n}\n#endif\n')
            src, obj, elf, script = (d/'leaf.c', d/'leaf.o', d/'leaf.elf', d/'layout.ld')
            src.write_text(source, encoding='ascii')
            script.write_text('ENTRY('+p.NAME+')\nflag = 0x2000bf12;\nSECTIONS { .leaf 0xc35a : { KEEP(*(.leaf)) } }\n', encoding='ascii')
            for cmd in ([p.CLANG,*spec['flags'][lang],'-c',src,'-o',obj],
                        [p.LD,'--no-relax','-T',script,'-o',elf,obj]):
                if p.run(cmd, d)['rc']: raise RuntimeError(lang+' compile/link failed')
            raw = elf.read_bytes(); e = cls.ELF(raw)
            cls.record_elf(lang + '/fresh', e)
            sec = e.section('.leaf'); code = e.data(sec)
            if p.target(code) != p.ADDR: raise RuntimeError('linked address')
            cls.leaves.append((lang, code, (raw, sec['offset'])))

    @classmethod
    def record_elf(cls, label, elf):
        mode = s.validate_elf(elf)
        cls.elf_reports.append((label, p.sha(elf.raw), mode))
        print('ELF-VALIDATION {} sha256={} mode={}'.format(label, p.sha(elf.raw), mode), file=sys.stderr)
        return mode

    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()

    def test_elf_mapping_classification(self):
        for name, _, artifact in self.leaves[1:]:
            raw, _ = artifact; e = self.ELF(raw)
            recorded = [r for r in self.elf_reports if r[0] == name + '/fresh']
            self.assertEqual(len(recorded), 1)
            loads = [(i, ph) for i, ph in enumerate(e.program_headers) if ph[0] == 1]
            self.assertEqual(recorded[0][2], 'load-mapped' if loads else 'section-only')
            if loads:
                # In-memory classification control, not a linked artifact or replay input.
                phoff = struct.unpack_from('<I', raw, 28)[0]
                changed = bytearray(raw)
                for index, _ in loads:
                    struct.pack_into('<I', changed, phoff + 32 * index, 0)
                self.assertEqual(self.record_elf(name + '/no-load-control', self.ELF(bytes(changed))), 'section-only')
                covering = [(i, ph) for i, ph in loads if ph[2] <= p.PC and p.PC + len(e.data('.leaf')) <= ph[2] + ph[4]]
                self.assertEqual(len(covering), 1)
                index, ph = covering[0]; changed = bytearray(raw)
                struct.pack_into('<I', changed, phoff + 32 * index + 24, ph[6] & ~1)
                with self.assertRaises(ValueError): s.validate_elf(self.ELF(bytes(changed)))

    def inputs(self, byte, alias):
        regs = [((i * 0x1020304) ^ 0xa5a5a5a5) & m.MASK for i in range(32)]
        regs[0] = 0; regs[2] = p.ADDR-38 if alias else 0x80001000
        stack = (regs[2]+38) & m.MASK
        ram = {p.ADDR: byte, stack: byte if alias else 0x93, p.ADDR-1: 0x71, p.ADDR+1: 0x72}
        return regs, ram, stack

    def check(self, caller, code, byte, alias):
        initial, ram, stack = self.inputs(byte, alias)
        pc, regs, mem, events, trace = m.execute(caller, code, initial, ram)
        old = ram[stack]; value = ((byte << 6) | old) & m.MASK
        expected = initial.copy(); expected[1] = 0x13488; expected[10] = value; expected[15] = old
        expected_mem = dict(ram); expected_mem[stack] = value & 255
        self.assertEqual((pc, regs, mem), (m.STOP, tuple(expected), expected_mem))
        self.assertEqual(events, (('read',0xc35e,p.ADDR),('read',0x13488,stack),('write',0x13490,stack,value & 255)))
        self.assertEqual(trace, (0x13484,0xc35a,0xc35e,0xc362,0x13488,0x1348c,0x1348e,0x13490))

    def test_all_bytes_alias_and_distinct(self):
        for name, code, _ in self.leaves:
            for alias in (False, True):
                for byte in range(256):
                    with self.subTest(name=name, alias=alias, byte=byte):
                        self.check(self.caller, code, byte, alias)

    def test_faults_and_registers(self):
        for name, code, _ in self.leaves:
            for alias in (False, True):
                initial, ram, stack = self.inputs(0x82, alias)
                base = 0x2000c35a if name == 'BIN' else 0x2000c000
                for stage in ('leaf', 'stack', 'store'):
                    # When aliased, denying the first address also denies the leaf read;
                    # stack-only read fault is therefore meaningful only when distinct.
                    if alias and stage == 'stack': continue
                    kw = {'deny_read': (p.ADDR,) if stage == 'leaf' else ((stack,) if stage == 'stack' else ()),
                          'deny_write': (stack,) if stage == 'store' else ()}
                    with self.subTest(name=name, alias=alias, stage=stage):
                        with self.assertRaises(m.Fault) as ctx: m.execute(self.caller, code, initial, ram, **kw)
                        f = ctx.exception; expected = initial.copy(); expected[1] = 0x13488
                        if stage == 'leaf': expected[10] = base; at = 0xc35e
                        elif stage == 'stack': expected[10] = 0x82; at = 0x13488
                        else:
                            expected[15] = ram[stack]; expected[10] = (0x82 << 6) | ram[stack]; at = 0x13490
                        self.assertEqual((f.pc, f.regs, f.memory), (at, tuple(expected), ram))
                        leaf_event = ('read', 0xc35e, p.ADDR)
                        stack_event = ('read', 0x13488, stack)
                        write_event = ('write', 0x13490, stack, expected[10] & 255)
                        expected_events = ((leaf_event,) if stage == 'leaf' else
                                           (leaf_event, stack_event) if stage == 'stack' else
                                           (leaf_event, stack_event, write_event))
                        expected_trace = ((0x13484,0xc35a,0xc35e) if stage == 'leaf' else
                                          (0x13484,0xc35a,0xc35e,0xc362,0x13488) if stage == 'stack' else
                                          (0x13484,0xc35a,0xc35e,0xc362,0x13488,0x1348c,0x1348e,0x13490))
                        self.assertEqual((f.events, f.trace), (expected_events, expected_trace))

    def test_real_instruction_mutations(self):
        # Caller bytes come from the pinned BIN; leaf mutations are made inside
        # fresh real ELF images (not on disk). Any surviving execution must fail
        # the independent complete-state/trace oracle.
        mutations = []
        for i, mask in ((1, 0x10), (8, 0x04), (12, 0x80)):
            b = bytearray(self.caller); b[i] ^= mask; mutations.append((bytes(b), self.leaves[0][1]))
        b = bytearray(self.leaves[0][1]); b[5] ^= 0x40
        mutations.append((self.caller, bytes(b)))
        for name, code, artifact in self.leaves[1:]:
            raw, off = artifact
            for i, mask in ((5, 0x40), (8, 0x01), (2, 0x10)):
                changed = bytearray(raw); changed[off+i] ^= mask
                e = self.ELF(bytes(changed)); self.record_elf(name + '/mutation-{}-{:02x}'.format(i, mask), e)
                mutations.append((self.caller, e.data('.leaf')))
        for i, (caller, leaf) in enumerate(mutations):
            with self.subTest(mutation=i):
                with self.assertRaises((AssertionError, m.Fault)):
                    self.check(caller, leaf, 0x82, False)

if __name__ == '__main__': unittest.main()
