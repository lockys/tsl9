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
spec = importlib.util.spec_from_file_location('experiment', HERE / 'experiment.py')
e = importlib.util.module_from_spec(spec)
spec.loader.exec_module(e)


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = json.loads((HERE / 'observation.json').read_text(encoding='utf8'))

    def test_controls_detect_mutations(self):
        for case in self.report['cases'].values():
            for stage in ('input', 'linked'):
                c = case['stages']['control'][stage]
                v = case['stages']['no-ident'][stage]
                self.assertTrue(all(e.controls(c, v, stage == 'linked').values()))
                self.assertTrue(e.checks(c, v, stage == 'linked')['target_bytes'])
                mutant = copy.deepcopy(v)
                next(row for row in mutant['mappings'] if row['section'] == '.leaf')['value'] += 1
                self.assertFalse(e.checks(c, mutant, stage == 'linked')['remaining_mapping_rows'])

    def test_fresh_run(self):
        report = e.main()
        self.assertEqual(report['status'], 'OBSERVED_NOT_APPROVAL')
        self.assertFalse(report['complete_success'])
        self.assertFalse(report['linked_addrsig_identity_resolved'])
        self.assertFalse(report['all_recorded_checks_and_controls'])
        for mode, case in report['cases'].items():
            for stage in ('input', 'linked'):
                expected_false = 'input_addrsig_raw_equal' if stage == 'input' else 'linked_addrsig_identity'
                expected_keys = {'control_comment_mapping', 'variant_no_comment_mapping_or_section',
                                 'target_bytes', 'target_symbol', 'target_mapping', 'relocations',
                                 'attributes_bytes', 'attributes_mapping', 'remaining_mapping_rows'}
                expected_keys |= ({'input_addrsig_identity', 'input_addrsig_raw_equal'} if stage == 'input'
                                  else {'linked_addrsig_identity'})
                self.assertEqual(set(case['checks'][stage]), expected_keys)
                for key, value in case['checks'][stage].items():
                    with self.subTest(mode=mode, stage=stage, check=key):
                        self.assertEqual(value, key != expected_false)
                self.assertTrue(all(case['negative_controls'][stage].values()))
            for variant in ('control', 'no-ident'):
                self.assertIsNone(case['stages'][variant]['linked']['addrsig']['entries'])

    def test_raw_and_identity_are_independent(self):
        case = self.report['cases']['c']['stages']
        c = case['control']['input']; v = copy.deepcopy(case['no-ident']['input'])
        v['addrsig']['raw'] = 'ff'
        result = e.checks(c, v)
        self.assertTrue(result['input_addrsig_identity'])
        self.assertFalse(result['input_addrsig_raw_equal'])
        v['addrsig']['entries'] = None
        self.assertFalse(e.checks(c, v)['input_addrsig_identity'])

    def test_real_malformed_objects_through_inspect(self):
        data = e.snapshot()
        parser = type(sys)('elf32')
        exec(compile(data['parser'], 'elf32.py', 'exec'), parser.__dict__)
        parent = Path(tempfile.gettempdir()).resolve(strict=True)
        e.need(not (parent == e.ROOT or parent in e.ROOT.parents or e.ROOT in parent.parents or parent == e.TOOLS or parent in e.TOOLS.parents or e.TOOLS in parent.parents), 'unsafe temp')
        with tempfile.TemporaryDirectory(prefix='v4160-leaf-controls-', dir=parent) as tmp:
            work = Path(tmp)
            source = work / 'leaf.c'; source.write_bytes(data['leaf'])
            obj = work / 'leaf.o'
            profile = json.loads(data['manifest'])['code_profiles']['queue-consumer-a0-a5']['c']
            env = {k: os.environ[k] for k in ('SystemRoot', 'WINDIR') if k in os.environ}
            env.update(TEMP=tmp, TMP=tmp, TMPDIR=tmp)
            subprocess.run([str(e.TOOLS / 'clang.exe'), *profile, '-Dleaf=' + e.NAME, '-nostdinc', '-c', str(source), '-o', str(obj)], cwd=work, env=env, check=True, capture_output=True, timeout=120)
            raw = obj.read_bytes()
            self.assertLess(len(raw), 1048576)
            parsed = parser.ELF(obj)
            self.assertIsNotNone(e.inspect(parsed)['addrsig']['entries'])
            shoff = struct.unpack_from('<I', raw, 32)[0]
            count = struct.unpack_from('<H', raw, 48)[0]
            sig = next(i for i, s in enumerate(parsed.sections) if s['name'] == '.llvm_addrsig')
            header = shoff + sig * 40
            offset, size = struct.unpack_from('<II', raw, header + 16)
            self.assertEqual(size, 1)
            symbol_count = len(next(iter(parsed.symbol_tables.values())))
            self.assertLess(symbol_count, 128)
            non_symtab = next(i for i, s in enumerate(parsed.sections) if i and s['type'] != 2)
            for kind in ('duplicate', 'bad-link', 'non-symtab-link', 'truncated', 'ordinal'):
                with self.subTest(kind=kind):
                    mutant = bytearray(raw)
                    if kind == 'duplicate':
                        table = raw[shoff:shoff + count * 40]
                        struct.pack_into('<I', mutant, 32, len(mutant))
                        struct.pack_into('<H', mutant, 48, count + 1)
                        mutant.extend(table + raw[header:header + 40])
                    elif kind in ('bad-link', 'non-symtab-link'):
                        struct.pack_into('<I', mutant, header + 24, 0xffffffff if kind == 'bad-link' else non_symtab)
                    else:
                        mutant[offset] = 0x80 if kind == 'truncated' else symbol_count
                    self.assertLess(len(mutant), 1048576)
                    path = work / (kind + '.o'); path.write_bytes(mutant)
                    with self.assertRaisesRegex(ValueError, 'addrsig'):
                        e.inspect(parser.ELF(path))
            self.assertEqual(e.snapshot(), data)

    def test_linked_identity_requires_matching_inventory_and_target(self):
        stages = self.report['cases']['c']['stages']
        c = copy.deepcopy(stages['control']['linked'])
        v = copy.deepcopy(stages['no-ident']['linked'])
        c['addrsig']['entries'] = [copy.deepcopy(c['target'])]
        v['addrsig']['entries'] = [copy.deepcopy(v['target'])]
        self.assertTrue(e.checks(c, v, True)['linked_addrsig_identity'])
        v['addrsig']['entries'].append({'name': 'different'})
        self.assertFalse(e.checks(c, v, True)['linked_addrsig_identity'])
        c['addrsig']['entries'] = []; v['addrsig']['entries'] = []
        self.assertFalse(e.checks(c, v, True)['linked_addrsig_identity'])

    def test_uleb_bounded(self):
        self.assertEqual(e.decode(bytes.fromhex('800105')), [128, 5])
        for b in (bytes.fromhex('80'), bytes.fromhex('ffffffff10')):
            with self.assertRaises(ValueError):
                e.decode(b)

    def test_pin_failure(self):
        with mock.patch.object(e, 'PINS', {'clang.exe': '0' * 64}):
            with self.assertRaises(ValueError):
                e.snapshot()

    def test_need_not_assert(self):
        with self.assertRaises(ValueError):
            e.need(False, 'failure')


if __name__ == '__main__':
    unittest.main()
