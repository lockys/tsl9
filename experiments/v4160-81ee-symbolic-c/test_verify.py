#!/usr/bin/env python3
"""Bounded ELF32 fixtures, failure paths, and a real offline replay."""
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import types
# Execute the exact current bytes, never a timestamp-valid stale .pyc.
v = types.ModuleType('verify_under_test')
v.__file__ = str(Path(__file__).resolve().parent / 'verify.py')
exec(compile(Path(v.__file__).read_bytes(), v.__file__, 'exec'), v.__dict__)


def fixture(linked=False):
    names = b'\0.leaf\0.strtab\0.symtab\0.shstrtab\0.rela.leaf\0'
    strings = b'\0' + v.FUNC.encode() + b'\0' + v.FLAG.encode() + b'\0anchor\0'
    addr = v.ADDR if linked else 0
    syms = [struct.pack('<IIIBBH', 0, 0, 0, 0, 0, 0),
            struct.pack('<IIIBBH', 1, addr, 10, 0x12, 0, 1),
            struct.pack('<IIIBBH', 2 + len(v.FUNC), v.WITNESS if linked else 0,
                        0, 0x10, 0, 0xfff1 if linked else 0),
            struct.pack('<IIIBBH', strings.index(b'anchor'), 0, 0, 0, 0, 1)]
    raw = bytearray(52)
    rows = [(0,) * 10]
    def section(name, typ, flags, address, content, link=0, info=0, entsize=0):
        offset = len(raw)
        raw.extend(content)
        rows.append((names.index(name.encode() + b'\0'), typ, flags, address, offset,
                     len(content), link, info, 1, entsize))
    section('.leaf', 1, 6, addr, v.REFERENCE if linked else bytes.fromhex('17050000034505008280'))
    section('.strtab', 3, 0, 0, strings)
    section('.symtab', 2, 0, 0, b''.join(syms), 2, 0, 16)
    section('.shstrtab', 3, 0, 0, names)
    if not linked:
        section('.rela.leaf', 4, 0, 0, struct.pack('<IIiIIi', 0, (2 << 8) | 23, 0,
                                                 4, (3 << 8) | 24, 0), 3, 1, 12)
    shoff = len(raw)
    for row in rows:
        raw.extend(struct.pack('<10I', *row))
    struct.pack_into('<16sHHIIIIIHHHHHH', raw, 0, b'\x7fELF\x01\x01\x01' + b'\0' * 9,
                     2 if linked else 1, 243, 1, 0, 0, shoff, 1, 52, 0, 0, 40, len(rows), 4)
    return bytes(raw)


def suite_result(suite):
    if suite.countTestCases() == 0:
        raise ValueError('empty test suite')
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return (result.wasSuccessful() and result.testsRun > 0 and
            not result.skipped and not result.expectedFailures)


SKIPPED_LOADER = ("from pathlib import Path\n"
                  "path = Path('test_verify.py').resolve()\n"
                  "ns = {'__name__': 'test_verify_source', '__file__': str(path)}\n"
                  "exec(compile(path.read_bytes(), str(path), 'exec'), ns)\n"
                  "suite_result = ns['suite_result']\n")
SKIPPED_CODE = ("import sys, unittest\n" + SKIPPED_LOADER +
                "class Skipped(unittest.TestCase):\n"
                "    @unittest.skip('negative')\n"
                "    def test_skip(self): pass\n"
                "sys.exit(0 if suite_result(unittest.defaultTestLoader.loadTestsFromTestCase(Skipped)) else 1)\n")


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ELF = staticmethod(v.reader_class())

    def test_fixtures_and_relocation(self):
        obj, exe = self.ELF(fixture()), self.ELF(fixture(True))
        self.assertEqual(v.check_object(obj)['symbol'], v.FLAG)
        self.assertEqual(v.check_exec(exe, v.WITNESS), v.REFERENCE)
        self.assertEqual(v.relocated(v.WITNESS), v.REFERENCE)
        self.assertEqual(v.relocated(v.WITNESS + 0x1000), v.WRONG)
        v.check_code(v.WRONG, v.WITNESS + 0x1000)
        for payload in (v.REFERENCE, b'\0' * 10, v.WRONG[:-1] + b'\x81'):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                v.check_code(payload, v.WITNESS + 0x1000)

    def test_bad_section_function_abi_symbol(self):
        for linked in (False, True):
            for field, key, val in [('leaf', 'flags', 4), ('leaf', 'type', 8),
                                    ('leaf', 'address', 7), ('leaf', 'size', 9),
                                    ('func', 'info', 0x02), ('func', 'section', 0xfff1),
                                    ('func', 'value', 9), ('func', 'size', 9),
                                    ('flag', 'name', 'wrong'), ('flag', 'info', 0),
                                    ('flag', 'section', 1)]:
                elf = self.ELF(fixture(linked))
                target = elf.section('.leaf') if field == 'leaf' else elf.symbols[1 if field == 'func' else 2]
                target[key] = val
                with self.subTest(linked=linked, field=field, key=key), self.assertRaises(ValueError):
                    v.check_exec(elf, v.WITNESS) if linked else v.check_object(elf)
            elf = self.ELF(fixture(linked))
            elf.header[6] = 5  # single-float ABI instead of soft-float
            with self.assertRaisesRegex(ValueError, 'ABI'):
                v.check_exec(elf, v.WITNESS) if linked else v.check_object(elf)
            elf = self.ELF(fixture(linked))
            elf.symbols.append(dict(elf.symbols[1]))
            elf.sections[3]['size'] += 16
            with self.assertRaisesRegex(ValueError, 'symbol count'):
                v.check_exec(elf, v.WITNESS) if linked else v.check_object(elf)

    def test_raw_symbol0_abi_and_alloc_overlap(self):
        for linked in (False, True):
            original = fixture(linked)
            elf = self.ELF(original)
            table = next(s for s in elf.sections if s['type'] == 2)
            for byte in (0, 4, 8, 12, 13, 14):
                raw = bytearray(original)
                raw[table['offset'] + byte] = 1
                with self.subTest(linked=linked, symbol0_byte=byte), self.assertRaisesRegex(ValueError, 'STN_UNDEF'):
                    v.check_exec(self.ELF(raw), v.WITNESS) if linked else v.check_object(self.ELF(raw))
            for flags in (0, 3, 5, 9):
                raw = bytearray(original)
                struct.pack_into('<I', raw, 36, flags)
                with self.subTest(linked=linked, flags=flags), self.assertRaisesRegex(ValueError, 'ABI'):
                    v.check_exec(self.ELF(raw), v.WITNESS) if linked else v.check_object(self.ELF(raw))
        original = fixture(True)
        shoff = struct.unpack_from('<I', original, 32)[0]
        # Give the existing non-leaf STRTAB SHF_ALLOC and overlapping virtual extent.
        size = self.ELF(original).sections[2]['size']
        for address in (v.ADDR - size + 1, v.ADDR - 1, v.ADDR, v.ADDR + 9):
            raw = bytearray(original)
            struct.pack_into('<II', raw, shoff + 2 * 40 + 8, 2, address)
            with self.subTest(address=address), self.assertRaisesRegex(ValueError, 'alloc section overlaps'):
                v.check_exec(self.ELF(raw), v.WITNESS)
        for address in (v.ADDR - size, v.ADDR + 10):
            raw = bytearray(original)
            struct.pack_into('<II', raw, shoff + 2 * 40 + 8, 2, address)
            self.assertEqual(v.check_exec(self.ELF(raw), v.WITNESS), v.REFERENCE)
        raw = bytearray(original)
        # NOBITS occupies virtual memory despite having no file contents.
        struct.pack_into('<III', raw, shoff + 4 * 40 + 4, 8, 2, v.ADDR)
        with self.assertRaisesRegex(ValueError, 'alloc section overlaps'):
            v.check_exec(self.ELF(raw), v.WITNESS)
        # Add a raw NOBITS section without touching the name or symbol tables.
        for size, valid in ((0x10, True), (0x11, False), (0x8200, False)):
            raw = bytearray(original)
            names = b'\0.leaf\0.strtab\0.symtab\0.shstrtab\0.rela.leaf\0'
            raw.extend(struct.pack('<10I', names.index(b'.rela.leaf\0'), 8, 2,
                                   0xfffffff0, 0, size, 0, 0, 1, 0))
            struct.pack_into('<H', raw, 48, 6)
            elf = self.ELF(raw)
            if valid:
                self.assertEqual(v.check_exec(elf, v.WITNESS), v.REFERENCE)
            else:
                with self.subTest(size=size), self.assertRaisesRegex(ValueError, 'alloc section VMA overflow'):
                    v.check_exec(elf, v.WITNESS)

    def test_real_object_instruction_mutations(self):
        clang = v.TOOL_DIR / 'clang.exe'
        v.pinned(clang, v.PINS['clang.exe'])
        source = v.pinned(v.HERE / 'candidate.c', v.SOURCE_SHA)
        with tempfile.TemporaryDirectory(prefix='81ee-object-', dir=v.HERE) as td:
            src, obj = Path(td) / 'candidate.c', Path(td) / 'candidate.o'
            src.write_bytes(source)
            for language, standard in [('c', 'c11'), ('c++', 'c++17')]:
                v.run([clang, '--target=riscv32-unknown-elf', '-march=rv32imac_zicsr',
                       '-mabi=ilp32', '-mcmodel=medany', '-mno-relax', '-fno-pic',
                       '-ffreestanding', '-fno-stack-protector', '-fno-unwind-tables',
                       '-fno-asynchronous-unwind-tables', '-Oz', '-Wall', '-Wextra', '-Werror',
                       '-x', language, '-std=' + standard, '-c', src, '-o', obj])
                original = obj.read_bytes()
                elf = self.ELF(original)
                v.check_object(elf)
                offset = elf.section('.leaf')['offset']
                for label, byte, mask in [('auipc opcode', 0, 1), ('auipc rd', 1, 1),
                                          ('lbu opcode', 4, 1), ('lbu rd', 5, 1),
                                          ('lbu rs1', 6, 1), ('return', 8, 1)]:
                    raw = bytearray(original)
                    raw[offset + byte] ^= mask
                    with self.subTest(language=language, mutation=label), self.assertRaisesRegex(ValueError, 'instruction shape'):
                        v.check_object(self.ELF(raw))
                raw = bytearray(original)
                raw[offset:offset + 10] = bytes(10)
                with self.subTest(language=language, mutation='all zero'), self.assertRaisesRegex(ValueError, 'instruction shape'):
                    v.check_object(self.ELF(raw))
                for byte in (2, 3, 6, 7):
                    raw = bytearray(original)
                    raw[offset + byte] ^= 0x80
                    with self.subTest(language=language, immediate_byte=byte), self.assertRaises(ValueError):
                        v.check_object(self.ELF(raw))
                rela = next(s for s in elf.sections if s['type'] == 4)
                symtab = next(s for s in elf.sections if s['type'] == 2)
                anchor = elf.relocations[1]['symbol']
                flag = v.symbol(elf, v.FLAG)['index']
                mutations = [('hi addend', rela['offset'] + 8, 1),
                             ('lo addend', rela['offset'] + 20, 1),
                             ('wrong anchor', rela['offset'] + 16, (flag << 8) | 24),
                             ('anchor value', symtab['offset'] + 16 * anchor + 4, 4),
                             ('wrong hi symbol', rela['offset'] + 4, (anchor << 8) | 23),
                             ('null symbol', symtab['offset'] + 4, 1),
                             ('ABI flags', 36, 5)]
                for label, at, value in mutations:
                    raw = bytearray(original)
                    struct.pack_into('<I', raw, at, value)
                    with self.subTest(language=language, mutation=label), self.assertRaises(ValueError):
                        v.check_object(self.ELF(raw))
                lld = v.TOOL_DIR / 'ld.lld.exe'
                v.pinned(lld, v.PINS['ld.lld.exe'])
                script, image = Path(td) / 'test.ld', Path(td) / 'test.elf'
                script.write_text('PHDRS { none PT_NULL; }\n%s = 0x%x;\nSECTIONS { .leaf 0x%x : { *(.leaf) } :none }\n' % (v.FLAG, v.WITNESS, v.ADDR), encoding='ascii')
                v.run([lld, '--no-relax', '-T', script, '-o', image, obj])
                final = image.read_bytes()
                linked = self.ELF(final)
                v.check_code(v.check_exec(linked, v.WITNESS), v.WITNESS)
                for index in range(10):
                    raw = bytearray(final)
                    raw[linked.section('.leaf')['offset'] + index] ^= 1
                    with self.subTest(language=language, final_byte=index), self.assertRaises(ValueError):
                        v.check_code(v.check_exec(self.ELF(raw), v.WITNESS), v.WITNESS)
                final_table = next(s for s in linked.sections if s['type'] == 2)
                final_flag = v.symbol(linked, v.FLAG)
                shoff = struct.unpack_from('<I', final, 32)[0]
                leaf_sh = shoff + 40 * linked.section('.leaf')['index']
                other = next(s for s in linked.sections if s['index'] and s['index'] != linked.section('.leaf')['index'] and s['size'])
                other_sh = shoff + 40 * other['index']
                mutations = [('null', final_table['offset'] + 4, 1), ('ABI', 36, 5),
                             ('wrong witness', final_table['offset'] + 16 * final_flag['index'] + 4, v.WITNESS + 0x1000),
                             ('wrong section address', leaf_sh + 12, v.ADDR + 2),
                             ('alloc overlap flags', other_sh + 8, 2)]
                for label, at, value in mutations:
                    raw = bytearray(final)
                    struct.pack_into('<I', raw, at, value)
                    if label == 'alloc overlap flags':
                        struct.pack_into('<I', raw, other_sh + 12, v.ADDR)
                    with self.subTest(language=language, final_mutation=label), self.assertRaises(ValueError):
                        v.check_exec(self.ELF(raw), v.WITNESS)
                for cut in (0, 51, len(final) - 1):
                    with self.subTest(language=language, final_cut=cut), self.assertRaises(ValueError):
                        self.ELF(final[:cut])

    def test_timestamp_stale_cache_and_bytes_probe(self):
        import os
        import py_compile
        with tempfile.TemporaryDirectory(prefix='stale-', dir=v.HERE) as td:
            source = Path(td) / 'hazard.py'
            stamp = 1700000000
            source.write_bytes(b'marker = 1\n')
            os.utime(source, (stamp, stamp))
            py_compile.compile(str(source), doraise=True, optimize=sys.flags.optimize)
            source.write_bytes(b'marker = 2\n')  # identical size and integer mtime
            os.utime(source, (stamp, stamp))
            code = ("import sys; sys.path.insert(0, sys.argv[1]); import hazard; "
                    "print(hazard.marker)")
            command = [sys.executable, '-B'] + (['-O'] if sys.flags.optimize else [])
            result = subprocess.run(command + ['-c', code, td], capture_output=True, text=True)
            self.assertEqual((result.returncode, result.stdout.strip()), (0, '1'), result.stderr)
            namespace = {}
            exec(compile(source.read_bytes(), str(source), 'exec'), namespace)
            self.assertEqual(namespace['marker'], 2)
            self.assertEqual(Path(v.__file__).read_bytes(), (v.HERE / 'verify.py').read_bytes())

    def test_all_skipped_is_nonzero(self):
        import os
        import py_compile
        command = [sys.executable, '-B'] + (['-O'] if sys.flags.optimize else [])
        result = subprocess.run(command + ['-c', SKIPPED_CODE], cwd=v.HERE, capture_output=True, text=True)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn('skipped=1', result.stderr)
        suite = unittest.TestSuite([unittest.FunctionTestCase(lambda: None),
                                    unittest.FunctionTestCase(lambda: self.skipTest('negative'))])
        self.assertFalse(suite_result(suite))

        class ExpectedFailure(unittest.TestCase):
            @unittest.expectedFailure
            def test_failure(self):
                self.fail('negative')
        self.assertFalse(suite_result(unittest.defaultTestLoader.loadTestsFromTestCase(ExpectedFailure)))

        # Create a deliberately stale cache for this very subprocess, isolated from
        # any existing cache. The old policy accepts an all-skipped suite.
        with tempfile.TemporaryDirectory(prefix='skip-cache-', dir=v.HERE) as td:
            temp = Path(td)
            source = temp / 'test_verify.py'
            fresh = Path(__file__).read_bytes()
            old_policy = b'not result.' + b'skipped'
            stale_policy = b'    result.' + b'skipped'
            self.assertEqual(fresh.count(old_policy), 1)
            self.assertEqual(len(old_policy), len(stale_policy))
            source.write_bytes(fresh.replace(old_policy, stale_policy))
            (temp / 'verify.py').write_bytes(Path(v.__file__).read_bytes())
            self.assertFalse((temp / '__pycache__').exists())
            stamp = 1700000000
            os.utime(source, (stamp, stamp))
            py_compile.compile(str(source), doraise=True, optimize=sys.flags.optimize)
            source.write_bytes(fresh)
            os.utime(source, (stamp, stamp))
            import_code = SKIPPED_CODE.replace(SKIPPED_LOADER, 'from test_verify import suite_result\n')
            stale = subprocess.run(command + ['-c', import_code], cwd=temp, capture_output=True, text=True)
            self.assertEqual(stale.returncode, 0, stale.stderr)
            self.assertIn('skipped=1', stale.stderr)
            fresh_result = subprocess.run(command + ['-c', SKIPPED_CODE], cwd=temp, capture_output=True, text=True)
            self.assertEqual(fresh_result.returncode, 1, fresh_result.stderr)
            self.assertIn('skipped=1', fresh_result.stderr)

    def test_relocations_and_anchor(self):
        for n, key, bad in [(0, 'offset', 4), (0, 'type', 26), (0, 'symbol', 1),
                            (0, 'addend', 1), (0, 'section', 2), (1, 'offset', 0),
                            (1, 'type', 25), (1, 'symbol', 2), (1, 'addend', 1)]:
            elf = self.ELF(fixture())
            elf.relocations[n][key] = bad
            with self.subTest(n=n, key=key), self.assertRaises(ValueError):
                v.check_object(elf)
        for key, bad in [('value', 4), ('section', 2), ('info', 0x10), ('size', 1)]:
            elf = self.ELF(fixture())
            elf.symbols[3][key] = bad
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'anchor'):
                v.check_object(elf)
        raw = bytearray(fixture())
        obj = self.ELF(raw)
        offset = next(x['offset'] for x in obj.sections if x['type'] == 4)
        struct.pack_into('<I', raw, offset + 4, (2 << 8) | 26)
        with self.assertRaisesRegex(ValueError, 'PCREL_HI20'):
            v.check_object(self.ELF(raw))

    def test_linked_rejections(self):
        for mutation in ('load', 'undefined', 'reloc', 'witness'):
            elf = self.ELF(fixture(True))
            if mutation == 'load': elf.program_headers.append([1] + [0] * 7)
            if mutation == 'undefined': elf.symbols[3]['section'] = 0
            if mutation == 'reloc': elf.relocations.append({})
            if mutation == 'witness': elf.symbols[2]['value'] += 0x1000
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                v.check_exec(elf, v.WITNESS)
        for typ in (9, 11, 19):
            elf = self.ELF(fixture(True))
            elf.sections.append({'type': typ})
            with self.subTest(typ=typ), self.assertRaises(ValueError):
                v.check_exec(elf, v.WITNESS)
        for raw in (b'', fixture()[:-1], b'\x7fELF' + b'\0' * 100):
            with self.assertRaises(ValueError): self.ELF(raw)

    def test_reference_pin_decode_and_matrix(self):
        binary = v.BIN.read_bytes()
        self.assertEqual(v.reference(binary), v.REFERENCE)
        for damaged in (binary[:-1], binary + b'\0', bytes([binary[0] ^ 1]) + binary[1:]):
            with self.assertRaisesRegex(ValueError, 'BIN length/hash'): v.reference(damaged)
        for code in (v.REFERENCE[:-1], b'\0' * 10, v.REFERENCE[:-1] + b'\x81'):
            with self.assertRaises(ValueError): v.decode(code, v.ADDR)
        self.assertEqual(v.decode(v.REFERENCE, v.ADDR), v.WITNESS)
        good = [{'language': l, 'case': c} for l in ('c11', 'c++17') for c in ('positive', 'wrong_address')]
        v.check_matrix(good)
        for bad in ([], good[:-1], good[:3] + good[:1]):
            with self.assertRaises(ValueError): v.check_matrix(bad)
        with self.assertRaisesRegex(ValueError, 'empty test suite'):
            suite_result(unittest.TestSuite())
        with self.assertRaisesRegex(ValueError, 'hash mismatch'):
            v.pinned(Path(__file__), '0' * 64)

    def test_real_compile_failure(self):
        clang = v.TOOL_DIR / 'clang.exe'
        v.pinned(clang, v.PINS['clang.exe'])
        with tempfile.TemporaryDirectory(prefix='81ee-bad-', dir=v.HERE) as td:
            src = Path(td) / 'bad.c'
            src.write_text('this is not C;\n', encoding='ascii')
            for language, standard in [('c', 'c11'), ('c++', 'c++17')]:
                with self.subTest(language=language), self.assertRaisesRegex(ValueError, 'command failed'):
                    v.run([clang, '--target=riscv32-unknown-elf', '-x', language, '-std=' + standard,
                           '-c', src, '-o', Path(td) / 'bad.o'])
        with mock.patch.object(v.subprocess, 'run', return_value=subprocess.CompletedProcess([], 1, '', 'failure')):
            with self.assertRaisesRegex(ValueError, 'command failed'): v.run(['compiler'])

    def test_cli_compile_failure(self):
        code = ("import runpy, subprocess, sys\n"
                "real = subprocess.run\n"
                "def fail_compile(cmd, *args, **kwargs):\n"
                "    if '-c' in cmd: cmd = cmd + ['-invalid-81ee-option']\n"
                "    return real(cmd, *args, **kwargs)\n"
                "subprocess.run = fail_compile\n"
                "runpy.run_path(sys.argv[1], run_name='__main__')\n")
        command = [sys.executable, '-B'] + (['-O'] if sys.flags.optimize else [])
        result = subprocess.run(command + ['-c', code, str(v.HERE / 'verify.py')], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('FAILED: command failed', result.stderr)
        self.assertIn('-invalid-81ee-option', result.stderr)
        self.assertNotIn('"passed"', result.stdout)

    def test_fresh_replay(self):
        command = [sys.executable, '-B'] + (['-O'] if sys.flags.optimize else []) + [str(v.HERE / 'verify.py')]
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertIs(report['passed'], True)
        self.assertEqual(report['optimize'], sys.flags.optimize)
        self.assertEqual([c['bytes'] for c in report['cases']], [v.REFERENCE.hex(), v.WRONG.hex()] * 2)
        self.assertEqual([c['matches_bin'] for c in report['cases']], [True, False] * 2)
        for case in report['cases']:
            self.assertEqual((case['object_e_flags'], case['elf_e_flags']), (1, 1))
            self.assertEqual(case['object_symbol0'], '00' * 16)
            self.assertEqual(case['elf_symbol0'], '00' * 16)


if __name__ == '__main__':
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Checks)
    sys.exit(0 if suite_result(suite) else 1)
