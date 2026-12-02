"""Bounded RV32 instruction model over the BIN and freshly linked probe artifacts."""
import json
import shutil
import subprocess
import sys
import uuid
import unittest

import probe

MASK = 0xffffffff
PC = 0xcd44
TARGET = 0x2000bf26


def execute(code, ra, a0, byte, fault=False):
    """Interpret only LUI/AUIPC, LB/LBU, and C.JR; stop at return/load boundary."""
    regs = [((0x12345678 + i * 0x10203) & MASK) for i in range(32)]
    regs[0], regs[1], regs[10] = 0, ra, a0
    initial = regs[:]
    pc = PC
    events = []
    for _ in range(3):
        offset = pc - PC
        if offset < 0 or offset + 2 > len(code):
            raise ValueError('instruction outside window')
        half = int.from_bytes(code[offset:offset + 2], 'little')
        if half & 3 != 3:
            if half != 0x8082:
                raise ValueError('unsupported compressed instruction')
            pc = regs[1] & ~1
            return {'status': 'return', 'pc': pc, 'regs': regs, 'initial': initial, 'events': events}
        if offset + 4 > len(code):
            raise ValueError('truncated instruction')
        insn = int.from_bytes(code[offset:offset + 4], 'little')
        op, rd = insn & 127, (insn >> 7) & 31
        if op in (0x17, 0x37):
            value = insn & 0xfffff000
            regs[rd] = (value + (pc if op == 0x17 else 0)) & MASK
        elif op == 3 and (insn >> 12) & 7 in (0, 4):
            rs1 = (insn >> 15) & 31
            imm = (insn >> 20) & 0xfff
            imm = imm - 0x1000 if imm & 0x800 else imm
            addr = (regs[rs1] + imm) & MASK
            events.append(('load-attempt', pc, addr, regs[10]))
            if fault:
                return {'status': 'load-boundary', 'pc': pc, 'regs': regs, 'initial': initial, 'events': events}
            if addr != TARGET:
                raise ValueError('unexpected load address')
            value = byte
            if (insn >> 12) & 7 == 0 and byte & 0x80:
                value |= 0xffffff00
            regs[rd] = value
            events.append(('load-complete', addr, byte))
        else:
            raise ValueError('unsupported instruction')
        regs[0] = 0
        pc = (pc + 4) & MASK
    raise ValueError('instruction budget exceeded')


class InterpreterBoundaryTests(unittest.TestCase):
    def test_rejects_malformed_and_unbounded_input(self):
        cases = (
            (b'', 'instruction outside window'),
            (b'\x37\x05', 'truncated instruction'),
            (b'\x13\x00\x00\x00', 'unsupported instruction'),
            (b'\x01\x00', 'unsupported compressed instruction'),
            (bytes.fromhex('37c50020'), 'instruction outside window'),
            (bytes.fromhex('37c50020') * 3, 'instruction budget exceeded'),
        )
        for code, message in cases:
            with self.subTest(code=code.hex()):
                with self.assertRaisesRegex(ValueError, message):
                    execute(code, 0, 0, 0)


class ExecutionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = probe.HERE / ('execution-' + uuid.uuid4().hex)
        try:
            args = [sys.executable, '-I', '-B']
            if sys.flags.optimize:
                args.append('-O')
            args += [str(probe.HERE / 'probe.py'), cls.out.name, str(sys.flags.optimize)]
            subprocess.run(args, check=True, capture_output=True, timeout=120)
            report = json.loads((cls.out / 'summary.json').read_text(encoding='utf-8'))
            image = probe.h.BIN.read_bytes()
            if probe.digest(image) != probe.h.PINS['bin']:
                raise ValueError('reference identity')
            cls.original = image[PC - 0x8000:PC - 0x8000 + 10]
            cls.candidates = []
            for result in report['results']:
                elf = (cls.out / result['label'] / 'code.elf').read_bytes()
                if probe.digest(elf) != result['elf']['sha256']:
                    raise ValueError('linked ELF identity')
                code, _ = probe.h.text(elf, 2, PC)
                if code.hex() != result['bytes']:
                    raise ValueError('linked bytes mismatch')
                cls.candidates.append((result['label'], code))
            if [x[0] for x in cls.candidates] != ['c', 'cpp']:
                raise ValueError('missing compiled languages')
        except BaseException:
            shutil.rmtree(cls.out, ignore_errors=True)
            raise

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.out)

    def check_return(self, code, byte, ra, a0):
        result = execute(code, ra, a0, byte)
        expected = result['initial'][:]
        expected[10] = byte
        self.assertEqual(result['status'], 'return')
        self.assertEqual(result['pc'], ra & 0xfffffffe)
        self.assertEqual(result['regs'], expected)
        self.assertEqual(result['events'][0][:3], ('load-attempt', PC + 4, TARGET))
        self.assertEqual(result['events'][1], ('load-complete', TARGET, byte))
        self.assertEqual(len(result['events']), 2)
        return result

    def test_exhaustive_success(self):
        for byte in range(256):
            for ra, a0 in ((0, 0), (1, MASK), (0x12345678, 0xabcdef01), (0x87654321, 42), (MASK, 0x80000000)):
                original = self.check_return(self.original, byte, ra, a0)
                self.assertEqual(original['events'][0][3], 0x2000bd44)
                for label, code in self.candidates:
                    with self.subTest(byte=byte, ra=ra, a0=a0, language=label):
                        candidate = self.check_return(code, byte, ra, a0)
                        self.assertEqual(candidate['events'][0][3], 0x2000c000)
                        self.assertEqual(candidate['regs'], original['regs'])
                        self.assertEqual(candidate['pc'], original['pc'])

    def test_attempted_fault_boundary(self):
        for ra, a0 in ((0, 0), (1, MASK), (0x87654321, 0xabcdef01)):
            for code, base in [(self.original, 0x2000bd44)] + [(c, 0x2000c000) for _, c in self.candidates]:
                result = execute(code, ra, a0, 0xff, fault=True)
                expected = result['initial'][:]
                expected[10] = base
                self.assertEqual(result['status'], 'load-boundary')
                self.assertEqual(result['pc'], PC + 4)
                self.assertEqual(result['regs'], expected)
                self.assertEqual(result['events'], [('load-attempt', PC + 4, TARGET, base)])

    def test_signed_load_mutation_reaches_same_harness(self):
        for _, code in self.candidates:
            mutated = bytearray(code)
            mutated[5] &= 0xbf  # funct3 100 (LBU) -> 000 (LB)
            self.check_return(mutated, 0x7f, 1, 7)
            with self.assertRaises(AssertionError):
                self.check_return(mutated, 0x80, 1, 7)
            result = execute(mutated, 1, 7, 0x80)
            self.assertEqual(result['regs'][10], 0xffffff80)
            self.assertEqual(result['events'][0][2], TARGET)


if __name__ == '__main__':
    unittest.main()
