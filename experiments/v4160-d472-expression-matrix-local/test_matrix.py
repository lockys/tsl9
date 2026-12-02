import copy
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import matrix

class MatrixTests(unittest.TestCase):
    def test_profile_guards(self):
        raw = matrix.MANIFEST.read_bytes()
        m = json.loads(raw)
        self.assertIn('-std=c11', matrix.profile(raw)['c'])
        bad = copy.deepcopy(m)
        u = next(x for x in bad['native_units'] if x['curated_unit'] == 'src/native/receive/state_leaf_reads.c')
        u['profile'] = 'wrong'
        with self.assertRaisesRegex(ValueError, 'unit identity'):
            matrix.profile(json.dumps(bad))
        bad = copy.deepcopy(m)
        f = next(x for x in bad['files'] if x['destination'] == 'src/native/receive/state_leaf_reads.c')
        f['sha256'] = 'bad'
        with self.assertRaisesRegex(ValueError, 'formal file identity'):
            matrix.profile(json.dumps(bad))

    def test_fail_closed_missing_tool_and_changed_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(matrix, 'TOOLDIR', Path(tmp) / 'missing-tool-dir'):
                with self.assertRaises(FileNotFoundError): matrix.main()
        with mock.patch.dict(matrix.PINS, {matrix.MANIFEST: '0'*64}):
            with self.assertRaisesRegex(ValueError, 'input digest mismatch'): matrix.main()

    def test_tool_digest_mismatch_prevents_commands(self):
        for name in ('clang.exe', 'ld.lld.exe'):
            with self.subTest(tool=name), mock.patch.dict(matrix.TOOLS, {name: '0' * 64}), \
                    mock.patch.object(matrix, 'run_cmd') as run_cmd:
                with self.assertRaisesRegex(ValueError, 'tool digest mismatch: ' + name):
                    matrix.main()
                run_cmd.assert_not_called()

    def test_missing_second_link_output_cannot_reuse_first(self):
        real_run = matrix.run_cmd
        outputs = []

        def omit_second_link(args, cwd, env):
            if Path(args[0]).name.lower() == 'ld.lld.exe' and '-o' in args:
                output = Path(args[args.index('-o') + 1])
                outputs.append(output)
                if len(outputs) == 2:
                    self.assertTrue(outputs[0].is_file())
                    self.assertNotEqual(outputs[0], output)
                    self.assertFalse(output.exists())
                    return ''  # Simulate a successful command that produces no file.
            return real_run(args, cwd, env)

        with mock.patch.object(matrix, 'run_cmd', side_effect=omit_second_link):
            with self.assertRaises(FileNotFoundError) as raised:
                matrix.main()
        self.assertEqual(len(outputs), 2)
        self.assertEqual(Path(raised.exception.filename), outputs[1])

    def test_cli_incomplete_and_input_failure(self):
        python = [sys.executable] + (['-O'] if sys.flags.optimize else []) + ['-B']
        script = matrix.HERE / 'matrix.py'
        completed = subprocess.run([*python, str(script)], capture_output=True, text=True, timeout=120)
        self.assertEqual(completed.returncode, 2, completed.stderr)
        payload = json.loads(completed.stdout)
        self.assertEqual(payload['status'], 'INCOMPLETE_FAIL_CLOSED')
        self.assertIs(payload['passed'], False)
        injected = ("import pathlib, runpy, sys; "
                    "pathlib.Path.read_bytes = lambda self: (_ for _ in ()).throw(OSError('injected read failure')); "
                    "runpy.run_path(sys.argv[1], run_name='__main__')")
        failed = subprocess.run([*python, '-c', injected, str(script)], capture_output=True, text=True, timeout=30)
        self.assertEqual(failed.returncode, 1, failed.stderr)
        payload = json.loads(failed.stdout)
        self.assertEqual(payload['status'], 'ERROR_FAIL_CLOSED')
        self.assertIs(payload['passed'], False)
        self.assertIn('injected read failure', payload['error'])

    def test_real_object_requires_pinned_manifest(self):
        with mock.patch.dict(matrix.PINS, {matrix.MANIFEST: '0' * 64}), \
                mock.patch.object(matrix, 'run_cmd') as run_cmd:
            with self.assertRaisesRegex(ValueError, 'manifest digest mismatch'):
                self.test_real_object_mutations()
            run_cmd.assert_not_called()

    def test_real_object_mutations(self):
        manifest = matrix.MANIFEST.read_bytes()
        matrix.need(matrix.digest(manifest) == matrix.PINS[matrix.MANIFEST], 'manifest digest mismatch')
        flags = matrix.profile(manifest)['c']
        clang = matrix.TOOLDIR / 'clang.exe'
        self.assertEqual(matrix.digest(clang.read_bytes()), matrix.TOOLS['clang.exe'], 'compiler digest mismatch')
        with tempfile.TemporaryDirectory(prefix='test-', dir=matrix.HERE) as tmp:
            d = Path(tmp); src = d/'leaf.c'; obj = d/'leaf.o'
            src.write_text(matrix.source(*matrix.CASES['extern'][:2]), encoding='ascii')
            env = {'PATH': str(matrix.TOOLDIR), 'TEMP': tmp, 'TMP': tmp}
            if os.name == 'nt': env['SystemRoot'] = os.environ['SystemRoot']
            matrix.run_cmd([matrix.TOOLDIR/'clang.exe', *flags, '-c', src, '-o', obj], d, env)
            data = obj.read_bytes()
            code, rels = matrix.elf(data, 1)
            self.assertEqual([r['type'] for r in rels], [26,27])
            self.assertTrue(code)
            for bad in (data[:30], b'X'+data[1:]):
                with self.assertRaises(ValueError): matrix.elf(bad, 1)
            h = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
            sections = [struct.unpack_from('<10I', data, h[6]+40*i) for i in range(h[12])]
            rela = next(s for s in sections if s[1] == 4)
            bad = bytearray(data)
            info = struct.unpack_from('<I',bad,rela[4]+4)[0]
            struct.pack_into('<I',bad,rela[4]+4,(info & ~255) | 23)
            with self.assertRaisesRegex(ValueError, 'relocation shape'): matrix.elf(bad,1)
            bad = bytearray(data); struct.pack_into('<i',bad,rela[4]+8,123)
            with self.assertRaisesRegex(ValueError, 'addend pair'): matrix.elf(bad,1)
            bad = bytearray(data); struct.pack_into('<I',bad,rela[4],len(code))
            with self.assertRaisesRegex(ValueError, 'relocation bounds'): matrix.elf(bad,1)
            # Keep the relocation at offset 4, but shorten .leaf and its symbol to
            # six bytes: the second 32-bit instruction would cross the section.
            bad = bytearray(data)
            leaf_index = rela[7]
            struct.pack_into('<I', bad, h[6] + 40 * leaf_index + 20, 6)
            symtab = next(s for s in sections if s[1] == 2)
            func = next(i for i in range(symtab[5] // 16)
                        if (lambda a: a[3] == 0x12 and a[5] == leaf_index)(
                            struct.unpack_from('<IIIBBH', data, symtab[4] + 16 * i)))
            struct.pack_into('<I', bad, symtab[4] + 16 * func + 8, 6)
            with self.assertRaisesRegex(ValueError, 'relocation bounds'): matrix.elf(bad,1)

    def test_full_matrix(self):
        result = matrix.main()
        self.assertEqual(result['status'], 'INCOMPLETE_FAIL_CLOSED')
        self.assertIs(result['passed'], False)
        self.assertEqual(len(result['cases']), 12)
        declarations = {
            'extern': 'extern volatile unsigned short witness;',
            'array_zero': 'extern volatile unsigned short witness[3];',
            'array_one': 'extern volatile unsigned short witness[3];',
            'array_two': 'extern volatile unsigned short witness[3];',
            'struct_first': 'struct S { unsigned short first; unsigned short second; }; extern volatile struct S witness;',
            'struct_second': 'struct S { unsigned short first; unsigned short second; }; extern volatile struct S witness;',
        }
        expected = {'extern': ('witness', 0), 'array_zero': ('witness[0]', 0),
                    'array_one': ('witness[1]', 2), 'array_two': ('*(witness + 2)', 4),
                    'struct_first': ('witness.first', 0), 'struct_second': ('witness.second', 2)}
        self.assertEqual({name: data[0] for name, data in matrix.CASES.items()}, declarations)
        self.assertEqual({(r['language'], r['case']) for r in result['cases']},
                         {(language, case) for language in ('c', 'cpp') for case in expected})
        self.assertEqual(result['reference_hex'], '17f5ff1f035505af8280')
        for row in result['cases']:
            expression, offset = expected[row['case']]
            self.assertEqual((row['expression'], row['offset']), (expression, offset))
            self.assertEqual(row['object_hex'], '37050000035505008280')
            self.assertEqual([r['addend'] for r in row['relocations']], [offset]*2)
            self.assertEqual(row['links'][0]['effective_address'], '0x2000bf62')
            self.assertEqual(row['links'][1]['effective_address'], '0x2000bf64')
            self.assertEqual([link['hex'] for link in row['links']],
                             ['37c50020035525f68280', '37c50020035545f68280'])
            self.assertFalse(row['links'][0]['matches_reference'])
            self.assertFalse(row['links'][1]['matches_reference'])

if __name__ == '__main__': unittest.main()
