import copy
import hashlib
from contextlib import contextmanager
import os
from pathlib import Path
import struct
import subprocess
import unittest
from unittest import mock

import placement_next as bridge

BASELINE = Path(os.environ.get('TX_BRIDGE_BASELINE', r'C:\Users\locky\AppData\Local\Temp\tsl9-105c4-aggregate-baseline-3a37d4ba86d6482b9402d3b0ae4080db'))
TOOLS = Path(os.environ.get('TX_BRIDGE_TOOLS', r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin'))


class RealPlacementTest(unittest.TestCase):
    def test_both_baseline_final_links_and_negative_controls(self):
        result = bridge.run(BASELINE, TOOLS)
        self.assertEqual(result['status'], 'INFORMATIONAL_FAIL_CLOSED')
        self.assertFalse(result['passed'])
        self.assertFalse(result['flashable'])
        failed_keys = {'symbol_projections_equal', 'alias_symbol_projections_equal', 'owner_equals_split_plus_leaf'}
        self.assertEqual(set(result['parent_comparison_failures']),
                         {mode + '.' + key for mode in ('c', 'cpp') for key in failed_keys})
        self.assertEqual(len(result['parent_comparison_failures']), 6)
        import preflight
        expected_keys = set(preflight.PARENT_KEYS) | {'tx.' + key for key in preflight.TX_KEYS}
        self.assertEqual(set(result['parent_comparisons']), {'c', 'cpp'})
        for comparisons in result['parent_comparisons'].values():
            self.assertEqual(set(comparisons), expected_keys)
            for key, value in comparisons.items():
                self.assertIs(value, key not in failed_keys, key)
        self.assertEqual(set(result['dispatcher']['profiles']), {'c', 'cpp'})
        self.assertNotEqual(*(result['dispatcher']['profiles'][mode]['placed_observation']['baseline']['plan']['captured_object_sha256'] for mode in ('c', 'cpp')))
        profiles = result['dispatcher']['profiles']
        c_provenance = profiles['c']['placed_observation']['baseline']['plan']['fragment_provenance']
        cpp_provenance = profiles['cpp']['placed_observation']['baseline']['plan']['fragment_provenance']
        self.assertEqual(len(c_provenance), 85)
        self.assertEqual(len(cpp_provenance), 85)
        self.assertFalse({x['object'] for x in c_provenance} & {x['object'] for x in cpp_provenance})
        commands = {x['object']: x['command'] for x in c_provenance + cpp_provenance}
        substituted = [{'obj': Path(c_provenance[0]['object'])}] + [{'obj': Path(x['object'])} for x in cpp_provenance[1:]]
        with self.assertRaisesRegex(ValueError, '^fragment compile provenance:'):
            bridge.fragment_provenance('cpp', substituted, commands)
        for mode in ('c', 'cpp'):
            with self.subTest(profile=mode):
                observation = result['dispatcher']['profiles'][mode]['placed_observation']['baseline']
                self.assertTrue(observation['link_succeeded'], observation.get('link_error'))
                self.assertEqual(observation['plan']['profile'], mode)
                self.assertRegex(observation['plan']['captured_object_sha256'], r'^[0-9a-f]{64}$')
                self.assertEqual((observation['plan']['rows'], observation['plan']['bytes']), (6352, 76800))
                self.assertEqual(observation['plan']['dispatcher_objects'], 85)
                self.assertEqual(len(observation['plan']['removed_tx_rows']), 13)
                self.assertTrue(observation['plan']['exact_coverage'])
                self.assertEqual((observation['compared_bytes'], observation['different_bytes']), (76800, 0))
                self.assertEqual(observation['tx_definitions_checked'], 13)
                self.assertEqual(observation['pt_load'], [])
                self.assertEqual(observation['tx_nobits'], {'address': 0x2000b18c, 'size': 2124})
                shared_controls = {
                    'wrong_ram_address', 'missing_witness', 'missing_fragment',
                    'tx_byte_mutation_detected', 'fragment_mutation_detected',
                    'internal_alias_detected', 'external_alias_detected'}
                self.assertEqual(set(observation['controls']), shared_controls)
                for key in shared_controls:
                    self.assertIs(observation['controls'][key], True, key)
                candidate = result['dispatcher']['profiles'][mode]['placed_observation']['candidate']
                self.assertTrue(candidate['link_succeeded'], candidate.get('link_error'))
                self.assertEqual(candidate['plan']['label'], 'candidate')
                self.assertRegex(candidate['plan']['captured_object_sha256'], r'^[0-9a-f]{64}$')
                self.assertEqual((candidate['compared_bytes'], candidate['different_bytes']), (76800, 0))
                self.assertEqual(candidate['pt_load'], [])
                self.assertEqual(set(candidate['controls']), shared_controls | {
                    'missing_leaf', 'duplicate_stock_provider', 'wrong_target_address',
                    'leaf_input_mutation', 'leaf_image_mutation'})
                for key in shared_controls:
                    self.assertIs(candidate['controls'][key], True, key)
                self.assertEqual(candidate['controls']['duplicate_stock_provider'], 'duplicate symbol: ' + bridge.TARGET)
                self.assertEqual(candidate['controls']['wrong_target_address'], 'target final section placement')
                self.assertEqual(candidate['controls']['leaf_input_mutation'], 'candidate leaf bytes')
                self.assertEqual(candidate['controls']['leaf_image_mutation'], 'image byte mismatch: 1 differences')
                self.assertIn(candidate['controls']['missing_leaf'], {
                    'target final section inventory', 'undefined symbol: ' + bridge.TARGET,
                    'relocation refers to a symbol in a discarded section: ' + bridge.TARGET})

    def test_missing_parent_comparison_is_incomplete_despite_successful_links(self):
        original_capture = bridge.adapter.capture

        @contextmanager
        def capture_with_missing_comparison(*args):
            with original_capture(*args) as (items, parent_result, parent):
                parent_result = copy.deepcopy(parent_result)
                del parent_result['cases']['c']['target_bytes_equal']
                yield items, parent_result, parent

        with mock.patch.object(bridge.adapter, 'capture', capture_with_missing_comparison):
            result = bridge.run(BASELINE, TOOLS)
        self.assertEqual(result['status'], 'INCOMPLETE_FAIL_CLOSED')
        self.assertFalse(result['passed'])
        self.assertFalse(result['flashable'])
        self.assertIsNone(result['parent_comparisons']['c']['target_bytes_equal'])
        self.assertIn('c.target_bytes_equal', result['parent_comparison_failures'])
        for mode in ('c', 'cpp'):
            for label in ('baseline', 'candidate'):
                self.assertTrue(result['dispatcher']['profiles'][mode]['placed_observation'][label]['link_succeeded'])

    def test_failed_colink_is_incomplete(self):
        original = subprocess.run
        def fail_link(args, *a, **kw):
            if any(str(x).endswith('bridge-next.ld') for x in args):
                return subprocess.CompletedProcess(args, 1, '', 'deliberate co-link failure')
            return original(args, *a, **kw)
        with mock.patch.object(subprocess, 'run', side_effect=fail_link):
            result = bridge.run(BASELINE, TOOLS)
        self.assertEqual(result['status'], 'INCOMPLETE_FAIL_CLOSED')
        for mode in ('c', 'cpp'):
            for label in ('baseline', 'candidate'):
                obs = result['dispatcher']['profiles'][mode]['placed_observation'][label]
                self.assertFalse(obs['link_succeeded'])
                self.assertEqual(obs['link_error'], 'deliberate co-link failure')

    def test_real_typed_lane_and_handoffs(self):
        supplied, aggregate_inputs, aggregate_outputs, alias_inputs, alias_outputs, tx_inputs, final_inputs = {}, {}, {}, {}, {}, {}, {}
        original_run = subprocess.run
        original_capture = bridge.adapter.capture
        current_lane = [None]
        def supplier(mode, original, typed, leaf):
            supplied[mode] = (original, typed, leaf)
            return {'mode': mode, 'typed': typed, 'leaf': leaf}
        @contextmanager
        def record_capture(baseline, tools, **kwargs):
            current_lane[0] = 'typed' if kwargs.get('object_supplier') is not None else 'default'
            def record(mode, baseline_obj, candidate_obj, work):
                tx_inputs[current_lane[0], mode] = (Path(baseline_obj).read_bytes(), Path(candidate_obj).read_bytes(),
                                   (work / 'baseline-combined.o').read_bytes(),
                                   (work / 'candidate-combined.o').read_bytes())
            with original_capture(baseline, tools, observer_record=record, **kwargs) as value:
                yield value
        def record_run(args, *a, **kw):
            command = [str(x) for x in args]
            if '-r' in command and '-o' in command and command[command.index('-o') + 1].endswith('candidate.o'):
                paths = [Path(x) for x in command]
                split = next((p for p in paths if p.name == 'split.o'), None)
                leaf = next((p for p in paths if p.name == 'leaf.o'), None)
                if split and leaf:
                    aggregate_inputs[current_lane[0], split.parent.name] = (split.read_bytes(), leaf.read_bytes())
            if any(x.endswith('bridge-next.ld') for x in command):
                combined = next((Path(x) for x in command if x.endswith('-combined.o')), None)
                if combined:
                    final_inputs[current_lane[0], combined.name] = combined.read_bytes()
            output = Path(command[command.index('-o') + 1]) if '-o' in command else None
            if output and output.name == 'aliases-candidate.o':
                candidate = next(Path(x) for x in command if x.endswith('candidate.o') and not x.endswith('aliases-candidate.o'))
                alias_inputs[current_lane[0], output.parent.name] = candidate.read_bytes()
            result = original_run(args, *a, **kw)
            if result.returncode == 0 and output and output.name == 'candidate.o' and output.parent.name in ('c', 'cpp'):
                aggregate_outputs[current_lane[0], output.parent.name] = output.read_bytes()
            if result.returncode == 0 and output and output.name == 'aliases-candidate.o':
                alias_outputs[current_lane[0], output.parent.name] = output.read_bytes()
            return result
        with mock.patch.object(bridge.adapter, 'capture', record_capture), mock.patch.object(subprocess, 'run', side_effect=record_run):
            result = bridge.run(BASELINE, TOOLS, object_supplier=supplier)
        self.assertFalse(result['passed'])
        lane = result['typed_lane']
        self.assertEqual(lane['lane'], 'typed-object-injection')
        self.assertEqual(lane['status'], 'INFORMATIONAL_FAIL_CLOSED')
        self.assertFalse(lane['passed'])
        self.assertFalse(lane['flashable'])
        self.assertEqual(len(lane['parent_comparison_failures']), 6)
        for mode in ('c', 'cpp'):
            original, typed, leaf = supplied[mode]
            key = ('typed', mode)
            self.assertEqual(aggregate_inputs[key], (typed, leaf))
            self.assertEqual(aggregate_outputs[key], alias_inputs[key])
            self.assertEqual(alias_outputs[key], tx_inputs[key][1])
            receipt = lane['object_injection'][mode]
            for name, data in zip(('original', 'typed', 'leaf'), (original, typed, leaf)):
                self.assertEqual(receipt['sha256'][name], hashlib.sha256(data).hexdigest())
            self.assertIs(receipt['original_owner_binding_verified'], True)
            self.assertIs(receipt['original_matches_selected_baseline_owner_bytes'], True)
            for i, label in enumerate(('baseline', 'candidate')):
                obs = lane['dispatcher']['profiles'][mode]['placed_observation'][label]
                self.assertTrue(obs['link_succeeded'], obs.get('link_error'))
                self.assertEqual((obs['compared_bytes'], obs['different_bytes'], obs['pt_load']), (76800, 0, []))
                self.assertEqual(obs['plan']['input_role'], 'stock-baseline' if label == 'baseline' else 'typed-candidate')
                self.assertEqual(obs['plan']['aggregate_input_sha256'], hashlib.sha256(tx_inputs[key][i]).hexdigest())
                self.assertEqual(final_inputs['typed', mode + '-' + label + '-combined.o'], tx_inputs[key][i + 2])
                self.assertEqual(obs['plan']['captured_object_sha256'], hashlib.sha256(tx_inputs[key][i + 2]).hexdigest())
                shared = {'wrong_ram_address', 'missing_witness', 'missing_fragment', 'tx_byte_mutation_detected', 'fragment_mutation_detected', 'internal_alias_detected', 'external_alias_detected'}
                extra = {'missing_leaf', 'duplicate_stock_provider', 'wrong_target_address', 'leaf_input_mutation', 'leaf_image_mutation'} if label == 'candidate' else set()
                self.assertEqual(set(obs['controls']), shared | extra)
                for control in shared:
                    self.assertIs(obs['controls'][control], True)
                if extra:
                    self.assertEqual(obs['controls']['duplicate_stock_provider'], 'duplicate symbol: ' + bridge.TARGET)
                    self.assertEqual(obs['controls']['wrong_target_address'], 'target final section placement')
                    self.assertEqual(obs['controls']['leaf_input_mutation'], 'candidate leaf bytes')
                    self.assertEqual(obs['controls']['leaf_image_mutation'], 'image byte mismatch: 1 differences')
                    self.assertIn(obs['controls']['missing_leaf'], {'target final section inventory', 'undefined symbol: ' + bridge.TARGET, 'relocation refers to a symbol in a discarded section: ' + bridge.TARGET})
                self.assertEqual(final_inputs['default', mode + '-' + label + '-combined.o'], tx_inputs['default', mode][i + 2])

    def test_real_typed_supplier_rejections(self):
        def wrong_bytes(mode, original, typed, leaf):
            return {'mode': mode, 'typed': typed + b'x', 'leaf': leaf}
        def wrong_leaf(mode, original, typed, leaf):
            return {'mode': mode, 'typed': typed, 'leaf': leaf + b'x'}
        def wrong_mode(mode, original, typed, leaf):
            return {'mode': 'cpp' if mode == 'c' else 'c', 'typed': typed, 'leaf': leaf}
        for supplier, message in ((wrong_bytes, 'object supplier bytes mismatch: typed'),
                                  (wrong_leaf, 'object supplier bytes mismatch: leaf'),
                                  (wrong_mode, 'object supplier mode mismatch')):
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                bridge._run_lane(BASELINE, TOOLS, supplier)

    def test_binding_and_parent_classification(self):
        receipt = {'mode': 'c', 'kind': 'validated-typed', 'verified_before_candidate_link': True,
                   'original_owner_binding_verified': True, 'original_matches_selected_baseline_owner_bytes': True}
        bridge.validate_injection(receipt, 'c')
        receipt['original_owner_binding_verified'] = receipt['original_matches_selected_baseline_owner_bytes'] = False
        with self.assertRaisesRegex(ValueError, 'unbound baseline owner'):
            bridge.validate_injection(receipt, 'c')
        assessment = {'status': 'PARENT_MISMATCH_FAIL_CLOSED', 'comparison_failures': sorted(bridge.EXPECTED_FAILURES)}
        self.assertEqual(bridge.classify_parent(assessment, True)[0], 'INFORMATIONAL_FAIL_CLOSED')
        assessment['comparison_failures'].append('c.tx.incoming_equal')
        self.assertEqual(bridge.classify_parent(assessment, True)[0], 'UNEXPECTED_PARENT_MISMATCH_FAIL_CLOSED')
        assessment['comparison_failures'] = sorted(bridge.EXPECTED_FAILURES - {'c.symbol_projections_equal'})
        self.assertEqual(bridge.classify_parent(assessment, True)[0], 'CHANGED_PARENT_COMPARISONS_FAIL_CLOSED')
        self.assertEqual(bridge.classify_parent(assessment, False)[0], 'INCOMPLETE_FAIL_CLOSED')

    def test_load_segment_rejected(self):
        raw = bytearray(84)
        struct.pack_into('<I', raw, 28, 52)
        struct.pack_into('<HH', raw, 42, 32, 1)
        self.assertEqual(bridge.validate_loads(raw), [])
        struct.pack_into('<I', raw, 52, 1)
        with self.assertRaisesRegex(ValueError, '^PT_LOAD present$'):
            bridge.validate_loads(raw)

    def test_image_comparison_rejects_length_and_byte_mismatches(self):
        self.assertEqual(bridge.compare_image(b'abc', b'abc'), 0)
        with self.assertRaisesRegex(ValueError, 'image length mismatch'):
            bridge.compare_image(b'abc', b'ab')
        with self.assertRaisesRegex(ValueError, 'image byte mismatch'):
            bridge.compare_image(b'abc', b'abd')

if __name__ == '__main__':
    unittest.main()
