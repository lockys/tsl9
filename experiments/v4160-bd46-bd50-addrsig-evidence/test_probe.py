#!/usr/bin/env python3
"""Fresh compiler integration plus in-memory mutations; no other experiment required."""
import copy
import contextlib
import io
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

P = runpy.run_path(str(Path(__file__).with_name('probe.py')))


def run_verified_pair(test, work, data, spec, ELF, tool=None, runtime_bin=None):
    tool = tool or P['TOOL']
    calls = []
    def runner(cmd, **kw):
        key = tuple(Path(cmd[-1]).stem.split('-'))
        lang, form = key
        test.assertEqual(cmd, [str(tool), '--no-default-config', *spec['flags'][lang], '-H', '-c', str(work / (form + '.c')), '-o', str(work / (lang + '-' + form + '.o'))])
        test.assertEqual(kw['cwd'], work)
        if runtime_bin is not None:
            env = dict(kw['env'])
            system_root = env['SYSTEMROOT']
            env['PATH'] = os.pathsep.join((str(runtime_bin), str(Path(system_root) / 'System32'), system_root))
            kw['env'] = env
            test.assertEqual(kw['env']['PATH'].split(os.pathsep)[0], str(runtime_bin))
        calls.append((cmd[:], kw))
        return P['checked_run'](cmd, **kw)
    P['compile_pair'](work, data, spec, ELF, runner)
    test.assertEqual(len(calls), 4)
    test.assertEqual([Path(cmd[-1]).stem for cmd, _ in calls],
                     [l + '-' + f for l in ('c', 'cpp') for f in ('original', 'split')])
    return calls


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix='addrsig-tests-')
        cls.work = Path(cls.tmp.name)
        cls.data, cls.spec, cls.ELF = P['snapshot_inputs']()
        with contextlib.redirect_stdout(io.StringIO()):
            run_verified_pair(unittest.TestCase(), cls.work, cls.data, cls.spec, cls.ELF)
        cls.raw = {(lang, form): (cls.work / (lang + '-' + form + '.o')).read_bytes()
                   for lang in ('c', 'cpp') for form in ('original', 'split')}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def pair(self, lang='c'):
        return [self.ELF(self.raw[lang, f]) for f in ('original', 'split')]

    def reject(self, pair):
        with self.assertRaises(ValueError):
            P['compare'](*pair)

    def change_data(self, e, pos, value):
        s = e.section('.llvm_addrsig')
        raw = bytearray(e.raw)
        raw[s['offset'] + pos] = value
        e.raw = bytes(raw)

    def test_real_both_languages(self):
        for lang in ('c', 'cpp'):
            a, b = P['compare'](*self.pair(lang))
            self.assertEqual((len(a['entries']), len(b['entries'])), (33, 31))
            self.assertTrue(all(len(x['uleb']) == 2 for r in (a, b) for x in r['entries']))

    def test_decoder(self):
        decode = P['decode']
        self.assertEqual(decode(bytes.fromhex('018001ffffffff0f'), 0x100000000), [(1, '01'), (128, '8001'), (0xffffffff, 'ffffffff0f')])
        for raw, count in ((b'\x80', 1000), (bytes.fromhex('ffffffff10'), 0x100000001),
                           (bytes.fromhex('808080808000'), 0x100000001),
                           (b'\x00', 10), (b'\x05', 5), (b'\x81\x00', 10),
                           (b'\x80\x80\x00', 10)):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                decode(raw, count)

    def test_section_required_even_both_missing_or_renamed(self):
        for mutation in ('missing', 'name_and_type', 'name', 'type', 'link', 'flags', 'info', 'align', 'entsize', 'address'):
            with self.subTest(mutation=mutation):
                pair = self.pair()
                for e in pair:
                    s = e.section('.llvm_addrsig')
                    if mutation == 'missing': e.sections.remove(s)
                    elif mutation == 'name_and_type': s['name'] = '.other'; s['type'] = 1
                    elif mutation == 'name': s['name'] = '.other'
                    elif mutation == 'type': s['type'] = 1
                    elif mutation == 'link': s['link'] = 0
                    else: s[mutation] ^= 1
                self.reject(pair)

    def test_symbols_order_duplicate_bounds(self):
        for form in (0, 1):
            for mutation in ('duplicate', 'reorder', 'out_of_range', 'truncated', 'nonminimal', 'zero', 'subject_index', 'kind', 'owner', 'size', 'name', 'visibility', 'duplicate_name', 'retained_alignment'):
                with self.subTest(form=form, mutation=mutation):
                    pair = self.pair(); e = pair[form]; sec = e.section('.llvm_addrsig')
                    base = 2 if form == 0 else 0
                    raw = e.data(sec)
                    if mutation == 'duplicate': self.change_data(e, base + 1, raw[base])
                    elif mutation == 'reorder':
                        self.change_data(e, base, raw[base + 1]); self.change_data(e, base + 1, raw[base])
                    elif mutation == 'out_of_range': self.change_data(e, base, len(e.symbols))
                    elif mutation == 'truncated': self.change_data(e, len(raw) - 1, 0x80)
                    elif mutation == 'nonminimal': self.change_data(e, base, 0x80); self.change_data(e, base + 1, 0)
                    elif mutation == 'zero': self.change_data(e, base, 0)
                    else:
                        s = e.symbols[raw[base]]
                        if mutation == 'subject_index': s['index'] += 1
                        elif mutation == 'kind': s['info'] = 0x10
                        elif mutation == 'owner': s['section'] = 0
                        elif mutation == 'size': s['size'] += 1
                        elif mutation == 'name': s['name'] += '_x'
                        elif mutation == 'visibility': s['other'] = 1
                        elif mutation == 'duplicate_name': e.symbols[-1]['name'] = s['name']
                        elif mutation == 'retained_alignment': e.sections[s['section']]['align'] *= 2
                    self.reject(pair)

    def test_original_leaf_and_split_undefined(self):
        for n in P['LEAF_NAMES']:
            for mutation in ('leaf_bytes', 'leaf_size', 'leaf_owner', 'split_func', 'split_defined', 'split_other'):
                with self.subTest(name=n, mutation=mutation):
                    pair = self.pair(); a, b = pair
                    original = next(s for s in a.symbols if s['name'] == n)
                    split = next(s for s in b.symbols if s['name'] == n)
                    if mutation == 'leaf_bytes':
                        sec = a.sections[original['section']]; raw = bytearray(a.raw); raw[sec['offset']] ^= 1; a.raw = bytes(raw)
                    elif mutation == 'leaf_size': original['size'] -= 1
                    elif mutation == 'leaf_owner': original['section'] = 0
                    elif mutation == 'split_func': split['info'] = 0x12
                    elif mutation == 'split_defined': split['section'] = 1
                    else: split['other'] = 1
                    self.reject(pair)

    def test_compile_failure_all_four(self):
        for fail in self.raw:
            with self.subTest(fail=fail), tempfile.TemporaryDirectory() as tmp:
                calls = []
                def runner(cmd, **kw):
                    obj = Path(cmd[-1]); key = tuple(obj.stem.split('-')); calls.append((key, cmd, kw))
                    if key == fail: raise ValueError('synthetic build failure')
                    obj.write_bytes(self.raw[key])
                    return '. ' + str(P['TOOL'].parent.parent / 'lib/clang/18/include/stdint.h') + '\n'
                with contextlib.redirect_stdout(io.StringIO()), self.assertRaisesRegex(ValueError, 'synthetic build failure'):
                    P['compile_pair'](Path(tmp), self.data, self.spec, self.ELF, runner)
                self.assertEqual([x[0] for x in calls], [(l, f) for l in ('c', 'cpp') for f in ('original', 'split')])
                for (lang, form), cmd, kw in calls:
                    self.assertEqual(cmd, [str(P['TOOL']), '--no-default-config', *self.spec['flags'][lang], '-H', '-c', str(Path(tmp) / (form + '.c')), '-o', str(Path(tmp) / (lang + '-' + form + '.o'))])
                    self.assertEqual(kw['cwd'], Path(tmp))

    def test_compiler_exit_and_source_pin(self):
        with mock.patch('subprocess.run', return_value=mock.Mock(returncode=3221225781, stdout='out', stderr='error')):
            with self.assertRaisesRegex(ValueError, r'exit code 3221225781, hex 0xC0000135.*compiler.*\nstdout:\nout\nstderr:\nerror'):
                P['checked_run'](['compiler'])
        with self.assertRaises(ValueError): P['split_source'](self.data[P['SRC']] + b'\n')

    def test_exact_source_split_and_block_guards(self):
        raw = self.data[P['SRC']]
        blocks = P['BLOCKS']
        self.assertTrue(all(raw.count(b) == 1 for b in blocks))
        expected = raw.replace(blocks[0], b'', 1).replace(blocks[1], b'', 1)
        self.assertEqual(P['split_source'](raw), expected)
        g = P['split_source'].__globals__
        for block in blocks:
            for damaged in (raw.replace(block, b'', 1), raw + block, raw.replace(block, block + b'X', 1).replace(block, block[:-2] + b'XX', 1)):
                with self.subTest(block=block[:40], damaged=len(damaged)), mock.patch.dict(g, {'digest': lambda _: P['PINS'][P['SRC']]}):
                    with self.assertRaisesRegex(ValueError, 'complete leaf block not unique'):
                        P['split_source'](damaged)

    def test_manifest_uniqueness_and_profile(self):
        g = P['snapshot_inputs'].__globals__
        for kind in ('source_dup', 'build_dup', 'unit_dup', 'flags', 'profile'):
            data = dict(self.data)
            source = json.loads(data['src/source-manifest.json'])
            build = json.loads(data['src/source-build-manifest.json'])
            if kind == 'source_dup': source['files'].append(copy.deepcopy(next(x for x in source['files'] if x.get('destination') == P['SRC'])))
            if kind == 'build_dup': build['files'].append(copy.deepcopy(next(x for x in build['files'] if x.get('destination') == P['SRC'])))
            if kind == 'unit_dup': build['native_units'].append(copy.deepcopy(next(x for x in build['native_units'] if x.get('curated_unit') == P['SRC'])))
            if kind == 'flags': build['code_profiles'][self.spec['profile']]['c'].append('-DCHANGED')
            if kind == 'profile': next(x for x in build['native_units'] if x.get('curated_unit') == P['SRC'])['profile'] = 'changed'
            data['src/source-manifest.json'] = json.dumps(source).encode()
            data['src/source-build-manifest.json'] = json.dumps(build).encode()
            def fake_pinned(path, expected):
                try: return data[path.relative_to(P['ROOT']).as_posix()]
                except (ValueError, KeyError): return b''
            with self.subTest(kind=kind), mock.patch.dict(g, {'pinned': fake_pinned}):
                with self.assertRaisesRegex(ValueError, 'manifest uniqueness' if 'dup' in kind else 'profile flags'):
                    P['snapshot_inputs']()

    def test_uleb_all_boundaries(self):
        decode = P['decode']
        def encode(n):
            out = bytearray()
            while n >= 128:
                out.append((n & 127) | 128); n >>= 7
            out.append(n)
            return bytes(out)
        for n in (1, 127, 128, 16383, 16384, (1 << 21)-1, 1 << 21, (1 << 28)-1, 1 << 28, 0xffffffff):
            raw = encode(n)
            with self.subTest(n=n):
                self.assertEqual(decode(raw, 0x100000000), [(n, raw.hex())])
                for end in range(1, len(raw)):
                    with self.assertRaisesRegex(ValueError, 'truncated'): decode(raw[:end], 0x100000000)
                with self.assertRaises(ValueError): decode(raw[:-1] + bytes([raw[-1] | 128, 0]), 0x100000000)
        with self.assertRaisesRegex(ValueError, 'overflow'): decode(bytes.fromhex('ffffffff10'), 0x100000001)

    def test_both_and_single_invariants(self):
        for sides in ((0,), (1,), (0, 1)):
            for mutation in ('empty', 'et_rel', 'program_headers', 'boundary', 'symtab_flags', 'symtab_address', 'symtab_align', 'null_name', 'null_index', 'null_value', 'null_size', 'null_info', 'null_other', 'null_section', 'subject_link', 'subject_info', 'addrsig_address', 'addrsig_flags'):
                with self.subTest(sides=sides, mutation=mutation):
                    pair = self.pair()
                    for side in sides:
                        e = pair[side]; tab = e.section('.symtab'); sec = e.section('.llvm_addrsig')
                        if mutation == 'empty': sec['size'] = 0
                        elif mutation == 'et_rel': e.header[0] = 2
                        elif mutation == 'program_headers': e.program_headers.append([0]*8)
                        elif mutation == 'boundary': tab['info'] = 0
                        elif mutation.startswith('symtab_'): tab[mutation[7:]] ^= 1
                        elif mutation.startswith('null_'):
                            key = mutation[5:]; e.symbols[0][key] = 'x' if key == 'name' else 1
                        elif mutation.startswith('subject_'):
                            index = P['decode'](e.data(sec), len(e.symbols))[2 if side == 0 else 0][0]
                            e.sections[e.symbols[index]['section']][mutation[8:]] = 1
                        else: sec[mutation[8:]] ^= 1
                    self.reject(pair)

    def test_raw_header_validation(self):
        for sides in ((0,), (1,), (0, 1)):
            for offset in (0, 4, 5, 6, 18, 20, 40, 46):
                with self.subTest(sides=sides, offset=offset):
                    objects = [bytearray(self.raw['c', form]) for form in ('original', 'split')]
                    for side in sides: objects[side][offset] ^= 0xff
                    with self.assertRaises(ValueError):
                        P['compare'](*(self.ELF(bytes(raw)) for raw in objects))

    def test_raw_null_symbol_all_bytes(self):
        for sides in ((0,), (1,), (0, 1)):
            for offset in range(16):
                with self.subTest(sides=sides, offset=offset):
                    pair = self.pair()
                    for side in sides:
                        e = pair[side]; data = bytearray(e.raw)
                        data[e.section('.symtab')['offset'] + offset] ^= 1
                        e.raw = bytes(data)
                    self.reject(pair)

    def test_include_trace_and_polluted_environment(self):
        expected = str(P['TOOL'].parent.parent / 'lib/clang/18/include/stdint.h')
        for trace in ('', '. evil/stdint.h\n', '. ' + expected + '\n. evil.h\n'):
            with self.subTest(trace=trace), self.assertRaisesRegex(ValueError, 'include trace'):
                P['check_includes'](trace, self.spec)
        with tempfile.TemporaryDirectory(prefix='polluted-') as tmp:
            root = Path(tmp); (root / 'stdint.h').write_text('#error polluted include selected\n')
            pollution = {k: str(root) for k in P['CLEARED_ENV']}
            with mock.patch.dict(os.environ, pollution), contextlib.redirect_stdout(io.StringIO()):
                run_verified_pair(self, root, self.data, self.spec, self.ELF)
            for key, raw in self.raw.items():
                self.assertEqual((root / ('-'.join(key) + '.o')).read_bytes(), raw)

    def test_default_config_is_ignored(self):
        # Only copied-compiler subprocesses get a minimal PATH with the installed
        # compiler's bin first. Never write next to that compiler.
        runtime_bin = P['TOOL'].parent
        with tempfile.TemporaryDirectory(prefix='clang-config-control-') as tmp:
            root = Path(tmp)
            tool = root / 'tool/bin/clang.exe'
            tool.parent.mkdir(parents=True)
            shutil.copyfile(P['TOOL'], tool)
            self.assertEqual(P['digest'](tool.read_bytes()), P['CLANG_SHA'])
            header = root / 'tool/lib/clang/18/include/stdint.h'
            header.parent.mkdir(parents=True)
            shutil.copyfile(P['TOOL'].parent.parent / 'lib/clang/18/include/stdint.h', header)
            self.assertEqual(P['digest'](header.read_bytes()), self.spec['stdint_sha256'])
            work = root / 'work'
            work.mkdir()
            with mock.patch.dict(P['compile_pair'].__globals__, {'TOOL': tool}), contextlib.redirect_stdout(io.StringIO()):
                calls = run_verified_pair(self, work, self.data, self.spec, self.ELF, tool, runtime_bin)
                baseline = {key: (work / ('-'.join(key) + '.o')).read_bytes() for key in self.raw}
                self.assertEqual(baseline, self.raw)
                # Same unsuppressed commands must succeed before the cfg is created.
                for cmd, kw in calls:
                    self.assertEqual(cmd[1], '--no-default-config')
                    P['checked_run'](cmd[:1] + cmd[2:], **kw)
                for key, raw in baseline.items():
                    self.assertEqual((work / ('-'.join(key) + '.o')).read_bytes(), raw)
                (tool.parent / 'clang.cfg').write_text('--definitely-invalid-clang-option\n', encoding='utf-8')
                for cmd, kw in calls:
                    control = cmd[:1] + cmd[2:]
                    self.assertEqual(cmd[1], '--no-default-config')
                    proc = subprocess.run(control, capture_output=True, text=True, timeout=120, **kw)
                    self.assertNotEqual(proc.returncode, 0)
                    self.assertIn('--definitely-invalid-clang-option', proc.stderr)
                run_verified_pair(self, work, self.data, self.spec, self.ELF, tool, runtime_bin)
                for key, raw in baseline.items():
                    self.assertEqual((work / ('-'.join(key) + '.o')).read_bytes(), raw)

    def test_spec_reader_path_guard(self):
        data = dict(self.data)
        spec = json.loads(data[P['SPEC']])
        self.assertEqual(spec['reader'], P['READER'])
        spec['reader'] = 'experiments/v4160-bd46-bd50-addrsig-evidence/elf_reader-v4.py'
        data[P['SPEC']] = json.dumps(spec).encode()
        def fake_pinned(path, expected):
            try: return data[path.relative_to(P['ROOT']).as_posix()]
            except (ValueError, KeyError): return b''
        with mock.patch.dict(P['snapshot_inputs'].__globals__, {'pinned': fake_pinned}):
            with self.assertRaisesRegex(ValueError, 'spec reader path'):
                P['snapshot_inputs']()

    def test_cli_and_real_subprocess_failure(self):
        for optimized in (False, True):
            flags = ['-B'] + (['-O'] if optimized else [])
            for script in ('probe.py', 'test_probe.py'):
                proc = subprocess.run([sys.executable, *flags, str(Path(__file__).with_name(script)), '--unknown'], capture_output=True, text=True, timeout=120)
                self.assertNotEqual(proc.returncode, 0, (script, optimized))
                self.assertIn('no arguments accepted', proc.stderr)
            code = 'import runpy; p=runpy.run_path(' + repr(str(Path(__file__).with_name('probe.py'))) + '); p["checked_run"]([' + repr(str(P['TOOL'])) + ', "--definitely-invalid-clang-option"])'
            proc = subprocess.run([sys.executable, *flags, '-c', code], capture_output=True, text=True, timeout=120)
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn('compiler failed', proc.stderr)
        with self.assertRaisesRegex(ValueError, 'compiler failed'):
            P['checked_run']([str(P['TOOL']), '--definitely-invalid-clang-option'])

    def test_runner_rejects_empty_and_unknown(self):
        with contextlib.redirect_stderr(io.StringIO()) as output:
            self.assertNotEqual(run_tests([], lambda: unittest.TestSuite()), 0)
            self.assertIn('empty suite', output.getvalue())
            self.assertNotEqual(run_tests(['--unknown'], lambda: self.fail('must not load')), 0)


def run_tests(argv, suite_factory=None):
    if argv:
        print('FAIL: no arguments accepted', file=sys.stderr)
        return 2
    suite = (suite_factory or (lambda: unittest.defaultTestLoader.loadTestsFromTestCase(Evidence)))()
    if not suite.countTestCases():
        print('FAIL: empty suite', file=sys.stderr)
        return 1
    return 0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1


if __name__ == '__main__':
    sys.exit(run_tests(sys.argv[1:]))
