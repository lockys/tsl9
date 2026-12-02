"""Offline diagnostic checks; do not execute target instructions."""
import importlib.util
import json
import os
import copy
import struct
from pathlib import Path
import subprocess
import sys
import tempfile
import types
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('d048_probe', HERE / 'probe.py')
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


class DiagnosticTests(unittest.TestCase):
    def test_ndk_override_keeps_executable_pins(self):
        with tempfile.TemporaryDirectory() as directory:
            env = dict(os.environ, TSL9_NDK_BIN=directory)
            script = ("import json, runpy, sys; "
                      "d = runpy.run_path(sys.argv[1]); "
                      "print(json.dumps([[str(k), v] for k, v in d['PINS'].items()]))")
            run = subprocess.run([sys.executable, '-B', '-c', script, str(HERE / 'probe.py')],
                                 env=env, capture_output=True, text=True, check=True)
            pins = json.loads(run.stdout)
            self.assertEqual(pins, [
                [str(Path(directory) / 'clang.exe'), '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6'],
                [str(Path(directory) / 'ld.lld.exe'), 'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f']])
            self.assertFalse((Path(directory) / 'clang.exe').exists())
            env['TSL9_NDK_BIN'] = '.'
            relative = subprocess.run([sys.executable, '-B', '-c', script, str(HERE / 'probe.py')],
                                      cwd=directory, env=env, capture_output=True, text=True, check=True)
            self.assertEqual(json.loads(relative.stdout), pins)
            env['TSL9_NDK_BIN'] = ''
            empty = subprocess.run([sys.executable, '-B', '-c', script, str(HERE / 'probe.py')],
                                   env=env, capture_output=True, text=True)
            self.assertNotEqual(empty.returncode, 0)
            self.assertIn('TSL9_NDK_BIN must not be empty', empty.stderr)
            fake = Path(directory) / 'clang.exe'
            fake.write_bytes(b'not the pinned executable')
            with mock.patch.object(probe, 'PINS', {fake: pins[0][1]}), \
                 mock.patch.object(probe.subprocess, 'run') as execute:
                with self.assertRaisesRegex(ValueError, 'tool digest mismatch'):
                    probe.main()
                execute.assert_not_called()

    def test_missing_tool_is_not_a_completed_diagnostic(self):
        with tempfile.TemporaryDirectory() as directory:
            env = dict(os.environ, TSL9_NDK_BIN=directory)
            flags = ['-O'] if sys.flags.optimize else []
            run = subprocess.run([sys.executable, *flags, '-B', str(HERE / 'probe.py')],
                                 env=env, capture_output=True, text=True)
            self.assertEqual(run.returncode, 1)
            self.assertEqual(run.stdout, '')
            self.assertIn('FileNotFoundError', run.stderr)

    def test_missing_second_carrier_output_cannot_reuse_first(self):
        run = subprocess.run
        carrier_compiles = 0
        missing_at_link = []

        def skip_second_carrier(args, **kwargs):
            nonlocal carrier_compiles
            if any(str(arg).endswith('reset_data.c') for arg in args):
                carrier_compiles += 1
                if carrier_compiles == 2:
                    return subprocess.CompletedProcess(args, 0, b'', b'')
            if carrier_compiles == 2:
                for arg in args:
                    if str(arg).endswith('carrier.o'):
                        missing_at_link.append(not Path(arg).exists())
            return run(args, **kwargs)

        with mock.patch.object(probe.subprocess, 'run', side_effect=skip_second_carrier):
            with self.assertRaises(subprocess.CalledProcessError) as failure:
                probe.main()
        self.assertEqual(carrier_compiles, 2)
        self.assertEqual(missing_at_link, [True])
        self.assertTrue(any(str(arg).endswith('carrier.o') for arg in failure.exception.cmd))

    def test_carrier_controls_and_relocations(self):
        flags = ['-O'] if sys.flags.optimize else []
        run = subprocess.run([sys.executable, *flags, '-B', str(HERE / 'probe.py')], capture_output=True, text=True)
        self.assertEqual(run.returncode, 2, run.stderr)
        data = json.loads(run.stdout)
        self.assertEqual(data['status'], 'INCOMPLETE_FAIL_CLOSED')
        self.assertEqual(len(data['cases']), 14)
        self.assertEqual(data['reference'], '17f5ff1f0345d5ef8280')
        ordinary = [row for row in data['cases'] if isinstance(row['variant'], int)]
        self.assertEqual([(r['language'], r['variant'], r['bytes'], r['match']) for r in ordinary],
                         [(language, variant, '37c50020034555f48280', False)
                          for language in ('c', 'cpp') for variant in (1, 2, 3)])
        absolute = [row for row in data['cases'] if row['variant'] == 'symbolic-medany-abs']
        self.assertEqual([(r['language'], r['witness'], r['bytes'], r['match']) for r in absolute],
                         [(language, witness, expected, matched)
                          for language in ('c', 'cpp')
                          for witness, expected, matched in (
                              ('0x2000bf45', '17f5ff1f0345d5ef8280', True),
                              ('0x2000bf46', '17f5ff1f0345e5ef8280', False))])
        cases = [row for row in data['cases'] if row['variant'] == 'symbolic-medany-reconstructed-carrier']
        self.assertEqual([(r['language'], r['offset'], r['match']) for r in cases],
                         [('c', '0x7f45', True), ('c', '0x7f46', False),
                          ('cpp', '0x7f45', True), ('cpp', '0x7f46', False)])
        for row in cases:
            self.assertEqual(row['ram']['type'], 8)
            self.assertEqual(row['ram']['address'], 0x20004000)
            self.assertEqual(row['ram']['size'], 35160)
            self.assertEqual(row['bytes'], '17f5ff1f0345d5ef8280' if row['offset'] == '0x7f45' else '17f5ff1f0345e5ef8280')
            self.assertEqual([(r['offset'], r['type'], r['symbol'], r['addend']) for r in row['leaf_relocations']],
                             [(0, 23, 'd048_witness', 0), (4, 24, '.Lpcrel_hi0', 0)])
            symbols = {s['name']: s for s in row['symbols']}
            self.assertEqual(set(symbols), {'d048_witness', 'tsl9_runtime_reset_ram'})
            self.assertEqual(symbols['d048_witness']['section'], row['ram']['index'])
            self.assertEqual(symbols['d048_witness']['value'], 0x20004000 + int(row['offset'], 16))

    def test_section_rejects_bad_name_table_and_nobits(self):
        data = bytearray(240)
        data[:6] = b'\x7fELF\x01\x01'
        struct.pack_into('<I', data, 32, 64)
        struct.pack_into('<HHH', data, 46, 40, 3, 1)
        struct.pack_into('<10I', data, 104, 0, 3, 0, 0, 184, 7, 0, 0, 1, 0)
        struct.pack_into('<10I', data, 144, 1, 1, 0, 0xd048, 200, 2, 0, 0, 1, 0)
        data[184:191] = b'\0.leaf\0'
        data[200:202] = b'AB'
        self.assertEqual(probe.section(data, b'.leaf'), (0xd048, b'AB'))
        for section_offset, value, error in ((108, 1, 'invalid section name table'),
                                             (124, 1000, 'invalid section name table'),
                                             (148, 8, 'section is not PROGBITS')):
            mutant = bytearray(data)
            struct.pack_into('<I', mutant, section_offset, value)
            with self.subTest(offset=section_offset), self.assertRaisesRegex(ValueError, error):
                probe.section(mutant, b'.leaf')

    def test_relocation_guard_rejects_mutated_parsed_records(self):
        class FakeElf:
            def section(self, name):
                self_name = name
                if self_name != '.text.leaf':
                    raise ValueError('unexpected section')
                return {'index': 3}
        elf = FakeElf()
        elf.symbols = [dict(index=0, name='', section=0, value=0, info=0, other=0, size=0),
                       dict(index=1, name='d048_witness', section=0, value=0, info=16, other=0, size=0),
                       dict(index=2, name='.Lpcrel_hi0', section=3, value=0, info=0, other=0, size=0)]
        elf.relocations = [dict(section=3, offset=0, type=23, symbol=1, addend=0),
                           dict(section=3, offset=4, type=24, symbol=2, addend=0)]
        self.assertEqual(len(probe.validate_leaf_relocations(elf)), 2)
        mutations = [('relocations', 0, 'offset', 2), ('relocations', 1, 'type', 23),
                     ('relocations', 1, 'symbol', 1), ('relocations', 0, 'addend', 1),
                     ('symbols', 2, 'section', 4), ('symbols', 1, 'info', 0)]
        for collection, index, field, value in mutations:
            mutant = copy.deepcopy(elf)
            getattr(mutant, collection)[index][field] = value
            with self.subTest(collection=collection, index=index, field=field), self.assertRaises(ValueError):
                probe.validate_leaf_relocations(mutant)
        mutant = copy.deepcopy(elf)
        mutant.symbols.append(dict(mutant.symbols[2], index=3))
        mutant.relocations[1]['symbol'] = 3
        with self.assertRaisesRegex(ValueError, 'leaf relocation or HI anchor mismatch'):
            probe.validate_leaf_relocations(mutant)

    def test_real_object_relocation_byte_mutations(self):
        reader_path = probe.ROOT / 'experiments/v4160-bf13-backed-release/elf.py'
        reader_bytes = reader_path.read_bytes()
        self.assertEqual(probe.digest(reader_bytes), '6d42c704af3a9553aa6a632b8a6923c62c861315ee54cdcb894c7949a90c7818')
        self.assertEqual(probe.digest(probe.CLANG.read_bytes()), probe.PINS[probe.CLANG])
        manifest = probe.MANIFEST.read_bytes()
        self.assertEqual(probe.digest(manifest), '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739')
        symbolic = (HERE / 'symbolic.c').read_bytes()
        self.assertEqual(probe.digest(symbolic), '372d2bfc6b5d0486ebeb37a908004ff7e979e6342f9645ff5786aec43d182f34')
        reader = types.ModuleType('bounded_elf_test')
        exec(compile(reader_bytes, str(reader_path), 'exec'), reader.__dict__)
        profiles = json.loads(manifest)['code_profiles']['queue-consumer-a0-a5']
        with tempfile.TemporaryDirectory() as tmp:
            source, obj = Path(tmp) / 'symbolic.c', Path(tmp) / 'leaf.o'
            source.write_bytes(symbolic)
            for language in ('c', 'cpp'):
                subprocess.run([str(probe.CLANG), *profiles[language], '-mcmodel=medany', '-fno-pic',
                                '-c', str(source), '-o', str(obj)], check=True, capture_output=True)
                raw = obj.read_bytes()
                parsed = reader.ELF(raw)
                probe.validate_leaf_relocations(parsed)
                leaf = parsed.section('.text.leaf')['index']
                relas = [s for s in parsed.sections if s['type'] == 4 and s['info'] == leaf]
                self.assertEqual(len(relas), 1)
                self.assertEqual(relas[0]['size'], 24)
                base = relas[0]['offset']
                # Mutations change a byte in the actual RELA record, not a parsed copy.
                for name, position in [('first offset', base), ('first type', base + 4),
                                       ('first addend', base + 8), ('second offset', base + 12),
                                       ('second type', base + 16), ('second addend', base + 20)]:
                    mutated = bytearray(raw)
                    mutated[position] ^= 1
                    mutant = reader.ELF(mutated)
                    with self.subTest(language=language, mutation=name), self.assertRaisesRegex(ValueError, 'leaf relocation or HI anchor mismatch'):
                        probe.validate_leaf_relocations(mutant)
                anchor = next(s for s in parsed.symbols if s['name'] == '.Lpcrel_hi0')
                witness = next(s for s in parsed.symbols if s['name'] == 'd048_witness')
                for entry, target in ((0, anchor['index']), (1, witness['index'])):
                    mutated = bytearray(raw)
                    info_offset = base + entry * 12 + 4
                    old_info = struct.unpack_from('<I', raw, info_offset)[0]
                    struct.pack_into('<I', mutated, info_offset, (target << 8) | (old_info & 255))
                    mutant = reader.ELF(mutated)
                    with self.subTest(language=language, symbol_index=entry), self.assertRaisesRegex(ValueError, 'leaf relocation or HI anchor mismatch'):
                        probe.validate_leaf_relocations(mutant)
                mutated = bytearray(raw)
                old_info = struct.unpack_from('<I', raw, base + 4)[0]
                struct.pack_into('<I', mutated, base + 4, (len(parsed.symbols) << 8) | (old_info & 255))
                with self.subTest(language=language, symbol_index='out of range'), self.assertRaisesRegex(ValueError, 'RELA symbol index'):
                    reader.ELF(mutated)
                symtab = next(s for s in parsed.sections if s['type'] == 2)
                for symbol, field_offset, value in ((anchor, 4, 1), (witness, 8, 1)):
                    mutated = bytearray(raw)
                    struct.pack_into('<I', mutated, symtab['offset'] + symbol['index'] * 16 + field_offset, value)
                    mutant = reader.ELF(mutated)
                    with self.subTest(language=language, symbol=symbol['name']), self.assertRaisesRegex(ValueError, 'leaf relocation or HI anchor mismatch'):
                        probe.validate_leaf_relocations(mutant)

    def test_linked_carrier_byte_mutations(self):
        captured = []
        original = probe.validate_carrier_output
        def capture(reader, output, offset, reference):
            result = original(reader, output, offset, reference)
            captured.append((reader, output, offset, reference))
            return result
        with mock.patch.object(probe, 'validate_carrier_output', side_effect=capture), \
             mock.patch('builtins.print'):
            self.assertEqual(probe.main(), 2)
        self.assertEqual(len(captured), 4)
        for language, (reader, raw, offset, reference) in zip(('c', 'c', 'cpp', 'cpp'), captured):
            with self.assertRaisesRegex(ValueError, '^unsupported carrier offset$'):
                probe.validate_carrier_output(reader, raw, 0x7f47, reference)
            parsed = reader.ELF(raw)
            ram = parsed.section('.ram')
            leaf = parsed.section('.leaf')
            symtab = next(s for s in parsed.sections if s['type'] == 2)
            shoff = struct.unpack_from('<I', raw, 32)[0]
            symbols = {s['name']: s for s in parsed.symbols}
            # Alter fields in the actual linked ELF, not dictionaries returned by the parser.
            cases = [('ram type', shoff + ram['index'] * 40 + 4),
                     ('ram address', shoff + ram['index'] * 40 + 12),
                     ('ram size', shoff + ram['index'] * 40 + 20),
                     ('leaf byte', leaf['offset']),
                     ('alias value', symtab['offset'] + symbols['d048_witness']['index'] * 16 + 4),
                     ('alias section', symtab['offset'] + symbols['d048_witness']['index'] * 16 + 14),
                     ('carrier value', symtab['offset'] + symbols['tsl9_runtime_reset_ram']['index'] * 16 + 4),
                     ('carrier size', symtab['offset'] + symbols['tsl9_runtime_reset_ram']['index'] * 16 + 8),
                     ('carrier section', symtab['offset'] + symbols['tsl9_runtime_reset_ram']['index'] * 16 + 14)]
            for name, position in cases:
                mutated = bytearray(raw)
                mutated[position] ^= 1
                with self.subTest(language=language, offset=offset, mutation=name), self.assertRaises(ValueError):
                    probe.validate_carrier_output(reader, mutated, offset, reference)

    def test_reader_digest_rejects_mutation_before_exec_and_compile(self):
        reader_path = probe.ROOT / 'experiments/v4160-bf13-backed-release/elf.py'
        original_read = Path.read_bytes
        def read_bytes(path):
            data = original_read(path)
            return data + b'\nraise RuntimeError("must not execute")\n' if path == reader_path else data
        with mock.patch.object(Path, 'read_bytes', read_bytes), \
             mock.patch.object(probe.subprocess, 'run') as run, \
             mock.patch('builtins.exec') as execute:
            with self.assertRaisesRegex(ValueError, '^diagnostic input digest mismatch$'):
                probe.main()
            run.assert_not_called()
            execute.assert_not_called()

    def test_source_digest_rejects_mutation_before_compile(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / 'leaf.c'
            source.write_bytes(probe.SOURCE.read_bytes() + b'\n')
            with mock.patch.object(probe, 'SOURCE', source), mock.patch.object(probe.subprocess, 'run') as run:
                with self.assertRaisesRegex(ValueError, '^diagnostic input digest mismatch$'):
                    probe.main()
                run.assert_not_called()


if __name__ == '__main__':
    unittest.main()
