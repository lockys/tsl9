#!/usr/bin/env python3
import json
import os
import re
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

import entry_owner_link as bridge

BASELINE = Path(os.environ.get('TSL9_AGGREGATE_BASELINE', r'C:\Users\locky\AppData\Local\Temp\tsl9-105c4-aggregate-baseline-3a37d4ba86d6482b9402d3b0ae4080db'))
SCRIPT = Path(__file__).with_name('entry_owner_link.py')


class EntryOwnerLink(unittest.TestCase):
    def test_witness_negative_controls(self):
        selected = bridge.selected
        original_observe = selected.observe
        original_run = selected.subprocess.run
        exercised = set()
        alias = '--defsym=' + selected.ENTRY_ALIAS + '=' + selected.ENTRY_OWNER

        def observe(mode, old, new, work, ELF, linker, mapping):
            positive = original_observe(mode, old, new, work, ELF, linker, mapping)
            self.assertEqual(positive['bin_comparison']['different_bytes'], 0)
            for label, obj in (('baseline', old), ('candidate', new)):
                for control in ('missing', 'offset', 'entry_bytes', 'caller_bytes', 'duplicate'):
                    intercepted = []
                    def run_control(command, **kwargs):
                        args = list(command)
                        if alias in args and str(obj) in args:
                            self.assertNotIn('--allow-multiple-definition', args)
                            entry = str(work / 'entry.o')
                            self.assertEqual(args.count(entry), 1)
                            self.assertEqual(args.count(str(obj)), 1)
                            if control == 'missing':
                                args.remove(entry)
                            elif control == 'offset':
                                args[args.index(alias)] = alias + '+2'
                            elif control == 'duplicate':
                                args.insert(args.index(entry), entry)
                            else:
                                source = Path(entry) if control == 'entry_bytes' else Path(obj)
                                mutant = work / (mode + '-' + label + '-' + control + '.o')
                                data = bytearray(source.read_bytes())
                                section = ELF(source).byname[selected.ENTRY if control == 'entry_bytes' else selected.ENTRY_CALLER]
                                offset = 0 if control == 'entry_bytes' else 0x12
                                data[section['offset'] + offset] ^= 1 if control == 'entry_bytes' else 0x80
                                mutant.write_bytes(data)
                                args[args.index(str(source))] = str(mutant)
                            result = original_run(args, **kwargs)
                            intercepted.append((args, result))
                            return result
                        return original_run(args, **kwargs)

                    with self.subTest(mode=mode, label=label, control=control):
                        with patch.object(selected.subprocess, 'run', side_effect=run_control):
                            with self.assertRaises(ValueError) as caught:
                                original_observe(mode, old, new, work, ELF, linker, mapping)
                        self.assertEqual(len(intercepted), 1)
                        args, result = intercepted[0]
                        if control in ('missing', 'duplicate'):
                            self.assertNotEqual(result.returncode, 0)
                            if control == 'missing':
                                self.assertNotIn(str(work / 'entry.o'), args)
                                self.assertIn(selected.ENTRY_OWNER, re.findall(
                                    r'(?:undefined (?:hidden )?symbol: |--defsym:\d+: symbol not found: )([^\r\n]+)',
                                    result.stderr), result.stderr)
                            else:
                                self.assertEqual(args.count(str(work / 'entry.o')), 2)
                                self.assertIn('duplicate symbol: ' + selected.ENTRY_OWNER, result.stderr)
                            self.assertEqual(str(caught.exception), 'witness link ' + label + ': ' + result.stderr[:4000])
                        else:
                            self.assertEqual(result.returncode, 0, result.stderr)
                            expected = {'offset': 'entry binding', 'entry_bytes': 'entry BIN mismatch',
                                        'caller_bytes': 'JAL opcode or rd'}[control]
                            self.assertEqual(str(caught.exception), expected)
                        exercised.add((mode, label, control))
            return positive

        with patch.object(selected, 'observe', side_effect=observe):
            bridge.run(BASELINE)
        self.assertEqual(exercised, {(mode, label, control) for mode in ('c', 'cpp')
                                     for label in ('baseline', 'candidate')
                                     for control in ('missing', 'offset', 'entry_bytes', 'caller_bytes', 'duplicate')})

    def test_real_normal_and_optimized(self):
        for flags in ([], ['-O']):
            with self.subTest(flags=flags):
                proc = subprocess.run([sys.executable, *flags, str(SCRIPT), '--baseline', str(BASELINE)],
                                      capture_output=True, text=True, timeout=300)
                self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
                report = json.loads(proc.stdout)
                self.assertEqual(report['status'], 'CONDITIONAL_SELECTED_LINK_PASS')
                self.assertFalse(report['flashable'])
                for mode in ('c', 'cpp'):
                    obs = report['selected_link']['cases'][mode]['placed_observation']
                    self.assertEqual(obs['bin_comparison']['different_bytes'], 0)
                    self.assertTrue(obs['baseline_candidate_selected_sections_equal'])
                    self.assertTrue(obs['zero_pt_load'])
                    self.assertEqual(obs['selected_sections'], 6279)
                    self.assertEqual(obs['selected_bytes'], 73738)
                    entry = obs['entry_owner']
                    self.assertTrue(entry['section_backed'])
                    self.assertEqual((entry['address'], entry['size'], entry['caller_jal_pc'],
                                      entry['caller_relocation_type'], entry['decoded_target']),
                                     (0x14056, 66, 0x8a48, 17, 0x14056))
                    self.assertEqual(len(bytes.fromhex(entry['entry_bytes'])), 66)
                    for observation in entry['jal_observations'].values():
                        for kind, pc in (('caller', 0x8a48), ('dependency', 0x14094)):
                            pre = observation[kind]['prelink']
                            self.assertNotIn('target', pre)
                            rd, encoded_target = bridge.selected.decode_jal(bytes.fromhex(pre['bytes']), pc)
                            self.assertEqual((pre['rd'], pre['encoded_target_before_relocation']),
                                             (rd, encoded_target))
                            self.assertEqual(observation[kind]['postlink']['target'],
                                             0x14056 if kind == 'caller' else 0x9c4a)
                    self.assertNotIn('tsl9_incoming_external_14056', obs['assumed_witnesses'])
                    self.assertEqual(obs['assumed_witnesses']['tsl9_ota_entry_9c4a'], 0x9c4a)
                    for label in ('baseline', 'candidate'):
                        self.assertEqual(len(obs['strict_undefined'][label]), 6)
                        for key in ('aggregate_owner', 'dual_aggregate_owner', 'triple_aggregate_owner'):
                            provider = obs[key][label]
                            self.assertEqual(provider['owner_index'], provider['alias_index'])
                            self.assertNotIn(provider['owner_index'], (0, 0xfff1))


if __name__ == '__main__':
    unittest.main()
