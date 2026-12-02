"""Compile and interpret only block AFF6, comparing the original equal-path boundary."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

import call_affc as c
import writer_af96 as w

ROOT = Path(__file__).resolve().parents[2]
UNIT = ROOT / 'experiments/tsl9-input-state-decoders'
SRC = UNIT / 'src/input_state_decoders.v1.c'
BIN = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
CLANG, LD = BIN / 'clang.exe', BIN / 'ld.lld.exe'
NAME = 'tsl9_input_state_decoders_block_aff6'
MASK = 0xffffffff


def execute(raw, registers, memory):
    r, mem, trace, pc = list(registers), dict(memory), [], 0xaff6
    for _ in range(12):
        off = pc - 0xaff6
        if off < 0 or off + 2 > len(raw):
            raise ValueError('truncated instruction')
        h = int.from_bytes(raw[off:off + 2], 'little')
        if h & 3 != 3:
            if h & 0xec03 != 0x8801:
                raise ValueError('unsupported compressed instruction')
            rd = 8 + (h >> 7 & 7)
            imm = c.sx(((h >> 12 & 1) << 5) | (h >> 2 & 31), 6)
            r[rd] &= imm & MASK
            pc += 2
            continue
        if off + 4 > len(raw):
            raise ValueError('truncated instruction')
        word = int.from_bytes(raw[off:off + 4], 'little')
        op, rd, f, rs1 = word & 127, word >> 7 & 31, word >> 12 & 7, word >> 15 & 31
        if op == 3 and f == 4:
            addr = (r[rs1] + c.sx(word >> 20, 12)) & MASK
            value = mem[addr]
            if not isinstance(value, int) or not 0 <= value <= 255:
                raise ValueError('invalid byte')
            trace.append(('read', addr, 1, value)); r[rd] = value
        elif op == 0x13 and f == 7:
            r[rd] = r[rs1] & (c.sx(word >> 20, 12) & MASK)
        elif op == 0x6f:
            if pc != 0xaffc or rd != 1:
                raise ValueError('unexpected JAL')
            imm = (word >> 31 << 20) | ((word >> 12 & 255) << 12) | ((word >> 20 & 1) << 11) | ((word >> 21 & 1023) << 1)
            r[rd] = (pc + 4) & MASK
            return {'registers': r, 'memory': mem, 'trace': trace,
                    'pc': (pc + c.sx(imm, 21)) & MASK, 'call_pc': pc}
        else:
            raise ValueError('unsupported instruction %08x' % word)
        r[0] = 0
        pc += 4
    raise ValueError('no call')


class ExistingC(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prefix = w.inspect(w.BIN.read_bytes())
        cls.call = c.inspect(c.BIN.read_bytes())
        spec = json.loads((UNIT / 'spec-v1.json').read_text())
        for path, digest in ((CLANG, spec['tools']['clang.exe']), (LD, spec['tools']['ld.lld.exe']), (SRC, spec['source_sha256'])):
            if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                raise ValueError('identity mismatch: %s' % path)
        cls.tmp = tempfile.TemporaryDirectory(prefix='existing-affc-')
        d = Path(cls.tmp.name)
        source = SRC.read_text(encoding='utf-8')
        anchor = 'a0 = a0 & UINT32_C(0x0000001f); LIVE;'
        if source.count(anchor) != 1:
            raise ValueError('mutant anchor not unique')
        mutant = d / 'mutant.c'
        mutant.write_text(source.replace(anchor, 'a0 = a0 & UINT32_C(0x0000001e); LIVE;'), encoding='utf-8')
        script = d / 'link.ld'
        script.write_text('ENTRY(' + NAME + ')\nSECTIONS { . = 0xaff6; .text : { *(.text.' + NAME + ') } }\ntsl9_input_state_decoders_provider_ab7c = 0xab7c;\n')
        cls.images = {}
        for lang in ('c', 'cpp'):
            for variant, src in (('base', SRC), ('mutant', mutant)):
                obj, image = d / (lang + variant + '.o'), d / (lang + variant + '.bin')
                subprocess.run([str(CLANG), *spec['flags'][lang], '-c', str(src), '-o', str(obj)], check=True, capture_output=True)
                subprocess.run([str(LD), '--gc-sections', '--no-relax', '--oformat=binary', '-T', str(script), str(obj), '-o', str(image)], check=True, capture_output=True)
                cls.images[lang, variant] = image.read_bytes()

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def compare(self, memory, s0, variant='base', languages=('c', 'cpp')):
        prefix = w.run(self.prefix, memory, s0)
        self.assertEqual(prefix, w.oracle(memory, s0))
        self.assertEqual(prefix['pc'], 0xaff6)  # Do not silently skip non-equal cases.
        regs = [((i * 0x1020304) ^ 0xa5a5a5a5) & MASK for i in range(32)]
        regs[0], regs[8], regs[12], regs[15] = 0, s0, prefix['a2'], prefix['a5']
        expected = c.run(self.call, prefix['memory'], regs)
        self.assertEqual(expected, c.oracle(prefix['memory'], regs))
        for lang in languages:
            got = execute(self.images[lang, variant], regs, prefix['memory'])
            self.assertEqual(got, expected, (lang, s0, memory))

    def test_all_bytes(self):
        for source in range(256):
            for value in range(256):
                self.compare({0x1003: source, 0x1004: value, w.DEST: source >> 4, 0x1234: 0xa5}, 0x1000)

    def test_alias_and_wrap(self):
        for source in range(256):
            # AFF6 reads the same byte that AF84 read as DEST.
            self.compare({w.DEST - 1: source, w.DEST: source >> 4}, w.DEST - 4)
            # AF84's source itself aliases DEST; equal only at zero.
        for value in range(256):
            self.compare({w.DEST: 0, w.DEST + 1: value}, w.DEST - 3)
        for s0 in (0xfffffffc, 0xfffffffd, 0xfffffffe, 0xffffffff):
            for value in range(256):
                self.compare({(s0 + 3) & MASK: 0x70, (s0 + 4) & MASK: value, w.DEST: 7}, s0)

    def test_compiled_mutant(self):
        memory = {0x1003: 0x20, 0x1004: 0xff, w.DEST: 2}
        self.compare(memory, 0x1000)
        for lang in ('c', 'cpp'):
            with self.assertRaises(AssertionError):
                self.compare(memory, 0x1000, 'mutant', (lang,))

    def test_decoder_rejects_bad_input(self):
        for raw in (b'\x01', b'\x13\x00', b'\x13\x00\x00'):
            with self.assertRaises(ValueError):
                execute(raw, [0] * 32, {})
        for raw, message in ((b'\x01\x00', 'unsupported compressed instruction'),
                             (b'\x13\x00\x00\x00', 'unsupported instruction')):
            with self.subTest(raw=raw), self.assertRaisesRegex(ValueError, message):
                execute(raw, [0] * 32, {})
        with self.assertRaisesRegex(ValueError, 'unexpected JAL'):
            execute(b'\xef\x00\x00\x00', [0] * 32, {})


if __name__ == '__main__':
    unittest.main()
