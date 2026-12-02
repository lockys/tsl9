import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import observe

spec = importlib.util.spec_from_file_location('audit_fixtures', observe.AUDIT.parent / 'test_audit.py')
# The fixture imports audit by name.
sys.path.insert(0, str(observe.AUDIT.parent))
fixtures = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fixtures)


def synthetic_evidence():
    shared = ('wrong_ram_address', 'missing_witness', 'missing_fragment',
              'tx_byte_mutation_detected', 'fragment_mutation_detected',
              'internal_alias_detected', 'external_alias_detected')
    profiles = {}
    events = []
    audit = observe.load_audit()
    for mode in ('c', 'cpp'):
        placed = {}
        for label in ('baseline', 'candidate'):
            controls = dict.fromkeys(shared, True)
            if label == 'candidate':
                controls.update(missing_leaf='target final section inventory',
                                duplicate_stock_provider='duplicate symbol: ' + observe.bridge_target(),
                                wrong_target_address='target final section placement',
                                leaf_input_mutation='candidate leaf bytes',
                                leaf_image_mutation='image byte mismatch: 1 differences')
            placed[label] = {'controls': controls, 'link_succeeded': True,
                             'plan': {'profile': mode, 'label': label, 'dispatcher_objects': 85},
                             'pt_load': [], 'compared_bytes': 76800, 'different_bytes': 0}
            events.append({'profile': mode, 'label': label,
                           **observe.observation(fixtures.elf(), audit),
                           'unchanged_after_audit': True})
        profiles[mode] = {'independent_and_reference_equal': True, 'strict_external_control': True,
                          'missing_fragment_control': True, 'wrong_internal_alias_control': True,
                          'zero_pt_load': True, 'fragments': 85, 'global_definitions': 85,
                          'placed_observation': placed}
    result = {'status': 'INFORMATIONAL_FAIL_CLOSED', 'passed': False, 'flashable': False,
              'parent_comparison_failures': [mode + '.' + key for mode in ('c', 'cpp')
                                             for key in ('symbol_projections_equal', 'alias_symbol_projections_equal',
                                                         'owner_equals_split_plus_leaf')],
              'dispatcher': {'isolated_checks_passed': True, 'passed': False, 'profiles': profiles}}
    return result, events


class ObserverTests(unittest.TestCase):
    def setUp(self):
        original = Path.read_text
        blocked = {(Path(__file__).parent / name).resolve() for name in ('result.json', 'result-optimized.json')}

        def guarded_read(path, *args, **kwargs):
            if path.resolve() in blocked:
                raise AssertionError('result files must not be read')
            return original(path, *args, **kwargs)

        self.read_guard = patch.object(Path, 'read_text', guarded_read)
        self.read_guard.start()
        self.addCleanup(self.read_guard.stop)

    def test_result_reads_are_blocked(self):
        for name in ('result.json', 'result-optimized.json'):
            with self.subTest(name=name), self.assertRaisesRegex(AssertionError, 'result files must not be read'):
                (Path(__file__).parent / name).read_text()

    def test_synthetic_controls(self):
        audit = observe.load_audit()
        good = fixtures.elf()
        digest = hashlib.sha256(good).hexdigest()
        positive = observe.observation(good, audit)
        self.assertTrue(positive['audit_ok'])
        self.assertEqual(positive['sha256'], digest)
        for raw, error in ((fixtures.jal(0x8a58 - audit.PC), 'immediate'),
                           (fixtures.jal(0x8a56 - audit.PC, 2), 'rd')):
            modified = fixtures.elf(raw)
            with self.subTest(error=error):
                result = observe.observation(modified, audit)
                self.assertFalse(result['audit_ok'])
                self.assertIn(error, result['error'])
                self.assertEqual(result['sha256'], hashlib.sha256(modified).hexdigest())
                self.assertEqual(hashlib.sha256(good).hexdigest(), digest)

    def test_check_rejects_bad_evidence(self):
        result, events = synthetic_evidence()
        observe.check(result, events)
        cases = []
        for field, value in (('sha256', 'bad'), ('raw_bytes', '00 00 00 00'), ('rd', 2), ('pc', '0x0'), ('signed_offset', 0), ('target', '0x0')):
            damaged = copy.deepcopy(events)
            damaged[0][field] = value
            cases.append((copy.deepcopy(result), damaged))
        cases.append((copy.deepcopy(result), events[:-1]))
        cases.append((copy.deepcopy(result), events + events[:1]))
        changed = copy.deepcopy(events)
        changed[0]['unchanged_after_audit'] = False
        cases.append((copy.deepcopy(result), changed))
        failed = copy.deepcopy(events)
        failed[0]['audit_ok'] = False
        cases.append((copy.deepcopy(result), failed))
        for key in ('independent_and_reference_equal', 'strict_external_control', 'missing_fragment_control', 'wrong_internal_alias_control', 'zero_pt_load'):
            bad = copy.deepcopy(result)
            bad['dispatcher']['profiles']['c'][key] = False
            cases.append((bad, events))
        bad = copy.deepcopy(result)
        bad['dispatcher']['isolated_checks_passed'] = False
        cases.append((bad, events))
        for key in ('link_succeeded', 'controls'):
            bad = copy.deepcopy(result)
            bad['dispatcher']['profiles']['c']['placed_observation']['baseline'][key] = False if key == 'link_succeeded' else {}
            cases.append((bad, events))
        for bad, records in cases:
            with self.assertRaises((ValueError, KeyError, TypeError)):
                observe.check(bad, records)

    def test_optimize_metadata(self):
        result, events = synthetic_evidence()
        output = io.StringIO()
        with patch.object(sys, 'argv', ['observe.py']), \
             patch.object(observe.os, 'name', 'nt'), \
             patch.dict(observe.os.environ, {'LOCALAPPDATA': 'synthetic'}), \
             patch.object(Path, 'is_dir', return_value=True), \
             patch.object(observe.tempfile, 'TemporaryDirectory') as temp, \
             patch.dict(sys.modules, {'placement_next': object()}), \
             patch.object(observe, 'execute', return_value=(result, events)), \
             redirect_stdout(output):
            temp.return_value.__enter__.return_value = 'synthetic-temp'
            self.assertEqual(observe.main(), 0)
        data = json.loads(output.getvalue())
        self.assertEqual(data['optimize'], sys.flags.optimize)
        self.assertTrue(data['observer_complete'])
        observe.check(data['bridge'], data['events'])

    def test_trace_restored_on_bridge_exception(self):
        class Broken:
            def run(self, *_):
                raise RuntimeError('bridge failure')
        with patch.object(observe, 'trace_point', return_value=(self.test_trace_restored_on_bridge_exception.__code__, 1)):
            with self.assertRaisesRegex(RuntimeError, 'bridge failure'):
                observe.execute(Broken(), None, None, None)
        self.assertIsNone(sys.gettrace())

    def test_existing_trace_is_not_replaced(self):
        def trace(frame, event, arg):
            return trace
        sys.settrace(trace)
        try:
            with self.assertRaisesRegex(RuntimeError, 'existing tracer'):
                observe.execute(None, None, None, None)
            self.assertIs(sys.gettrace(), trace)
        finally:
            sys.settrace(None)


if __name__ == '__main__':
    unittest.main()
