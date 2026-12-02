#!/usr/bin/env python3
import json
import struct
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import verify as v


def sym(index, name, value, size, info, section):
    return dict(index=index, name=name, value=value, size=size, info=info, other=0, section=section)


OBJECT_LEAF = bytes.fromhex('970700002380a7008280')


class FakeELF:
    def __init__(self, linked):
        self.linked = linked
        self.raw = bytes(364)
        self.header = [2 if linked else 1, 243, 1, 0, 0, 400, 1, 52, 0, 0, 40, 5, 4]
        self.program_headers = []
        self.sections = [dict(index=0, type=0, flags=0, address=0, offset=0, size=0),
                         dict(index=1, name='.leaf', type=1, flags=6, offset=52,
                              address=v.ADDR if linked else 0, size=10),
                         dict(index=2, type=3, flags=0, address=0, offset=62, size=0),
                         dict(index=3, type=2, flags=0, address=0, offset=300, entsize=16, size=64, link=2)]
        self.symbols = [sym(0, '', 0, 0, 0, 0),
                        sym(1, 'candidate', v.ADDR if linked else 0, 10, 0x12, 1),
                        sym(2, 'record_flag_bd5a', v.WITNESS if linked else 0, 0, 0x10,
                            0xfff1 if linked else 0), sym(3, 'anchor', 0, 0, 0, 1)]
        self.relocations = []
        if not linked:
            self.sections.append(dict(index=4, type=4, info=1, size=24))
            self.relocations = [dict(section=1, offset=0, type=23, symbol=2, addend=0),
                                dict(section=1, offset=4, type=25, symbol=3, addend=0)]

    def section(self, name):
        v.need(name == '.leaf', 'section')
        return self.sections[1]

    def data(self, section):
        return v.REFERENCE if self.linked else OBJECT_LEAF


def elf_bytes(linked=True):
    names = b'\0.leaf\0.strtab\0.symtab\0.shstrtab\0.rela.leaf\0.extra\0'
    strings = b'\0candidate\0record_flag_bd5a\0anchor\0'
    symbols = b''.join((struct.pack('<IIIBBH', 0, 0, 0, 0, 0, 0),
                        struct.pack('<IIIBBH', 1, v.ADDR if linked else 0, 10, 0x12, 0, 1),
                        struct.pack('<IIIBBH', 11, v.WITNESS if linked else 0, 0, 0x10, 0, 0xfff1 if linked else 0),
                        *(() if linked else (struct.pack('<IIIBBH', 28, 0, 0, 0, 0, 1),))))
    data = bytearray(52)
    sections = [(0,) * 10]
    entries = [(b'.leaf', 1, 6, v.ADDR if linked else 0, v.REFERENCE if linked else OBJECT_LEAF, 0, 0, 0),
               (b'.strtab', 3, 0, 0, strings, 0, 0, 0),
               (b'.symtab', 2, 0, 0, symbols, 2, 0, 16),
               (b'.shstrtab', 3, 0, 0, names, 0, 0, 0),
               (b'.extra', 1, 0, 0, bytes(8), 0, 0, 0)]
    if not linked:
        entries.append((b'.rela.leaf', 4, 0, 0,
                        struct.pack('<IIiIIi', 0, (2 << 8) | 23, 0, 4, (3 << 8) | 25, 0), 3, 1, 12))
    for name, typ, flags, address, content, link, info, entsize in entries:
        offset = len(data)
        data.extend(content)
        sections.append((names.index(name + b'\0'), typ, flags, address, offset,
                         len(content), link, info, 1, entsize))
    shoff = len(data)
    for section in sections:
        data.extend(struct.pack('<10I', *section))
    struct.pack_into('<16sHHIIIIIHHHHHH', data, 0, b'\x7fELF\x01\x01\x01' + b'\0' * 9,
                     2 if linked else 1, 243, 1, 0, 0, shoff, 1, 52, 0, 0, 40, len(sections), 4)
    return bytes(data)


def result_status(result):
    return 0 if result.wasSuccessful() and result.testsRun > 0 and not result.skipped else 1


class Tests(unittest.TestCase):
    def test_reference(self):
        data = v.pinned(v.BIN, v.BIN_SHA)
        self.assertEqual(v.reference(data), v.REFERENCE)
        self.assertEqual(v.decode(v.REFERENCE), dict(base_register=15, immediate=441, address=v.WITNESS))
        for bad in (data[:-1], data + b'\0', bytes([data[0] ^ 1]) + data[1:]):
            with self.assertRaises(ValueError):
                v.reference(bad)
        for bad in (v.REFERENCE[:-1], bytes(10), v.REFERENCE[:4] + b'\x03' + v.REFERENCE[5:],
                    v.REFERENCE[:-1] + b'\x81'):
            with self.assertRaises(ValueError):
                v.decode(bad)
        # Correct S-immediate sign extension, independently constructed from the positive window.
        s = int.from_bytes(v.REFERENCE[4:8], 'little')
        s = (s & ~((0x7f << 25) | (31 << 7))) | (0x7f << 25) | (31 << 7)
        self.assertEqual(v.decode(v.REFERENCE[:4] + s.to_bytes(4, 'little') + v.REFERENCE[8:])['immediate'], -1)

    def test_object_relocations(self):
        v.check_object(FakeELF(False))
        for i, field, value in ((0, 'type', 26), (0, 'symbol', 1), (0, 'addend', 1),
                                (0, 'offset', 4), (1, 'type', 24), (1, 'symbol', 2),
                                (1, 'addend', 1), (1, 'offset', 0)):
            e = FakeELF(False)
            e.relocations[i][field] = value
            with self.subTest(field=field, i=i), self.assertRaises(ValueError):
                v.check_object(e)
        e = FakeELF(False)
        e.symbols[3]['value'] = 4
        with self.assertRaises(ValueError):
            v.check_object(e)

    def test_exec_rejections(self):
        self.assertEqual(v.check_exec(FakeELF(True), v.WITNESS), v.REFERENCE)
        mutations = [lambda e: e.program_headers.append([1]),
                     lambda e: e.header.__setitem__(6, 0),
                     lambda e: e.sections[1].__setitem__('address', v.ADDR + 2),
                     lambda e: e.symbols[1].__setitem__('section', 0xfff1),
                     lambda e: e.symbols[2].__setitem__('value', v.WITNESS + 1),
                     lambda e: e.symbols[3].__setitem__('section', 0),
                     lambda e: e.relocations.append({}),
                     lambda e: e.sections.append(dict(type=19))]
        for mutate in mutations:
            e = FakeELF(True)
            mutate(e)
            with self.subTest(mutate=mutate), self.assertRaises(ValueError):
                v.check_exec(e, v.WITNESS)
        with self.assertRaises(ValueError):
            v.check_exec(FakeELF(True), v.WITNESS + 0x1000)

    def test_pinned_parser_exec_and_bounds(self):
        ELF = v.reader()
        data = elf_bytes()
        e = ELF(data)
        self.assertEqual(v.check_exec(e, v.WITNESS), v.REFERENCE)
        bad = bytearray(data)
        symoff = next(s['offset'] for s in e.sections if s['type'] == 2)
        struct.pack_into('<H', bad, symoff + 16 + 14, 0xfff1)
        with self.assertRaises(ValueError):
            v.check_exec(ELF(bytes(bad)), v.WITNESS)
        bad = bytearray(data)
        shoff = struct.unpack_from('<I', data, 32)[0]
        struct.pack_into('<I', bad, shoff + 40 + 16, len(bad) - 1)
        with self.assertRaises(ValueError):
            ELF(bytes(bad))
        bad = bytearray(data)
        phoff = len(bad)
        bad.extend(struct.pack('<8I', 1, 0, 0, 0, 0, 0, 0, 1))
        struct.pack_into('<I', bad, 28, phoff)
        struct.pack_into('<HH', bad, 42, 32, 1)
        with self.assertRaises(ValueError):
            v.check_exec(ELF(bytes(bad)), v.WITNESS)

    def test_raw_object_instructions_and_relocations(self):
        ELF = v.reader()
        data = elf_bytes(False)
        obj = ELF(data)
        v.check_object(obj)
        off = obj.section('.leaf')['offset']
        original_u = int.from_bytes(data[off:off + 4], 'little')
        original_s = int.from_bytes(data[off + 4:off + 8], 'little')
        for at, size, value in ((0, 4, original_u ^ 1), (0, 4, original_u & ~(31 << 7)),
                                (4, 4, original_s ^ 1), (4, 4, original_s ^ (1 << 12)),
                                (4, 4, original_s ^ (1 << 15)), (4, 4, original_s ^ (1 << 20)),
                                (8, 2, 0x8081), (0, 4, original_u | 0x1000),
                                (4, 4, original_s | (1 << 7))):
            bad = bytearray(data)
            bad[off + at:off + at + size] = value.to_bytes(size, 'little')
            with self.subTest(at=at, value=value), self.assertRaises(ValueError):
                v.check_object(ELF(bytes(bad)))
        # Using a0 as AUIPC base would destroy the byte argument, even if rs1 matches.
        bad = bytearray(data)
        struct.pack_into('<I', bad, off, (original_u & ~(31 << 7)) | (10 << 7))
        struct.pack_into('<I', bad, off + 4, (original_s & ~(31 << 15)) | (10 << 15))
        with self.assertRaisesRegex(ValueError, 'instruction shape'):
            v.check_object(ELF(bytes(bad)))
        rela = next(s for s in obj.sections if s['type'] == 4)['offset']
        for at, value in ((0, 4), (12, 0), (4, (2 << 8) | 26), (16, (3 << 8) | 24)):
            bad = bytearray(data)
            struct.pack_into('<I', bad, rela + at, value)
            with self.subTest(rela=at), self.assertRaises(ValueError):
                v.check_object(ELF(bytes(bad)))

    def test_raw_null_symbol_and_abi_flags(self):
        ELF = v.reader()
        for linked in (False, True):
            data = elf_bytes(linked)
            elf = ELF(data)
            check = (lambda e: v.check_exec(e, v.WITNESS)) if linked else v.check_object
            check(elf)
            symoff = next(s['offset'] for s in elf.sections if s['type'] == 2)
            # name offset 10 points to a NUL: even a decoded empty name is insufficient.
            for at, size, value in ((0, 4, 10), (4, 4, 1), (8, 4, 1),
                                    (12, 1, 1), (13, 1, 1), (14, 2, 1)):
                bad = bytearray(data)
                bad[symoff + at:symoff + at + size] = value.to_bytes(size, 'little')
                with self.subTest(linked=linked, field=at), self.assertRaisesRegex(ValueError, 'null symbol 0'):
                    check(ELF(bytes(bad)))
            for flags in (0, 3, 5, 9):
                bad = bytearray(data)
                struct.pack_into('<I', bad, 36, flags)
                with self.subTest(linked=linked, flags=flags), self.assertRaises(ValueError):
                    check(ELF(bytes(bad)))

    def test_raw_final_overlaps(self):
        ELF = v.reader()
        data = elf_bytes()
        elf = ELF(data)
        v.check_exec(elf, v.WITNESS)
        shoff = struct.unpack_from('<I', data, 32)[0]
        extra = shoff + 40 * elf.section('.extra')['index']
        leaf = elf.section('.leaf')
        # ALLOC memory intersection, file section intersection, and section-header intersection.
        for changes, message in (([(8, 2), (12, v.ADDR + 9)], 'alloc overlap'),
                                 ([(16, leaf['offset'] + 9)], 'file overlap'),
                                 ([(16, shoff)], 'file overlap'),
                                 ([(4, 8), (8, 2), (12, v.ADDR + 9)], 'alloc overlap')):
            bad = bytearray(data)
            for at, value in changes:
                struct.pack_into('<I', bad, extra + at, value)
            with self.subTest(changes=changes), self.assertRaisesRegex(ValueError, message):
                v.check_exec(ELF(bytes(bad)), v.WITNESS)

    def test_codegen_and_matrix(self):
        for profile, pair in v.EXPECTED.items():
            for label, value in zip(('positive', 'wrong_address'), pair):
                v.check_result(bytes.fromhex(value), profile, label, v.REFERENCE)
                with self.assertRaises(ValueError):
                    v.check_result(bytes(10), profile, label, v.REFERENCE)
        with self.assertRaises(ValueError):
            v.check_result(v.REFERENCE, 'fixed_x11_x14', 'wrong_address', v.REFERENCE)
        cases = [dict(language=l, profile=p, case=c) for l in ('c11', 'c++17')
                 for p in v.PROFILES for c in ('positive', 'wrong_address')]
        v.check_matrix(cases)
        for bad in ([], cases[:-1], cases[:-1] + cases[:1]):
            with self.assertRaises(ValueError):
                v.check_matrix(bad)

    def test_fail_closed(self):
        with self.assertRaises(ValueError):
            v.pinned(Path(__file__), '0' * 64)
        with self.assertRaises(ValueError):
            v.reader()(b'not elf')
        with mock.patch.object(v.subprocess, 'run', return_value=subprocess.CompletedProcess([], 1, '', 'bad')):
            with self.assertRaises(ValueError):
                v.run(['tool'])
        # Exercise the actual CLI exception handler; no actual compiler is invoked.
        with tempfile.TemporaryDirectory() as td:
            code = ("import runpy, pathlib, sys\n"
                    "pathlib.Path.read_bytes = lambda self: b'bad'\n"
                    "runpy.run_path(sys.argv[1], run_name='__main__')\n")
            p = subprocess.run([sys.executable, '-B', '-c', code, str(v.HERE / 'verify.py')],
                               capture_output=True, text=True, cwd=td)
            self.assertNotEqual(p.returncode, 0)
            self.assertIn('FAILED:', p.stderr)
            self.assertNotIn('"passed"', p.stdout)

    def test_cli_tool_failures(self):
        for mode in ('missing', 'nonzero'):
            code = ("import runpy, subprocess, sys\n"
                    "real = subprocess.run\n"
                    "def fake(cmd, *args, **kwargs):\n"
                    "    if sys.argv[2] == 'missing':\n"
                    "        print('attempt: ' + sys.argv[3], file=sys.stderr)\n"
                    "        return real([sys.argv[3]], *args, **kwargs)\n"
                    "    return subprocess.CompletedProcess(cmd, 9, '', 'injected tool failure')\n"
                    "subprocess.run = fake\n"
                    "runpy.run_path(sys.argv[1], run_name='__main__')\n")
            with tempfile.TemporaryDirectory() as td:
                cmd = [sys.executable, '-B'] + (['-O'] if sys.flags.optimize else [])
                p = subprocess.run(cmd + ['-c', code, str(v.HERE / 'verify.py'), mode,
                                          str(Path(td) / 'absent-tool.exe')],
                                   capture_output=True, text=True)
            with self.subTest(mode=mode):
                self.assertNotEqual(p.returncode, 0)
                self.assertIn('FAILED:', p.stderr)
                self.assertIn('absent-tool.exe' if mode == 'missing' else 'command failed', p.stderr)
                self.assertNotIn('"passed"', p.stdout)

    def test_runner_rejects_skips_and_empty(self):
        code = ("import sys, unittest\n"
                "sys.path.insert(0, sys.argv[1])\n"
                "import test_verify as t\n"
                "class Sample(unittest.TestCase):\n"
                "    def test_ok(self): pass\n"
                "    @unittest.skip('injected')\n"
                "    def test_skip(self): pass\n"
                "names = {'empty': [], 'all-skipped': ['test_skip'], "
                "'mixed': ['test_ok', 'test_skip'], 'pass': ['test_ok']}[sys.argv[2]]\n"
                "suite = unittest.TestSuite(Sample(n) for n in names)\n"
                "result = unittest.TextTestRunner().run(suite)\n"
                "sys.exit(t.result_status(result))\n")
        for mode in ('empty', 'all-skipped', 'mixed', 'pass'):
            cmd = [sys.executable, '-B'] + (['-O'] if sys.flags.optimize else [])
            p = subprocess.run(cmd + ['-c', code, str(v.HERE), mode], capture_output=True, text=True)
            with self.subTest(mode=mode):
                self.assertEqual(p.returncode == 0, mode == 'pass', p.stderr)

    def test_fresh_replay(self):
        cmd = [sys.executable, '-B'] + (['-O'] if sys.flags.optimize else []) + [str(v.HERE / 'verify.py')]
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        r = json.loads(p.stdout)
        self.assertIs(r['passed'], True)
        v.check_matrix(r['cases'])
        self.assertEqual(sum(c['exact'] for c in r['cases']), 2)
        for case in r['cases']:
            v.check_result(bytes.fromhex(case['bytes']), case['profile'], case['case'], v.REFERENCE)


if __name__ == '__main__':
    program = unittest.main(verbosity=2, exit=False)
    sys.exit(result_status(program.result))
