#!/usr/bin/env python3
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

import dispatcher_closure_link as integration

BASELINE = os.environ.get('TSL9_AGGREGATE_BASELINE', r'C:\Users\locky\AppData\Local\Temp\tsl9-105c4-aggregate-baseline-3a37d4ba86d6482b9402d3b0ae4080db')
SCRIPT = Path(__file__).with_name('dispatcher_closure_link.py')


class DispatcherClosureLink(unittest.TestCase):
    def test_real_link_normal_and_optimized(self):
        for flags in ([], ['-O']):
            with self.subTest(flags=flags):
                env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
                proc = subprocess.run([sys.executable, *flags, str(SCRIPT), '--baseline', BASELINE],
                                      capture_output=True, text=True, timeout=900, env=env)
                self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
                report = json.loads(proc.stdout)
                self.assertEqual(report['status'], 'CONDITIONAL_SELECTED_LINK_PASS')
                self.assertFalse(report['flashable'])
                for mode in ('c', 'cpp'):
                    profile = report['dispatcher']['profiles'][mode]
                    graph = profile['placed_observation']
                    self.assertEqual((graph['sections'], graph['selected_bytes'], graph['bin_different_bytes']),
                                     (6364, 76800, 0))
                    self.assertEqual(graph['direct_dispatcher_fragments'], 85)
                    self.assertEqual(graph['assumed_addresses'], {'tsl9_boot_resident_40000': 0x40000})
                    for key in ('combined_undefined_inventory_checked', 'global_definition_collisions_checked',
                                'paired_sections_equal', 'zero_pt_load'):
                        self.assertTrue(graph[key], key)
                    for label in ('baseline', 'candidate'):
                        self.assertTrue(graph['missing_fragment_detected'][label])
                        self.assertTrue(graph['mutated_fragment_detected'][label])
                        self.assertTrue(graph['wrong_alias_changed_fragments'][label]['internal'])
                        self.assertTrue(graph['wrong_alias_changed_fragments'][label]['external'])
                    for label in ('baseline', 'candidate'):
                        providers = graph['integrated_provider_checks'][label]
                        self.assertEqual(providers['aggregate']['owner_address'], 0x1ab48)
                        self.assertEqual(providers['dual']['owner_address'], 0x1a638)
                        self.assertEqual(providers['triple']['alias_address'], 0x1a078)
                    self.assertIn('diagnostic not checked', graph['missing_fragment_control_scope'])
                    self.assertTrue(graph['entry_jal']['prelink_relocations_checked'])
                    self.assertTrue(graph['entry_jal']['postlink_bytes_checked_against_bin'])
                    receipt = report['closure_receipts'][mode]
                    self.assertEqual(receipt['status'], 'CONDITIONAL_SELECTED_LINK_PASS')
                    self.assertTrue(receipt['grid_pool_baseline_inputs'][mode]['bin_bytes_equal'])

    def test_integrated_corruptions_fail_with_expected_error(self):
        selected = integration.bridge.selected
        original_input = integration.check_input_providers
        original_provider = selected.check_provider
        original_triple = integration.bridge.gap.check_triple

        for kind, message in (('owner_metadata', 'aggregate owner attributes baseline'),
                              ('caller_relocation', 'entry caller relocation'),
                              ('linked_symbol', 'provider binding'),
                              ('linked_bytes', 'provider BIN mismatch'),
                              ('closure_owner', 'ELF bounds')):
            with self.subTest(kind=kind):
                def input_hook(obj, reference, label):
                    if label == 'baseline' and kind == 'owner_metadata':
                        next(s for s in obj.symbols if s['name'] == selected.counter.OWNER)['size'] += 1
                    if label == 'baseline' and kind == 'caller_relocation':
                        next(r for r in obj.relocations if r['owner'] == selected.ENTRY_CALLER and
                             r['offset'] == 0x12)['type'] = 0
                    return original_input(obj, reference, label)

                def provider_hook(elf, selection, snap, reference):
                    if kind == 'linked_symbol':
                        next(s for s in elf.symbols if s['name'] == selected.counter.ALIAS)['value'] += 1
                    if kind == 'linked_bytes':
                        data = elf.data
                        index = next(i for i, row in enumerate(selection) if row['name'] == selected.counter.DATA)
                        target = elf.byname['.output_%d' % index]
                        elf.data = lambda section: (bytes([data(section)[0] ^ 1]) + data(section)[1:]
                                                    if section is target else data(section))
                    return original_provider(elf, selection, snap, reference)

                def triple_hook(actual, helper, raw):
                    if kind == 'closure_owner':
                        raw = dict(raw)
                        raw['original'] = b'not an ELF'
                    return original_triple(actual, helper, raw)

                with patch.object(integration, 'check_input_providers', side_effect=input_hook), \
                     patch.object(selected, 'check_provider', side_effect=provider_hook), \
                     patch.object(integration.bridge.gap, 'check_triple', side_effect=triple_hook):
                    with self.assertRaises(Exception) as caught:
                        integration.run(BASELINE)
                self.assertEqual(str(caught.exception), message)

    def test_missing_baseline_fails_closed(self):
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
        proc = subprocess.run([sys.executable, '-O', str(SCRIPT), '--baseline', str(SCRIPT / 'missing')],
                              capture_output=True, text=True, timeout=300, env=env)
        self.assertNotEqual(proc.returncode, 0)
        self.assertEqual(json.loads(proc.stdout)['status'], 'INCOMPLETE_FAIL_CLOSED')


if __name__ == '__main__':
    unittest.main()
