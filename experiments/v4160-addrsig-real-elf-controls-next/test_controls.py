#!/usr/bin/env python3
"""Offline real-ELF controls; all generated artifacts are disposable."""
import contextlib
from collections import Counter
import hashlib
import importlib.util
import io
import os
from pathlib import Path
import runpy
import struct
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
LEDGER = ROOT / 'experiments/v4160-addrsig-input-ledger-next/ledger.py'
PINS = {'clang.exe': '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6',
        'ld.lld.exe': 'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f'}


def check(ok):
    if not ok:
        raise ValueError('control prerequisite or raw ELF check failed')


LIMIT = 1048576


def read_object(path):
    with path.open('rb') as stream:
        check(os.fstat(stream.fileno()).st_size < LIMIT)
        data = stream.read(LIMIT)
    check(len(data) < LIMIT)
    return data


def inspect(raw):
    """Independent bounded ELF32 reader, not the production parser or decoder."""
    check(len(raw) >= 52 and len(raw) < 1048576 and raw[:7] == b'\x7fELF\x01\x01\x01')
    typ, machine = struct.unpack_from('<HH', raw, 16)
    shoff = struct.unpack_from('<I', raw, 32)[0]
    entsize, count, names = struct.unpack_from('<HHH', raw, 46)
    check((typ, machine, entsize) == (1, 243, 40) and 0 < count <= 256 and names < count)
    check(shoff <= len(raw) and count * 40 <= len(raw) - shoff)
    sections = [struct.unpack_from('<10I', raw, shoff + i * 40) for i in range(count)]
    def data(s):
        off, size = s[4:6]
        check(off <= len(raw) and size <= len(raw) - off)
        return raw[off:off + size]
    strings = data(sections[names])
    def string(table, index):
        check(index < len(table))
        end = table.find(b'\0', index)
        check(end >= 0)
        return table[index:end].decode('ascii')
    named = [(i, s) for i, s in enumerate(sections) if string(strings, s[0]) == '.llvm_addrsig']
    check(len(named) == 1)
    idx, section = named[0]
    check(section[1] == 0x6fff4c03 and section[6] < count)
    stream = data(section)
    result = {'index': idx, 'header_offset': shoff + idx * 40, 'link': section[6], 'raw': stream}
    if section[6] == 0:
        return result
    sym = sections[section[6]]
    check(sym[1] == 2 and sym[9] == 16 and sym[5] % 16 == 0 and sym[6] < count)
    check(sections[sym[6]][1] == 3)
    symbols, names_data = data(sym), data(sections[sym[6]])
    # Controls deliberately require exactly one single-byte ULEB entry.
    check(len(stream) == 1 and stream[0] < 128 and stream[0] * 16 < len(symbols))
    n, value, size, info, other, owner = struct.unpack_from('<IIIBBH', symbols, stream[0] * 16)
    check(owner < count)
    result.update(ordinal=stream[0], identity=[string(names_data, n), string(strings, sections[owner][0]), value, size, info, other], symbol_count=len(symbols)//16)
    return result


class ToolFailure(Exception):
    pass


def command(args, cwd):
    env = os.environ.copy()
    env.update({key: str(cwd) for key in ('TEMP', 'TMP', 'TMPDIR')})
    try:
        result = subprocess.run([str(x) for x in args], cwd=cwd, env=env, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ToolFailure('tool launch or timeout') from exc
    if result.returncode != 0:
        raise ToolFailure('tool returned nonzero')


class RealControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        global ledger, probe, ELF
        spec = importlib.util.spec_from_file_location('ledger_controls', LEDGER)
        ledger = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(ledger)
        probe = ledger.load_probe()
        ELF = runpy.run_path(str(probe.PARSER))['ELF']
        root = ledger.checked_temp_root()
        tools = Path(os.environ['LOCALAPPDATA']) / 'Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin'
        cls.tools = {name: tools / name for name in PINS}
        for name, path in cls.tools.items():
            digest = hashlib.sha256()
            with path.open('rb') as stream:
                for chunk in iter(lambda: stream.read(65536), b''):
                    digest.update(chunk)
            check(digest.hexdigest() == PINS[name])
        cls.temp = tempfile.TemporaryDirectory(prefix='addrsig-real-controls-', dir=root)
        cls.addClassCleanup(cls.temp.cleanup)
        cls.directory = Path(cls.temp.name)
        for name in ('alpha', 'bravo'):
            source = cls.directory / (name + '.c')
            source.write_text('int ' + name + '; int *owner_' + name + ' = &' + name + ';\n', encoding='ascii')
            command([cls.tools['clang.exe'], '--target=riscv32-unknown-elf', '-c', '-faddrsig',
                     '-ffunction-sections', '-fdata-sections', source.name, '-o', name + '.o'], cls.directory)
        command([cls.tools['ld.lld.exe'], '-r', 'alpha.o', 'bravo.o', '-o', 'combined.o'], cls.directory)

    def path(self, name):
        return self.directory / name

    def observe(self, path):
        read_object(path)  # Bound the parser's subsequent read of our temporary object.
        return ledger.ledger(ELF(path), path.name, probe)

    def modified(self, name, data):
        check(len(data) < 1048576)
        path = self.path(name)
        path.write_bytes(data)
        return path

    def test_same_ordinal_different_identity(self):
        a, b = (read_object(self.path(n)) for n in ('alpha.o', 'bravo.o'))
        ra, rb = inspect(a), inspect(b)
        self.assertEqual(ra['raw'], rb['raw'])
        self.assertEqual(ra['ordinal'], rb['ordinal'])
        self.assertNotEqual(ra['identity'], rb['identity'])
        for name, raw in [('alpha.o', ra), ('bravo.o', rb)]:
            item = self.observe(self.path(name))
            self.assertEqual(item['status'], 'linked')
            self.assertEqual(item['raw_hex'], raw['raw'].hex())
            self.assertEqual(item['header']['link'], raw['link'])
            self.assertEqual(len(item['entries']), 1)
            self.assertEqual(item['entries'][0]['symbol_index'], raw['ordinal'])
            self.assertEqual(item['entries'][0]['identity'], raw['identity'])
            self.assertEqual(Counter({tuple(row['identity']): row['count'] for row in item['identities']}),
                             Counter([tuple(raw['identity'])]))
            self.assertEqual(len(item['identities']), 1)

    def test_duplicate_entry_in_bounded_copy(self):
        raw = bytearray(read_object(self.path('alpha.o')))
        view = inspect(raw)
        offset = len(raw)
        check(len(raw) + 2 * len(view['raw']) < LIMIT)
        raw.extend(view['raw'] * 2)
        struct.pack_into('<II', raw, view['header_offset'] + 16, offset, 2)
        path = self.modified('duplicate.o', raw)
        # Raw independent check, then ledger multiset count.
        header = struct.unpack_from('<10I', raw, view['header_offset'])
        self.assertEqual(bytes(raw[header[4]:header[4]+header[5]]), view['raw'] * 2)
        result = self.observe(path)
        self.assertEqual([entry['symbol_index'] for entry in result['entries']], [view['ordinal']] * 2)
        self.assertEqual([entry['identity'] for entry in result['entries']], [view['identity']] * 2)
        self.assertEqual(len(result['identities']), 1)
        self.assertEqual(Counter({tuple(row['identity']): row['count'] for row in result['identities']}),
                         Counter([tuple(view['identity'])] * 2))

    def test_duplicate_addrsig_section_rejected(self):
        raw = bytearray(read_object(self.path('alpha.o')))
        view = inspect(raw)
        shoff = struct.unpack_from('<I', raw, 32)[0]
        count = struct.unpack_from('<H', raw, 48)[0]
        check(count < 256 and len(raw) + (count + 1) * 40 < LIMIT)
        table = bytes(raw[shoff:shoff + count * 40])
        duplicate = bytes(raw[view['header_offset']:view['header_offset'] + 40])
        new_offset = len(raw)
        raw.extend(table + duplicate)
        struct.pack_into('<I', raw, 32, new_offset)
        struct.pack_into('<H', raw, 48, count + 1)
        self.assertEqual(raw[new_offset + view['index'] * 40:new_offset + (view['index'] + 1) * 40], duplicate)
        self.assertEqual(raw[new_offset + count * 40:new_offset + (count + 1) * 40], duplicate)
        path = self.modified('duplicate-section.o', raw)
        parsed = ELF(path)
        self.assertEqual(sum(s['name'] == '.llvm_addrsig' for s in parsed.sections), 2)
        with self.assertRaises(ValueError):
            ledger.ledger(parsed, 'duplicate', probe)

    def test_corrupt_link_and_ordinal_fail_closed(self):
        original = read_object(self.path('alpha.o'))
        view = inspect(original)
        shoff = struct.unpack_from('<I', original, 32)[0]
        count = struct.unpack_from('<H', original, 48)[0]
        non_symtab = next(i for i in range(1, count)
                          if struct.unpack_from('<I', original, shoff + i * 40 + 4)[0] != 2)
        for kind in ('link', 'non-symtab-link', 'ordinal', 'truncated'):
            with self.subTest(kind=kind):
                raw = bytearray(original)
                if kind in ('link', 'non-symtab-link'):
                    struct.pack_into('<I', raw, view['header_offset'] + 24,
                                     0xffffffff if kind == 'link' else non_symtab)
                else:
                    offset = struct.unpack_from('<I', raw, view['header_offset'] + 16)[0]
                    check(view['symbol_count'] < 128)
                    raw[offset] = view['symbol_count'] if kind == 'ordinal' else 0x80
                path = self.modified('bad-' + kind + '.o', raw)
                with self.assertRaises((ValueError, IndexError, struct.error)):
                    self.observe(path)

    def test_actual_lld_output_is_unlinked(self):
        input_views = [inspect(read_object(self.path(n))) for n in ('alpha.o', 'bravo.o')]
        a, b = [self.observe(self.path(n)) for n in ('alpha.o', 'bravo.o')]
        view = inspect(read_object(self.path('combined.o')))
        self.assertEqual(view['link'], 0)
        self.assertEqual(view['raw'], b''.join(item['raw'] for item in input_views))
        combined = self.observe(self.path('combined.o'))
        self.assertEqual(combined['header']['link'], 0)
        self.assertEqual(combined['raw_hex'], view['raw'].hex())
        self.assertEqual(combined['status'], 'unlinked')
        self.assertEqual(combined['identities'], 'UNKNOWN')
        self.assertEqual(combined['entries'], [])
        segments = ledger.trace([a, b], view['raw'])
        expected = []
        offset = 0
        for name, input_view in zip(('alpha.o', 'bravo.o'), input_views):
            end = offset + len(input_view['raw'])
            expected.append({'source': name, 'start': offset, 'end': end,
                             'input_status': 'linked', 'entry_boundary': 'VERIFIED',
                             'input_identities': [{'identity': input_view['identity'], 'count': 1}]})
            offset = end
        self.assertEqual(segments, expected)
        self.assertEqual(ledger.trace([combined], view['raw']), [
            {'source': 'combined.o', 'start': 0, 'end': len(view['raw']),
             'input_status': 'unlinked', 'entry_boundary': 'UNKNOWN', 'input_identities': 'UNKNOWN'}])
        with self.assertRaises(ValueError):
            ledger.trace([a, b], view['raw'][:-1])
        mismatch = bytearray(view['raw'])
        mismatch[-1] ^= 1
        with self.assertRaises(ValueError):
            ledger.trace([a, b], bytes(mismatch))


class SafeResult(unittest.TextTestResult):
    def addError(self, test, err):
        super().addError(test, err)
        self.categories.append('tool_failure' if issubclass(err[0], ToolFailure) else 'setup_or_runtime_error')

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.categories.append('assertion_failure')

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        if err is not None:
            self.categories.append('subtest_failure')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.categories = []


if __name__ == '__main__':
    # unittest and tool diagnostics may contain local paths. Do not emit them.
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        result = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0, resultclass=SafeResult).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(RealControls))
    passed = result.wasSuccessful() and result.testsRun == 5 and not result.skipped
    print('REAL_ELF_CONTROLS ' + ('PASS' if passed else 'INCOMPLETE_FAIL_CLOSED') +
          ' tests=' + str(result.testsRun) + ' failures=' + str(len(result.failures)) +
          ' errors=' + str(len(result.errors)) + ' skipped=' + str(len(result.skipped)))
    for category in sorted(set(result.categories)):
        print('CATEGORY ' + category)
    sys.exit(0 if passed else 1)
