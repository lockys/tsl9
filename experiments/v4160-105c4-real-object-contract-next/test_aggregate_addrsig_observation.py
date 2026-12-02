#!/usr/bin/env python3
"""Verify raw addrsig observation without interpreting symbol indices."""
import importlib.util
import json
import os
from pathlib import Path
import runpy
import struct
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('aggregate_insert_probe', HERE / 'aggregate_insert_probe.py')
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)
ELF = runpy.run_path(str(probe.PARSER))['ELF']
BASELINE = Path(os.environ.get('TSL9_AGGREGATE_BASELINE',
    r'C:\Users\locky\AppData\Local\Temp\tsl9-105c4-aggregate-baseline-3a37d4ba86d6482b9402d3b0ae4080db'))


class AddrsigObservationTests(unittest.TestCase):
    def test_aggregate_input_concatenation(self):
        process = subprocess.run([sys.executable, '-B', str(HERE / 'aggregate_insert_probe.py'),
                                  '--baseline', str(BASELINE)], capture_output=True, text=True)
        self.assertEqual(process.returncode, 1, process.stderr)
        report = json.loads(process.stdout)
        self.assertNotIn('error', report)
        for mode in ('c', 'cpp'):
            case = report['cases'][mode]
            with self.subTest(mode=mode):
                self.assertTrue(case['baseline_output_equals_input_concat'])
                self.assertTrue(case['candidate_output_equals_input_concat'])
                self.assertEqual(case['input_addrsig_link_status_baseline'], {'linked': 138, 'unlinked': 2})
                self.assertEqual(case['input_addrsig_link_status_candidate'], {'linked': 139, 'unlinked': 2})
                unlinked = case['unlinked_baseline_inputs']
                self.assertEqual({x['unit'] for x in unlinked}, {'adc', 'resident-memory'})
                self.assertEqual(len(unlinked), 2)
                for item in unlinked:
                    self.assertEqual((item['selected'], item['size'], item['unit_status'], item['unit_size']),
                                     ('localized.o', 0, 'linked', 0))
                    self.assertTrue(item['raw_equal_to_unit'])
                self.assertEqual([case[k]['size'] for k in ('owner_addrsig', 'split_addrsig', 'leaf_addrsig')], [224, 222, 1])
                self.assertFalse(case['owner_equals_split_plus_leaf'])
                self.assertTrue(case['other_input_addrsig_streams_equal'])
                self.assertEqual(case['input_addrsig_entry_counts'], [112, 111, 1])
                self.assertEqual(case['input_addrsig_encoding_widths'], [{'2': 112}, {'2': 111}, {'1': 1}])
                self.assertTrue(case['input_addrsig_other_projection_equal'])
                original, split, leaf = case['input_addrsig_target_entries']
                self.assertEqual([(e['index'], e['encoding']) for e in original], [(145, '9101')])
                self.assertEqual(split, [])
                self.assertEqual([(e['index'], e['encoding']) for e in leaf], [(5, '05')])
                for e in original + leaf:
                    self.assertEqual((e['value'], e['size'], e['info'], e['other']), (0, 12, 18, 0))

    def test_bounded_uleb_decoder(self):
        self.assertEqual(probe.decode_uleb32(bytes.fromhex('910105ffffffff0f')),
                         [(145, bytes.fromhex('9101')), (5, bytes.fromhex('05')),
                          (0xffffffff, bytes.fromhex('ffffffff0f'))])
        for raw in ('80', '808080808010', 'ffffffff10', '8000'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                probe.decode_uleb32(bytes.fromhex(raw))

    def test_linked_owner_rejects_real_elf_mutations(self):
        for mode in ('c', 'cpp'):
            folder = BASELINE / mode / 'feature-state-records'
            path = folder / 'localized.o' if (folder / 'localized.o').is_file() else folder / 'unit.o'
            self.assertTrue(path.is_file(), 'missing owner input: ' + str(path))
            elf = ELF(path)
            original = probe.linked_input_entries(elf)
            self.assertEqual(len(original), 112)
            section = elf.byname['.llvm_addrsig']
            shoff = struct.unpack_from('<I', elf.raw, 32)[0]
            header = shoff + 40 * section['index']
            for kind, message in (('index', 'symbol index out of range'),
                                  ('truncated', 'truncated ULEB'),
                                  ('unlinked', 'not linked to symtab')):
                with self.subTest(mode=mode, kind=kind), tempfile.TemporaryDirectory() as tmp:
                    raw = bytearray(elf.raw)
                    if kind == 'index':
                        raw[section['offset']:section['offset'] + 5] = bytes.fromhex('ffffffff0f')
                    elif kind == 'truncated':
                        raw[section['offset'] + section['size'] - 1] = 0x80
                    else:
                        struct.pack_into('<I', raw, header + 24, 0)
                    changed = Path(tmp) / 'changed.o'
                    changed.write_bytes(raw)
                    with self.assertRaisesRegex(ValueError, message):
                        probe.linked_input_entries(ELF(changed))

    def test_real_byte_and_header_mutations(self):
        for mode in ('c', 'cpp'):
            path = BASELINE / ('NOT-FLASHABLE-unplaced-' + mode + '.o')
            self.assertTrue(path.is_file(), 'missing baseline: ' + str(path))
            elf = ELF(path)
            original = probe.addrsig_observation(elf)
            self.assertFalse(original['linked_to_symtab'])
            self.assertFalse(original['entry_identity_verified'])
            section = elf.byname['.llvm_addrsig']
            self.assertGreater(section['size'], 0)
            symtab = next(s for s in elf.sections if s['type'] == 2)
            shoff = struct.unpack_from('<I', elf.raw, 32)[0]
            header = shoff + 40 * section['index']
            for kind in ('byte', 'link', 'invalid-link'):
                with self.subTest(mode=mode, kind=kind), tempfile.TemporaryDirectory() as tmp:
                    raw = bytearray(elf.raw)
                    if kind == 'byte':
                        raw[section['offset']] ^= 1
                    else:
                        struct.pack_into('<I', raw, header + 24,
                                         symtab['index'] if kind == 'link' else len(elf.sections))
                    changed = Path(tmp) / 'changed.o'
                    changed.write_bytes(raw)
                    if kind == 'invalid-link':
                        with self.assertRaises(ValueError):
                            probe.addrsig_observation(ELF(changed))
                    else:
                        observation = probe.addrsig_observation(ELF(changed))
                        self.assertFalse(observation['entry_identity_verified'])
                        if kind == 'byte':
                            self.assertNotEqual(original['sha256'], observation['sha256'])
                        else:
                            self.assertTrue(observation['linked_to_symtab'])
                            self.assertEqual(original['sha256'], observation['sha256'])


if __name__ == '__main__':
    unittest.main()
