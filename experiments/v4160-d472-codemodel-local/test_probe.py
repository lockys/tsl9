#!/usr/bin/env python3
import copy
import importlib.util
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('probe', HERE / 'probe.py')
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)

class Tests(unittest.TestCase):
    def prepared_inputs(self, directory):
        manifest = p.MANIFEST.read_bytes()
        candidate = p.CANDIDATE.read_bytes()
        self.assertEqual(p.digest(manifest), p.PINS[p.MANIFEST])
        self.assertEqual(p.digest(candidate), p.PINS[p.CANDIDATE])
        src = Path(directory) / 'leaf.c'
        src.write_bytes(candidate)
        env = {'PATH': str(p.TOOLDIR.resolve()), 'TEMP': directory, 'TMP': directory}
        if os.name == 'nt':
            self.assertTrue(os.environ.get('SystemRoot'))
            env['SystemRoot'] = os.environ['SystemRoot']
        return p.profile(manifest)['c'], src, env, candidate

    def test_profile_guards(self):
        m = json.loads(p.MANIFEST.read_bytes())
        p.profile(json.dumps(m).encode())
        bad = copy.deepcopy(m)
        next(u for u in bad['native_units'] if u['name'] == 'state-leaf-reads')['profile'] = 'wrong'
        with self.assertRaises(ValueError): p.profile(json.dumps(bad).encode())
        bad = copy.deepcopy(m)
        next(f for f in bad['files'] if f['destination'] == 'src/native/receive/state_leaf_reads.c')['sha256'] = '0'*64
        with self.assertRaises(ValueError): p.profile(json.dumps(bad).encode())

    def test_empty_error_has_exception_type(self):
        result = p.error_result(StopIteration())
        self.assertEqual(result['error'], '')
        self.assertEqual(result['error_type'], 'StopIteration')
        self.assertEqual(result['status'], 'ERROR_FAIL_CLOSED')
        self.assertIs(result['passed'], False)

    def test_missing_tool_fails_closed(self):
        for path, expected in p.PINS.items():
            self.assertEqual(p.digest(path.read_bytes()), expected)
        with tempfile.TemporaryDirectory() as d:
            env = {'TSL9_NDK_BIN': d, 'TEMP': d, 'TMP': d}
            if os.name == 'nt':
                env['SystemRoot'] = os.environ['SystemRoot']
            r = subprocess.run([sys.executable, '-E', '-B', str(HERE / 'probe.py')], env=env, capture_output=True, text=True, timeout=60)
            self.assertEqual(r.returncode, 1)
            result = json.loads(r.stdout)
            self.assertEqual(result['status'], 'ERROR_FAIL_CLOSED')
            self.assertIs(result['passed'], False)
            self.assertEqual(result['error_type'], 'FileNotFoundError')
            self.assertEqual(result['errno'], 2)
            self.assertEqual(result['filename'], str(Path(d) / 'clang.exe'))

    def test_real_objects_and_mutations(self):
        clang = p.TOOLDIR.resolve() / 'clang.exe'
        self.assertEqual(p.digest(clang.read_bytes()), p.TOOLS['clang.exe'])
        with tempfile.TemporaryDirectory() as d:
            flags, src, env, candidate = self.prepared_inputs(d)
            for variant in ('A', 'B'):
                obj = Path(d) / (variant + '.o')
                cmd = [str(clang), *flags, *([] if variant == 'A' else ['-mcmodel=medany', '-fno-pic']), '-c', str(src), '-o', str(obj)]
                self.assertEqual(src.read_bytes(), candidate)
                subprocess.run(cmd, check=True, capture_output=True, timeout=30, cwd=d, env=env)
                self.assertEqual(src.read_bytes(), candidate)
                data = obj.read_bytes()
                p.elf(data, 1, variant)
                with self.assertRaises(ValueError): p.elf(data, 1, 'B' if variant == 'A' else 'A')
                h = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
                sections = [struct.unpack_from('<10I', data, h[6]+40*i) for i in range(h[12])]
                rel = next(s for s in sections if s[1] == 4)
                ti, symtab = next((i, s) for i, s in enumerate(sections) if s[1] == 2)
                for boundary in (0, symtab[7] - 1, symtab[7] + 1, symtab[5] // 16 + 1):
                    bad = bytearray(data)
                    struct.pack_into('<I', bad, h[6] + 40 * ti + 28, boundary)
                    with self.assertRaisesRegex(ValueError, 'symbol table local partition'): p.elf(bad, 1, variant)
                bad = bytearray(data); bad[symtab[4] + 16 * symtab[7] + 12] &= 0x0f
                with self.assertRaisesRegex(ValueError, 'symbol table local partition'): p.elf(bad, 1, variant)
                strings = sections[symtab[6]]
                marker = data.find(b'$x.', strings[4], strings[4] + strings[5])
                self.assertNotEqual(marker, -1)
                bad = bytearray(data); bad[marker + 1] = ord('d')
                with self.assertRaisesRegex(ValueError, 'leaf data mapping symbol'): p.elf(bad, 1, variant)
                for record in (rel[4], rel[4] + 12):
                    for field in (0, 4, 5, 8):  # offset, type, symbol index, addend
                        with self.subTest(variant=variant, record=record, field=field):
                            bad = bytearray(data); bad[record + field] ^= 1
                            with self.assertRaises(ValueError): p.elf(bad, 1, variant)
                    # Symbol zero exists but is not the required relocation target.
                    bad = bytearray(data)
                    info = struct.unpack_from('<I', data, record + 4)[0]
                    struct.pack_into('<I', bad, record + 4, info & 0xff)
                    with self.assertRaisesRegex(ValueError, '^relocation identity$'):
                        p.elf(bad, 1, variant)
                    # The alternate offset is inside the same leaf but is wrong.
                    bad = bytearray(data)
                    pos = struct.unpack_from('<I', data, record)[0]
                    struct.pack_into('<I', bad, record, 4 if pos == 0 else 0)
                    with self.assertRaisesRegex(ValueError, '^relocation identity$'):
                        p.elf(bad, 1, variant)
                bad = bytearray(data); bad[18] = 0
                with self.assertRaises(ValueError): p.elf(bad, 1, variant)
                with self.assertRaises((ValueError, struct.error)): p.elf(data[:60], 1, variant)

    def test_pinned_input_mutation(self):
        with tempfile.TemporaryDirectory() as d:
            candidate = Path(d) / 'leaf.c'
            candidate.write_bytes(p.CANDIDATE.read_bytes() + b'\n')
            pins = dict(p.PINS)
            pins[candidate] = pins.pop(p.CANDIDATE)
            with mock.patch.object(p, 'PINS', pins):
                with self.assertRaisesRegex(ValueError, 'input digest mismatch'): p.main()

    def test_linked_placement_mutations(self):
        clang = p.TOOLDIR.resolve() / 'clang.exe'
        linker = p.TOOLDIR.resolve() / 'ld.lld.exe'
        for tool in (clang, linker):
            self.assertEqual(p.digest(tool.read_bytes()), p.TOOLS[tool.name])
        prior = importlib.util.module_from_spec(importlib.util.spec_from_loader('prior', loader=None))
        source = p.PRIOR.read_bytes()
        self.assertEqual(p.digest(source), p.PINS[p.PRIOR])
        prior.__file__ = str(p.PRIOR)
        exec(compile(source, str(p.PRIOR), 'exec'), prior.__dict__)
        with tempfile.TemporaryDirectory() as d:
            obj, script, out = (Path(d) / x for x in ('leaf.o', 'layout.ld', 'leaf.elf'))
            flags, src, env, candidate = self.prepared_inputs(d)
            self.assertEqual(src.read_bytes(), candidate)
            subprocess.run([str(clang), *flags, '-c', str(src), '-o', str(obj)], check=True, capture_output=True, timeout=30, cwd=d, env=env)
            self.assertEqual(src.read_bytes(), candidate)
            script.write_text('witness = 0x2000bf62; SECTIONS { .leaf 0xd472 : { KEEP(*(.leaf)) } }', encoding='ascii')
            subprocess.run([str(linker), '--no-relax', '-T', str(script), '-o', str(out), str(obj)], check=True, capture_output=True, timeout=30, cwd=d, env=env)
            data = out.read_bytes()
            index, _ = prior.elf(data, 2)
            p.elf(data, 2)
            h = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
            bad = bytearray(data)
            struct.pack_into('<I', bad, h[6] + 40 * index + 12, 0xd474)
            with self.assertRaises(ValueError): p.elf(bad, 2)
            with self.assertRaises(ValueError): prior.elf(bad, 2)
            sections = [struct.unpack_from('<10I', data, h[6] + 40 * i) for i in range(h[12])]
            symtab = next(s for s in sections if s[1] == 2)
            strings = sections[symtab[6]]
            for n in range(symtab[5] // 16):
                off = symtab[4] + 16 * n
                name = struct.unpack_from('<I', data, off)[0] + strings[4]
                if data[name:name + 5] == b'leaf\0': break
            else: self.fail('leaf symbol missing')
            bad = bytearray(data); struct.pack_into('<I', bad, off + 4, 0xd474)
            with self.assertRaisesRegex(ValueError, 'leaf symbol'): p.elf(bad, 2)
            loads = [h[5] + 32 * i for i in range(h[10]) if struct.unpack_from('<I', data, h[5] + 32 * i)[0] == 1]
            self.assertTrue(loads)
            bad = bytearray(data)
            for off in loads: struct.pack_into('<I', bad, off + 24, 6)
            p.elf(bad, 2)  # Placement in a load segment is checked by the pinned validator.
            with self.assertRaisesRegex(ValueError, 'leaf RX mapping'): prior.elf(bad, 2)

    def test_temporary_candidate_mutation_fails(self):
        original = p.run_cmd
        def mutate_after_compile(cmd, cwd, env):
            result = original(cmd, cwd, env)
            if '-c' in cmd:
                (cwd / 'leaf.c').write_bytes(b'changed')
            return result
        with mock.patch.object(p, 'run_cmd', side_effect=mutate_after_compile) as run:
            with self.assertRaisesRegex(ValueError, 'temporary candidate changed'):
                p.main()
            self.assertFalse(any('--no-relax' in call.args[0] for call in run.call_args_list))

    def test_precompile_temporary_candidate_mutation_fails(self):
        original = p.run_cmd
        links = 0
        def mutate_between_builds(cmd, cwd, env):
            nonlocal links
            result = original(cmd, cwd, env)
            if '--no-relax' in cmd:
                links += 1
                if links == 2:
                    (cwd / 'leaf.c').write_bytes(b'changed')
            return result
        with mock.patch.object(p, 'run_cmd', side_effect=mutate_between_builds) as run:
            with self.assertRaisesRegex(ValueError, 'temporary candidate changed'):
                p.main()
            self.assertEqual(sum('-c' in call.args[0] for call in run.call_args_list), 1)
        self.assertEqual(links, 2)

    def test_final_temporary_candidate_mutation_fails(self):
        original = p.run_cmd
        links = 0
        def mutate_after_last_link(cmd, cwd, env):
            nonlocal links
            result = original(cmd, cwd, env)
            if '--no-relax' in cmd:
                links += 1
                if links == 8:
                    (cwd / 'leaf.c').write_bytes(b'changed')
            return result
        with mock.patch.object(p, 'run_cmd', side_effect=mutate_after_last_link):
            with self.assertRaisesRegex(ValueError, 'temporary candidate changed'):
                p.main()
        self.assertEqual(links, 8)

    def test_second_link_missing_output_fails_closed(self):
        original = p.run_cmd
        links = 0
        missing = []
        def skip_second_link(cmd, cwd, env):
            nonlocal links
            if '--no-relax' in cmd:
                links += 1
                if links == 2:
                    out = cmd[cmd.index('-o') + 1]
                    self.assertFalse(out.exists())
                    missing.append(out)
                    return ''
            return original(cmd, cwd, env)
        with mock.patch.object(p, 'run_cmd', side_effect=skip_second_link):
            with self.assertRaises(FileNotFoundError) as caught:
                p.main()
        self.assertEqual(links, 2)
        self.assertEqual(Path(caught.exception.filename), missing[0])
        result = p.error_result(caught.exception)
        self.assertEqual(result['status'], 'ERROR_FAIL_CLOSED')
        self.assertIs(result['passed'], False)
        self.assertEqual(result['errno'], 2)
        self.assertEqual(Path(result['filename']), missing[0])
        self.assertEqual(result['error'], str(caught.exception))

    def test_fresh_end_to_end(self):
        original = p.run_cmd
        scripts = []
        def spy(cmd, cwd, env):
            if '--no-relax' in cmd:
                scripts.append((cwd / 'layout.ld').read_text(encoding='ascii'))
            return original(cmd, cwd, env)
        with mock.patch.object(p, 'run_cmd', side_effect=spy) as run:
            result = p.main()
        self.assertEqual(len(run.call_args_list), 14)
        for call in run.call_args_list:
            cmd, cwd, env = call.args
            self.assertIn(Path(cmd[0]), {p.TOOLDIR.resolve() / 'clang.exe', p.TOOLDIR.resolve() / 'ld.lld.exe'})
            self.assertTrue(Path(cmd[0]).is_absolute())
            self.assertEqual(set(env), {'PATH', 'TEMP', 'TMP'} | ({'SystemRoot'} if os.name == 'nt' else set()))
            self.assertEqual(env['PATH'], str(p.TOOLDIR.resolve()))
            self.assertEqual(env['TEMP'], str(cwd))
            self.assertEqual(env['TMP'], str(cwd))
        cwd = run.call_args_list[0].args[1]
        clang = p.TOOLDIR.resolve() / 'clang.exe'
        linker = p.TOOLDIR.resolve() / 'ld.lld.exe'
        flags = p.profile(p.MANIFEST.read_bytes())
        expected_commands = [[clang, '--version'], [linker, '--version']]
        for language in ('c', 'cpp'):
            for variant in ('A', 'B'):
                obj = cwd / (language + variant + '.o')
                extra = [] if variant == 'A' else ['-mcmodel=medany', '-fno-pic']
                expected_commands.append([clang, *flags[language], *extra, '-c', cwd / 'leaf.c', '-o', obj])
                for address in (0x2000bf62, 0x2000bf64):
                    out = cwd / (language + variant + '-' + hex(address) + '.elf')
                    expected_commands.append([linker, '--no-relax', '-T', cwd / 'layout.ld', '-o', out, obj])
        self.assertEqual([call.args[0] for call in run.call_args_list], expected_commands)
        self.assertEqual(scripts, [
            'witness = 0x%x; SECTIONS { .leaf 0xd472 : { KEEP(*(.leaf)) } }' % address
            for _ in range(4) for address in (0x2000bf62, 0x2000bf64)
        ])
        self.assertEqual(result['status'], 'INCOMPLETE_FAIL_CLOSED')
        self.assertIs(result['passed'], False)
        self.assertEqual(result['reference_hex'], '17f5ff1f035505af8280')
        self.assertEqual(len(result['cases']), 4)
        self.assertEqual({(row['language'], row['variant']) for row in result['cases']},
                         {('c', 'A'), ('c', 'B'), ('cpp', 'A'), ('cpp', 'B')})
        expected = {'A':['37c50020035525f68280','37c50020035545f68280'],
                    'B':['17f5ff1f035505af8280','17f5ff1f035525af8280']}
        for row in result['cases']:
            self.assertEqual([x['witness'] for x in row['links']], ['0x2000bf62', '0x2000bf64'])
            self.assertEqual([x['hex'] for x in row['links']], expected[row['variant']])
            self.assertEqual([x['matches_reference'] for x in row['links']], [row['variant'] == 'B', False])

if __name__ == '__main__': unittest.main()
