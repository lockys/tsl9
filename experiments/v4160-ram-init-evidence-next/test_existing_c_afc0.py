"""Compile the existing private RV32 region and execute its linked instructions offline."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

import call_afc0 as c
import writer_af96 as w

ROOT = Path(__file__).resolve().parents[2]
UNIT = ROOT / 'experiments/tsl9-input-state-decoders'
SRC = UNIT / 'src/input_state_decoders.v1.c'
BIN = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
CLANG, LD = BIN / 'clang.exe', BIN / 'ld.lld.exe'
NAME = 'tsl9_input_state_decoders_block_af96'
MASK = 0xffffffff


def execute(raw, a2, mem):
    """Bounded RV32I/C interpreter; rejects every unimplemented encoding."""
    r = [0] * 32
    r[12] = a2
    mem = dict(mem)
    trace = []
    pc = 0xaf96
    for _ in range(30):
        off = pc - 0xaf96
        if off < 0 or off + 2 > len(raw):
            raise ValueError('truncated instruction at %x' % pc)
        h = int.from_bytes(raw[off:off+2], 'little')
        if h & 3 != 3:
            if h & 0xec03 != 0x8801:
                raise ValueError('unsupported compressed %04x' % h)
            rd = 8 + (h >> 7 & 7)
            imm = c.sx(((h >> 12 & 1) << 5) | (h >> 2 & 31), 6)
            r[rd] &= imm & MASK
            pc += 2
            continue
        if off + 4 > len(raw):
            raise ValueError('truncated instruction at %x' % pc)
        word = int.from_bytes(raw[off:off+4], 'little')
        op, rd, f, rs1, rs2 = word & 127, word >> 7 & 31, word >> 12 & 7, word >> 15 & 31, word >> 20 & 31
        nxt = pc + 4
        if op == 0x17:
            r[rd] = (pc + (word & 0xfffff000)) & MASK
        elif op == 0x13 and f in (0, 7):
            imm = c.sx(word >> 20, 12)
            r[rd] = ((r[rs1] + imm) if f == 0 else (r[rs1] & imm)) & MASK
        elif op == 0x33 and f == 3 and word >> 25 == 0:
            r[rd] = int(r[rs1] < r[rs2])
        elif op == 0x23 and f == 0:
            imm = c.sx((word >> 25 << 5) | (word >> 7 & 31), 12)
            addr = (r[rs1] + imm) & MASK
            val = r[rs2] & 255
            trace.append(('write', addr, 1, val)); mem[addr] = val
        elif op == 0x6f:
            if pc != 0xafc0 or rd != 1:
                raise ValueError('unexpected JAL at %x rd=%d' % (pc, rd))
            imm = ((word >> 31) << 20) | ((word >> 12 & 255) << 12) | ((word >> 20 & 1) << 11) | ((word >> 21 & 1023) << 1)
            r[rd] = nxt & MASK
            return {'memory': mem, 'trace': trace, 'registers': r,
                    'call_pc': pc, 'pc': (pc + c.sx(imm, 21)) & MASK}
        else:
            raise ValueError('unsupported %08x at %x' % (word, pc))
        r[0] = 0
        pc = nxt
    raise ValueError('no call')


class ExistingC(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prefix = w.inspect(w.BIN.read_bytes())
        cls.call = c.inspect(c.BIN.read_bytes())
        cls.tmp = tempfile.TemporaryDirectory(prefix='existing-afc0-')
        d = Path(cls.tmp.name)
        spec = json.loads((UNIT / 'spec-v1.json').read_text())
        for path, digest in ((CLANG, spec['tools']['clang.exe']),
                             (LD, spec['tools']['ld.lld.exe']),
                             (SRC, spec['source_sha256'])):
            if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                raise ValueError('identity mismatch: %s' % path)
        flags = spec['flags']
        source = SRC.read_text(encoding='utf-8')
        anchor = 'a3 = UINT32_C(0x00000099); LIVE;'
        if source.count(anchor) != 1:
            raise ValueError('mutant anchor not unique')
        ldscript = d / 'link.ld'
        ldscript.write_text('ENTRY(' + NAME + ')\nSECTIONS { . = 0xaf96; .text : { *(.text.' + NAME + ') } }\n'
                            'tsl9_input_state_decoders_entry_aaf2 = 0xaaf2;\n'
                            'tsl9_input_state_decoders_provider_ab08 = 0xab08;\n')
        cls.images = {}
        for lang in ('c', 'cpp'):
            for variant in ('base', 'a3_mutant'):
                src = SRC
                if variant != 'base':
                    src = d / ('mutant_' + lang + '.c')
                    src.write_text(source.replace(anchor, 'a3 = UINT32_C(0x00000098); LIVE;'), encoding='utf-8')
                obj = d / (lang + variant + '.o')
                image = d / (lang + variant + '.bin')
                subprocess.run([str(CLANG), *flags[lang], '-c', str(src), '-o', str(obj)], check=True, capture_output=True)
                subprocess.run([str(LD), '--gc-sections', '--no-relax', '--oformat=binary', '-T', str(ldscript), str(obj), '-o', str(image)], check=True, capture_output=True)
                cls.images[lang, variant] = image.read_bytes()

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def compare(self, memory, s0, variant='base', languages=('c', 'cpp')):
        prefix = w.run(self.prefix, memory, s0)
        if prefix['pc'] != 0xafa0:
            return
        regs = [0] * 32
        regs[12] = prefix['a2']; regs[15] = prefix['a5']
        expected = c.run(self.call, regs)
        for lang in languages:
            got = execute(self.images[lang, variant], memory[(s0 + 3) & MASK] >> 4, memory)
            self.assertEqual(got['memory'], prefix['memory'])
            self.assertEqual(got['trace'], prefix['trace'][2:])
            self.assertEqual((got['pc'], got['call_pc']), (expected['pc'], expected['call_pc']))
            for i in (1, 10, 11, 12, 13, 14, 15):
                self.assertEqual(got['registers'][i], expected['registers'][i], (lang, i, memory))

    def test_exhaustive_and_alias(self):
        for byte in range(256):
            for old in range(256):
                self.compare({0x1003: byte, w.DEST: old, 0x1234: 0xa5}, 0x1000)
        for byte in range(256):
            self.compare({w.DEST: byte}, w.DEST - 3)
        for s0 in (0xfffffffd, 0xfffffffe, 0xffffffff, 0xfffffffc):
            self.compare({(s0 + 3) & MASK: 0xf0, w.DEST: 0}, s0)

    def test_direct_a2_values(self):
        for value in list(range(256)) + [0x100, 0x80000000, 0xffffffff]:
            regs = [0] * 32
            regs[12] = value & 3
            regs[15] = 0x2000bf96
            expected = c.run(self.call, regs)
            for lang in ('c', 'cpp'):
                got = execute(self.images[lang, 'base'], value, {w.DEST: 0})
                self.assertEqual(got['memory'][w.DEST], value & 255)
                self.assertEqual(got['trace'], [('write', w.DEST, 1, value & 255)])
                for i in (1, 10, 11, 12, 13, 14, 15):
                    self.assertEqual(got['registers'][i], expected['registers'][i])
                self.assertEqual((got['call_pc'], got['pc']), (expected['call_pc'], expected['pc']))

    def test_compiled_mutant(self):
        memory = {0x1003: 0x20, w.DEST: 0}
        self.compare(memory, 0x1000)
        for lang in ('c', 'cpp'):
            with self.assertRaisesRegex(AssertionError, '153 != 152|152 != 153'):
                self.compare(memory, 0x1000, 'a3_mutant', (lang,))

    def test_reject_truncated_and_unexpected_jal(self):
        for raw in (b'\x01', b'\x13\x00', b'\x13\x00\x00'):
            with self.subTest(raw=raw), self.assertRaisesRegex(ValueError, 'truncated instruction'):
                execute(raw, 0, {})
        with self.assertRaisesRegex(ValueError, 'unexpected JAL'):
            execute(b'\xef\x00\x00\x00', 0, {})
        raw = self.images['c', 'base']
        off = 0xafc0 - 0xaf96
        jal = int.from_bytes(raw[off:off+4], 'little')
        self.assertEqual(jal & 0xfff, 0x0ef)
        bad = (jal & ~(31 << 7)).to_bytes(4, 'little')
        with self.assertRaisesRegex(ValueError, 'unexpected JAL'):
            execute(raw[:off] + bad + raw[off+4:], 0, {})


if __name__ == '__main__':
    unittest.main()
