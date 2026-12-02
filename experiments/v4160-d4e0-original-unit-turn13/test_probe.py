import json
import importlib.util
import struct
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
PROBE = HERE / 'probe.py'
SOURCE = HERE.parents[1] / 'src/native/receive/state_leaf_reads.c'
spec = importlib.util.spec_from_file_location('probe', PROBE)
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


class ProbeTests(unittest.TestCase):
    def cli(self, optimized=False, *args):
        cmd = [sys.executable] + (['-O'] if optimized else []) + ['-B', str(PROBE), *args]
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        self.assertEqual(p.returncode, 1, p.stderr)
        return json.loads(p.stdout)

    def test_fresh_runs(self):
        for opt in (False, True):
            with self.subTest(optimized=opt):
                r = self.cli(opt)
                self.assertFalse(r['passed'])
                self.assertTrue(r['local_checks_passed'], r.get('error'))
                for mode in ('c', 'cpp'):
                    self.assertEqual(r['modes'][mode]['section'], '.text.tsl9_state_leaf_entry_d4e0')
                    self.assertEqual(len(bytes.fromhex(r['modes'][mode]['section_bytes_hex'])), r['modes'][mode]['section_size'])
                    self.assertTrue(r['modes'][mode]['object_sha256'])
                    self.assertEqual(r['modes'][mode]['symbol']['other'], 0)
                    self.assertEqual(r['modes'][mode]['section_size'], 10)
                for v in r['inputs'].values():
                    self.assertEqual(v['before'], v['after'])
                    self.assertEqual(v['before'], v['pin'])

    def test_foreign_header(self):
        for opt in (False, True):
            r = self.cli(opt, '--foreign-dependency')
            self.assertEqual(r['error'], 'c unexpected dependencies')
            self.assertFalse(r['local_checks_passed'])

    def test_real_object_symbol_mutations(self):
        manifest = json.loads(probe.PATHS['manifest'].read_text())
        flags = manifest['code_profiles']['queue-consumer-a0-a5']['c']
        with tempfile.TemporaryDirectory(prefix='object space ') as td:
            t = Path(td)
            (t / 'stdint.h').write_bytes(probe.PATHS['stdint.h'].read_bytes())
            obj = t / 'unit.o'
            subprocess.run([str(probe.PATHS['clang']), *flags, '-nostdinc', '-isystem', td,
                            '-c', str(SOURCE), '-o', str(obj)], check=True, capture_output=True)
            data = obj.read_bytes()
            h = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
            headers = [struct.unpack_from('<IIIIIIIIII', data, h[6] + i * 40) for i in range(h[12])]
            sym = next(s for s in headers if s[1] == 2)
            st = headers[sym[6]]
            strings = data[st[4]:st[4]+st[5]]
            pos = next(p for p in range(sym[4], sym[4]+sym[5], 16)
                       if strings[struct.unpack_from('<I', data, p)[0]:].startswith(b'tsl9_state_leaf_entry_d4e0\0'))
            for offset, fmt, value, error in [(14, '<H', 0, 'target symbol undefined'),
                                              (8, '<I', 9, 'target symbol wrong size'),
                                              (14, '<H', 1, 'target symbol wrong section'),
                                              (4, '<I', 1, 'target symbol wrong value'),
                                              (12, '<B', 0x02, 'target symbol not global FUNC'),
                                              (13, '<B', 0x83, 'target symbol wrong st_other')]:
                with self.subTest(error=error):
                    mutated = bytearray(data)
                    struct.pack_into(fmt, mutated, pos + offset, value)
                    with self.assertRaisesRegex(ValueError, '^' + error + '$'):
                        probe.section(mutated)
            index = struct.unpack_from('<H', data, pos + 14)[0]
            for size in (1, 9, 11):
                with self.subTest(section_size=size):
                    mutated = bytearray(data)
                    struct.pack_into('<I', mutated, h[6] + index * 40 + 20, size)
                    with self.assertRaisesRegex(ValueError, '^target section wrong size$'):
                        probe.section(mutated)

    def test_depfile_syntax(self):
        self.assertEqual(probe.depfile('C:/out.o: C:/a\\ b.c \\\n C:/dir/x.h $$cash \\\\server/path\n'),
                         ('C:/out.o', ['C:/a b.c', 'C:/dir/x.h', '$cash', '\\\\server/path']))
        for bad in ('x: y\nz: q', 'x: $(bad)', 'x:', 'x: y\\', 'x y', 'x: y #comment'):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                probe.depfile(bad)

    def test_unc_paths_with_spaces(self):
        path = r'\\server\share\dir with spaces\é.c'
        encoded = r'\\server\share\dir\ with\ spaces\é.c'
        target, deps = probe.depfile('out.o: ' + encoded + '\n')
        self.assertEqual((target, deps), ('out.o', [path]))
        marker = path.replace('\\', '\\\\')
        self.assertEqual(probe.c_path(marker), path)
        self.assertEqual(probe.canonical(deps[0]), probe.canonical(probe.c_path(marker)))
        self.assertNotEqual(probe.canonical(path), probe.canonical(r'\\server\share\other\é.c'))
        self.assertNotEqual(probe.canonical(path), probe.canonical(r'\server\share\dir with spaces\é.c'))
        self.assertEqual(probe.c_path(r'caf\303\251'), 'café')
        header = r'\\server\share\dir with spaces\x.h'
        allowed = {probe.canonical(path), probe.canonical(header)}
        probe.check_dependencies([path, header], allowed, '.', 'c')
        with self.assertRaisesRegex(ValueError, '^c unexpected dependencies$'):
            probe.check_dependencies([path, r'\\server\share\other\x.h'], allowed, '.', 'c')

    def test_preprocessor_markers(self):
        known = r'\\server\share\dir with spaces\unit.c'
        encoded = known.replace('\\', '\\\\')
        allowed = {probe.canonical(known)}
        valid = '# 1 "' + encoded + '" 1 3\n#define X 1\nint x;\n'
        self.assertEqual(probe.preprocessor_markers(valid, allowed, 'c'), [known])
        for marker in (r'# 2 "\\\\foreign\\share\\file.h" 1',
                       r'# 2 "foreign\" name.h" 1',
                       '#2 "unterminated', r'# 2 "bad\q"',
                       '#123', '# 2 "ok" trailing', '# 2 "ok" 1x'):
            with self.subTest(marker=marker), self.assertRaisesRegex(ValueError, '^c unexpected preprocessor marker$'):
                probe.preprocessor_markers(valid + marker + '\n', allowed, 'c')
        quoted = r'\\server\share\quoted " name.c'
        escaped = quoted.replace('\\', '\\\\').replace('"', r'\"')
        self.assertEqual(probe.preprocessor_markers('# 1 "' + escaped + '"\n',
                                                    {probe.canonical(quoted)}, 'c'), [quoted])

    def test_injected_real_preprocessor_stream(self):
        manifest = json.loads(probe.PATHS['manifest'].read_text())
        flags = manifest['code_profiles']['queue-consumer-a0-a5']['c']
        with tempfile.TemporaryDirectory(prefix='marker stream ') as td:
            header = Path(td) / 'stdint.h'
            header.write_bytes(probe.PATHS['stdint.h'].read_bytes())
            result = subprocess.run([str(probe.PATHS['clang']), *flags, '-nostdinc',
                                     '-isystem', td, '-E', str(SOURCE)],
                                    check=True, capture_output=True)
            text = result.stdout.decode('utf-8')
            allowed = {probe.canonical(str(SOURCE)), probe.canonical(str(header))}
            original = probe.preprocessor_markers(text, allowed, 'c')
            self.assertTrue(original)
            extra = '\n \t\v\f\r#\f1 "<built-in>" 1\n#define X 1\n'
            self.assertEqual(probe.preprocessor_markers(text + extra, allowed, 'c'),
                             original + ['<built-in>'])
            for marker in (' # 1 "foreign.h"', '#\f1 "foreign.h"',
                           ' #\f1 broken', r'# 7 "\\\\foreign\\share\\file.h" 1',
                           r'# 7 "foreign\" name.h" 1', '#7 "unterminated',
                           r'# 7 "bad\q"', '#7 broken'):
                with self.subTest(marker=marker), self.assertRaisesRegex(ValueError, '^c unexpected preprocessor marker$'):
                    probe.preprocessor_markers(text + '\n' + marker + '\n', allowed, 'c')

    def test_mutated_source(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / 'unit.c'
            p.write_bytes(SOURCE.read_bytes() + b'\n')
            for opt in (False, True):
                r = self.cli(opt, '--source', str(p))
                self.assertEqual(r['error'], 'source pin mismatch')
                self.assertFalse(r['local_checks_passed'])


if __name__ == '__main__':
    unittest.main()
