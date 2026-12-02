#!/usr/bin/env python3
"""Offline local observation, not a firmware build or integration proof."""
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
CLANG = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe')
PINS = {
    'manifest': ('src/source-build-manifest.json', '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739'),
    'source': ('experiments/v4160-new-leaf-turn/leaf.c', 'e358a04a1c0d57589107315751ac0daf33cad9c53e104da80a7598da983396ff'),
    'bin': ('firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin', '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'),
}
CLANG_SHA = '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6'
NAME = 'tsl9_feature_state_records_provider_105c4'
EXPECTED = bytes.fromhex('034535007115133515008280')


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def pin(data, digest, name):
    need(sha(data) == digest, name + ' hash mismatch')
    return data


def inputs():
    return {k: pin((ROOT / path).read_bytes(), digest, k) for k, (path, digest) in PINS.items()}


def inspect(data, expected):
    """Bounded parser for this clang's ELF32 ET_REL, not a general ELF verifier."""
    def unpack(fmt, off):
        need(0 <= off <= len(data) - struct.calcsize(fmt), 'ELF bounds')
        return struct.unpack_from(fmt, data, off)
    h = unpack('<16sHHIIIIIHHHHHH', 0)
    need(h[0] == b'\x7fELF\x01\x01\x01' + bytes(9) and h[1:4] == (1, 243, 1), 'ELF identity')
    need(h[7] == 1 and h[8] == 52 and h[10] == 0 and h[11] == 40 and 0 < h[12] <= 100 and h[13] < h[12], 'ELF header')
    need(h[6] <= len(data) and 40*h[12] <= len(data)-h[6], 'ELF bounds')
    rows = [unpack('<10I', h[6]+40*i) for i in range(h[12])]
    def content(row):
        if row[1] == 8:
            return b''
        need(row[4] <= len(data) and row[5] <= len(data)-row[4], 'ELF bounds')
        return data[row[4]:row[4]+row[5]]
    def text(table, off):
        need(off < len(table), 'string bounds')
        end = table.find(b'\0', off)
        need(end >= 0, 'string termination')
        return table[off:end].decode('utf-8')
    need(rows[h[13]][1] == 3, 'section strings')
    names = content(rows[h[13]])
    sections = [(text(names, r[0]), r, content(r)) for r in rows]
    inventory = {'', '.strtab', '.text', '.leaf', '.comment', '.note.GNU-stack', '.riscv.attributes', '.llvm_addrsig', '.symtab'}
    need(len(sections) == len(inventory) and {s[0] for s in sections} == inventory, 'section inventory')
    need(not any(r[1] in (4, 9) for _, r, _ in sections), 'relocations')
    leaf_index = next(i for i, s in enumerate(sections) if s[0] == '.leaf')
    _, leaf, code = sections[leaf_index]
    need((leaf[1], leaf[2], leaf[3], leaf[5]) == (1, 6, 0, 12), 'leaf section')
    need(all(i == leaf_index or not (r[2] & 2) or r[5] == 0 for i, (_, r, _) in enumerate(sections)), 'allocatable content')
    tables = [(i, r, raw) for i, (_, r, raw) in enumerate(sections) if r[1] == 2]
    need(len(tables) == 1, 'symbol table')
    idx, sym, raw = tables[0]
    need(sym[6] < len(rows) and rows[sym[6]][1] == 3 and sym[9] == 16 and len(raw) % 16 == 0, 'symbol metadata')
    count = len(raw) // 16
    need(1 <= sym[7] <= count, 'symbol sh_info')
    need(raw[:16] == bytes(16), 'symbol zero')
    strings = content(rows[sym[6]])
    symbols = []
    for off in range(0, len(raw), 16):
        n, value, size, info, other, shndx = struct.unpack_from('<IIIBBH', raw, off)
        need((info >> 4 == 0) == (off // 16 < sym[7]), 'symbol partition')
        symbols.append((text(strings, n), value, size, info, other, shndx))
    targets = [s for s in symbols if s[0] == NAME]
    need(targets == [(NAME, 0, 12, 0x12, 0, leaf_index)], 'leaf symbol')
    need(all(s[3] >> 4 == 0 or s[0] == NAME for s in symbols), 'symbol contamination')
    _, addr, addrsig = next(s for s in sections if s[0] == '.llvm_addrsig')
    target_index = symbols.index(targets[0])
    need(addr[1] == 0x6fff4c03 and addr[6] == idx and target_index < 128 and addrsig == bytes([target_index]), 'addrsig')
    need(code == expected, 'leaf bytes differ')
    return {'object_sha256': sha(data), 'leaf': code.hex(), 'leaf_sha256': sha(code), 'symbol': NAME, 'relocations': 0, 'addrsig_index': target_index}


def execute(cmd, cwd, env):
    p = subprocess.run([str(x) for x in cmd], cwd=cwd, env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
    need(p.returncode == 0 and not p.stdout and not p.stderr,
         'compiler failed or emitted output: exit=%s stdout=%r stderr=%r' % (p.returncode, p.stdout, p.stderr))


def run():
    data = inputs()
    pin(CLANG.read_bytes(), CLANG_SHA, 'clang')
    need(len(data['bin']) == 76800, 'BIN size')
    reference = data['bin'][0x105c4-0x8000:0x105d0-0x8000]
    need(reference == EXPECTED, 'BIN window')
    profiles = json.loads(data['manifest'])['code_profiles']['queue-consumer-a0-a5']
    need(set(profiles) == {'c', 'cpp'} and all(isinstance(profiles[k], list) and all(isinstance(x, str) for x in profiles[k]) for k in profiles), 'profiles')
    cases = {}
    with tempfile.TemporaryDirectory(prefix='leaf-') as temp:
        d = Path(temp)
        source = d / 'leaf.c'
        source.write_bytes(data['source'])
        env = {k: os.environ[k] for k in ('SystemRoot', 'WINDIR') if k in os.environ}
        env.update(TEMP=temp, TMP=temp, TMPDIR=temp)
        for lang in ('c', 'cpp'):
            for negative in (False, True):
                label = lang + ('_eq5' if negative else '')
                obj = d / (label + '.o')
                cmd = [str(CLANG), *profiles[lang], '-Dleaf='+NAME, '-nostdinc']
                if negative:
                    cmd.append('-DNEGATIVE')
                cmd += ['-c', str(source), '-o', str(obj)]
                execute(cmd, d, env)
                need(source.read_bytes() == data['source'], 'source snapshot changed')
                raw = obj.read_bytes()
                if negative:
                    # Validate structure separately, then require rejection specifically for bytes.
                    neg = bytes.fromhex('034535006d15133515008280')
                    result = inspect(raw, neg)
                    try:
                        inspect(raw, reference)
                    except ValueError as exc:
                        need(str(exc) == 'leaf bytes differ', 'negative wrong rejection')
                    else:
                        raise ValueError('negative accepted')
                    result['rejected'] = 'leaf bytes differ'
                else:
                    result = inspect(raw, reference)
                result['argv'] = cmd
                cases[label] = result
        need(source.read_bytes() == data['source'], 'source snapshot changed')
    need(inputs() == data, 'inputs changed')
    pin(CLANG.read_bytes(), CLANG_SHA, 'clang post')
    return {'status': 'LOCAL_EVIDENCE_SUCCESS', 'reference': reference.hex(), 'cases': cases}


def main(argv):
    try:
        need(not argv, 'no arguments accepted')
        result = run()
    except Exception as exc:
        print('LOCAL_EVIDENCE_FAILURE: %s: %s' % (type(exc).__name__, exc), file=sys.stderr)
        return 1
    print(json.dumps(result, separators=(',', ':')))
    return 0



import io
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
ns = globals()

class Tests(unittest.TestCase):
    def test_real_argv_and_objects(self):
        root = HERE.parents[1]
        def read(path, digest):
            data = (root / path).read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(), digest)
            return data
        manifest = read('src/source-build-manifest.json', '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739')
        profiles = json.loads(manifest)['code_profiles']['queue-consumer-a0-a5']
        source = read('experiments/v4160-new-leaf-turn/leaf.c', 'e358a04a1c0d57589107315751ac0daf33cad9c53e104da80a7598da983396ff')
        binary = read('firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin', '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667')
        window = binary[0x105c4-0x8000:0x105d0-0x8000]
        calls = {}
        real = subprocess.run
        def capture(cmd, *args, **kw):
            self.assertEqual(kw['stdin'], subprocess.DEVNULL)
            self.assertEqual(kw['timeout'], 60)
            self.assertTrue(kw['capture_output'])
            self.assertEqual(set(kw['env']) - {'SystemRoot', 'WINDIR'}, {'TEMP', 'TMP', 'TMPDIR'})
            self.assertEqual(Path(kw['cwd']), Path(cmd[-3]).parent)
            self.assertEqual(Path(cmd[-3]).read_bytes(), source)
            p = real(cmd, *args, **kw)
            self.assertEqual((p.returncode, p.stdout, p.stderr), (0, b'', b''))
            obj = Path(cmd[-1]).read_bytes()
            # Independent minimal extraction, not the probe parser or report.
            h = struct.unpack_from('<16sHHIIIIIHHHHHH', obj)
            self.assertEqual((h[0][:7], h[1], h[2]), (b'\x7fELF\x01\x01\x01', 1, 243))
            rows = [struct.unpack_from('<10I', obj, h[6]+i*h[11]) for i in range(h[12])]
            strings = rows[h[13]]
            names = obj[strings[4]:strings[4]+strings[5]]
            leaf = [r for r in rows if names[r[0]:].split(b'\0', 1)[0] == b'.leaf']
            self.assertEqual(len(leaf), 1)
            r = leaf[0]
            label = Path(cmd[-1]).stem
            self.assertNotIn(label, calls)
            calls[label] = (list(cmd), obj, obj[r[4]:r[4]+r[5]])
            return p
        with mock.patch('subprocess.run', side_effect=capture):
            report = ns['run']()
        self.assertEqual(report['status'], 'LOCAL_EVIDENCE_SUCCESS')
        self.assertEqual(report['reference'], window.hex())
        self.assertEqual(set(calls), {'c', 'c_eq5', 'cpp', 'cpp_eq5'})
        self.assertEqual(set(report['cases']), set(calls))
        for label, (cmd, obj, code) in calls.items():
            lang = label.split('_')[0]
            extra = ['-Dleaf=tsl9_feature_state_records_provider_105c4', '-nostdinc']
            if label.endswith('_eq5'):
                extra += ['-DNEGATIVE']
            self.assertEqual(hashlib.sha256(Path(cmd[0]).read_bytes()).hexdigest(), '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6')
            self.assertEqual(cmd[1:-4], profiles[lang] + extra)
            self.assertEqual((cmd[-4], Path(cmd[-3]).name, cmd[-2], Path(cmd[-1]).name), ('-c', 'leaf.c', '-o', label+'.o'))
            self.assertEqual(report['cases'][label]['argv'], cmd)
            self.assertEqual(report['cases'][label]['leaf'], code.hex())
            self.assertEqual(report['cases'][label]['leaf_sha256'], hashlib.sha256(code).hexdigest())
            self.assertEqual(report['cases'][label]['object_sha256'], hashlib.sha256(obj).hexdigest())
            self.assertEqual(report['cases'][label]['relocations'], 0)
            if label.endswith('_eq5'):
                self.assertEqual(code.hex(), '034535006d15133515008280')
                self.assertNotEqual(code, window)
                self.assertEqual(report['cases'][label]['rejected'], 'leaf bytes differ')
            else:
                self.assertEqual(code, window)
        # Mutate actual object, including a real section header and file content.
        obj = calls['c'][1]
        h = struct.unpack_from('<16sHHIIIIIHHHHHH', obj)
        rows = [struct.unpack_from('<10I', obj, h[6]+40*i) for i in range(h[12])]
        names = rows[h[13]]
        table = obj[names[4]:names[4]+names[5]]
        i = next(i for i, r in enumerate(rows) if table[r[0]:].split(b'\0', 1)[0] == b'.leaf')
        for bad, message in [(obj[:40], 'ELF bounds'), (obj[:-1], 'ELF bounds')]:
            with self.assertRaisesRegex(ValueError, message):
                ns['inspect'](bad, window)
        bad = bytearray(obj)
        struct.pack_into('<I', bad, h[6]+40*i+8, 0)
        with self.assertRaisesRegex(ValueError, 'leaf section'):
            ns['inspect'](bad, window)
        bad = bytearray(obj)
        bad[rows[i][4]] ^= 1
        with self.assertRaisesRegex(ValueError, 'leaf bytes differ'):
            ns['inspect'](bad, window)
        bad = bytearray(obj)
        struct.pack_into('<I', bad, h[6]+40*i+4, 4)
        with self.assertRaisesRegex(ValueError, 'relocations'):
            ns['inspect'](bad, window)
        symbol = next(r for r in rows if r[1] == 2)
        bad = bytearray(obj)
        struct.pack_into('<I', bad, symbol[4] + symbol[5] - 16 + 8, 11)
        with self.assertRaisesRegex(ValueError, 'leaf symbol'):
            ns['inspect'](bad, window)

    def test_symbol_table_raw_mutations(self):
        objects = {}
        real = subprocess.run
        def capture(cmd, *args, **kw):
            p = real(cmd, *args, **kw)
            self.assertEqual((p.returncode, p.stdout, p.stderr), (0, b'', b''))
            objects[Path(cmd[-1]).stem] = Path(cmd[-1]).read_bytes()
            return p
        with mock.patch('subprocess.run', side_effect=capture):
            ns['run']()
        self.assertEqual(set(objects), {'c', 'c_eq5', 'cpp', 'cpp_eq5'})
        for label, obj in objects.items():
            expected = bytes.fromhex('034535006d15133515008280') if label.endswith('_eq5') else ns['EXPECTED']
            ns['inspect'](obj, expected)
            h = struct.unpack_from('<16sHHIIIIIHHHHHH', obj)
            rows = [struct.unpack_from('<10I', obj, h[6]+40*i) for i in range(h[12])]
            index, sym = next((i, r) for i, r in enumerate(rows) if r[1] == 2)
            count, boundary = sym[5] // 16, sym[7]
            self.assertGreater(boundary, 1)
            self.assertLess(boundary, count)
            def reject(bad, message):
                with self.assertRaisesRegex(ValueError, '^' + message + '$'):
                    ns['inspect'](bad, expected)
            # sh_info zero and beyond the table are invalid; in-range shifts
            # (including one-past-end) must still respect the binding partition.
            for value, message in ((0, 'symbol sh_info'), (count+1, 'symbol sh_info'),
                                   (0xffffffff, 'symbol sh_info'),
                                   (boundary-1, 'symbol partition'), (count, 'symbol partition')):
                with self.subTest(label=label, sh_info=value):
                    bad = bytearray(obj)
                    struct.pack_into('<I', bad, h[6]+40*index+28, value)
                    reject(bad, message)
            # One-past-end is a valid boundary when every symbol is local;
            # this object then fails the later, separate leaf-symbol check.
            bad = bytearray(obj)
            struct.pack_into('<I', bad, h[6]+40*index+28, count)
            for entry in range(boundary, count):
                bad[sym[4]+16*entry+12] &= 0x0f
            reject(bad, 'leaf symbol')
            # All fields of the reserved symbol must be zero.
            for offset in (0, 4, 8, 12, 13, 14, 15):
                with self.subTest(label=label, zero_offset=offset):
                    bad = bytearray(obj)
                    bad[sym[4]+offset] = 1
                    reject(bad, 'symbol zero')
            strings = rows[sym[6]]
            empty_name = obj.index(b'\0', strings[4]+1, strings[4]+strings[5]) - strings[4]
            bad = bytearray(obj)
            struct.pack_into('<I', bad, sym[4], empty_name)
            reject(bad, 'symbol zero')
            # Cross each side of the partition by changing only st_info.
            for entry, binding in ((boundary-1, 1), (boundary, 0)):
                with self.subTest(label=label, entry=entry):
                    bad = bytearray(obj)
                    pos = sym[4] + 16*entry + 12
                    bad[pos] = (binding << 4) | (bad[pos] & 0x0f)
                    reject(bad, 'symbol partition')

    def test_pins_missing_and_snapshot(self):
        data = ns['inputs']()
        for key, (_, digest) in ns['PINS'].items():
            with self.assertRaisesRegex(ValueError, key + ' hash mismatch'):
                ns['pin'](data[key] + b'wrong', digest, key)
        original_read = Path.read_bytes
        paths = [ns['ROOT'] / item[0] for item in ns['PINS'].values()] + [ns['CLANG']]
        for path in paths:
            for missing in (True, False):
                def broken(p):
                    if p == path:
                        if missing:
                            raise FileNotFoundError(str(p))
                        return original_read(p) + b'wrong'
                    return original_read(p)
                with mock.patch.object(Path, 'read_bytes', broken), mock.patch('sys.stdout', new_callable=io.StringIO) as out, mock.patch('sys.stderr', new_callable=io.StringIO) as err:
                    self.assertEqual(ns['main']([]), 1)
                    self.assertEqual(out.getvalue(), '')
                    self.assertIn('LOCAL_EVIDENCE_FAILURE', err.getvalue())
                    self.assertIn('FileNotFoundError' if missing else 'hash mismatch', err.getvalue())
        # Inputs and compiler are re-read after compilation, not just initially.
        for path in paths:
            reads = [0]
            def changed_on_reread(p):
                data = original_read(p)
                if p == path:
                    reads[0] += 1
                    if reads[0] == 2:
                        return data + b'wrong'
                return data
            with self.subTest(post_pin=str(path)), mock.patch.object(Path, 'read_bytes', changed_on_reread):
                with self.assertRaisesRegex(ValueError, 'hash mismatch'):
                    ns['run']()
                self.assertEqual(reads[0], 2)
        original = ns['execute']
        def tamper(cmd, cwd, env):
            original(cmd, cwd, env)
            (cwd / 'leaf.c').write_bytes(b'changed')
        with mock.patch.dict(ns, {'execute': tamper}):
            with self.assertRaisesRegex(ValueError, 'source snapshot changed'):
                ns['run']()

    def test_cli_and_command_failures(self):
        for mode in ([], ['-O']):
            for args, success in (([], True), (['--bad'], False)):
                p = subprocess.run([sys.executable, '-B', *mode, str(HERE / 'verify.py'), *args], stdin=subprocess.DEVNULL, capture_output=True, timeout=180)
                if success:
                    self.assertEqual((p.returncode, p.stderr), (0, b''))
                    self.assertEqual(json.loads(p.stdout)['status'], 'LOCAL_EVIDENCE_SUCCESS')
                else:
                    self.assertEqual(p.returncode, 1)
                    self.assertEqual(p.stdout, b'')
                    self.assertIn(b'no arguments accepted', p.stderr)
        for rc, out, err in ((1, b'', b''), (0, b'x', b''), (0, b'', b'x')):
            with mock.patch('subprocess.run', return_value=subprocess.CompletedProcess([], rc, out, err)):
                with self.assertRaisesRegex(ValueError, 'compiler failed or emitted output'):
                    ns['execute'](['compiler'], HERE, {})
        with mock.patch('subprocess.run', side_effect=subprocess.TimeoutExpired('compiler', 60)):
            with self.assertRaises(subprocess.TimeoutExpired):
                ns['execute'](['compiler'], HERE, {})
        with mock.patch.dict(ns, {'run': mock.Mock(side_effect=ValueError('injected'))}), mock.patch('sys.stdout', new_callable=io.StringIO) as out, mock.patch('sys.stderr', new_callable=io.StringIO) as err:
            self.assertEqual(ns['main']([]), 1)
            self.assertEqual(out.getvalue(), '')
            self.assertIn('LOCAL_EVIDENCE_FAILURE', err.getvalue())


TEST_IDS = tuple('__main__.Tests.' + name for name in (
    'test_cli_and_command_failures', 'test_pins_missing_and_snapshot',
    'test_real_argv_and_objects', 'test_symbol_table_raw_mutations'))


class StrictResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.started = []
        self.passed = []

    def startTest(self, test):
        self.started.append(test.id())
        super().startTest(test)

    def addSuccess(self, test):
        self.passed.append(test.id())
        super().addSuccess(test)


def test_main():
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Tests)
    if tuple(test.id() for test in suite) != TEST_IDS:
        print('Unexpected unittest inventory', file=sys.stderr)
        return 1
    result = unittest.TextTestRunner(verbosity=2, resultclass=StrictResult).run(suite)
    if (not result.wasSuccessful() or result.skipped or result.expectedFailures or
            result.unexpectedSuccesses or tuple(result.started) != TEST_IDS or
            tuple(result.passed) != TEST_IDS or result.testsRun != len(TEST_IDS)):
        print('Incomplete or skipped unittest execution', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(test_main() if sys.argv[1:] == ['--test'] else main(sys.argv[1:]))
