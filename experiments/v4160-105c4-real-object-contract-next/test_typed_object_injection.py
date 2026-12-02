#!/usr/bin/env python3
"""Exercise typed handoff and its fail-closed aggregate input checks offline."""
import os
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest import mock

import aggregate_insert_probe as probe

BASELINE = Path(os.environ.get('TSL9_AGGREGATE_BASELINE',
    r'C:\Users\locky\AppData\Local\Temp\tsl9-105c4-aggregate-baseline-3a37d4ba86d6482b9402d3b0ae4080db'))


def identity(mode, original, typed, leaf):
    return {'mode': mode, 'typed': typed, 'leaf': leaf}


class TypedInjectionTests(unittest.TestCase):
    def test_real_aggregate_uses_observed_bytes(self):
        observed, links = {}, {}
        real_run = probe.run
        def supply(mode, original, typed, leaf):
            observed[mode] = {'original': original, 'typed': typed, 'leaf': leaf}
            return identity(mode, original, typed, leaf)
        def capture_link(command):
            output = Path(command[-1])
            if output.name in ('baseline.o', 'candidate.o'):
                mode = output.parent.name
                paths = list(command[5:-2])
                links.setdefault(mode, {})[output.name] = (paths, [Path(p).read_bytes() for p in paths])
            return real_run(command)
        with mock.patch.object(probe, 'run', side_effect=capture_link):
            report = probe.experiment(BASELINE, object_supplier=supply)
        self.assertFalse(report['passed'])
        self.assertFalse(report['flashable'])
        for mode in ('c', 'cpp'):
            case = report['cases'][mode]
            injection = case['object_injection']
            self.assertEqual(injection['mode'], mode)
            self.assertEqual(injection['sha256'], {k: probe.hashlib.sha256(v).hexdigest()
                                                   for k, v in observed[mode].items()})
            baseline_paths, baseline_bytes = links[mode]['baseline.o']
            paths, contents = links[mode]['candidate.o']
            index = next(i for i, p in enumerate(paths) if Path(p).name == 'split.o')
            self.assertEqual(Path(paths[index + 1]).name, 'leaf.o')
            self.assertEqual(paths[:index] + paths[index + 2:], baseline_paths[:index] + baseline_paths[index + 1:])
            self.assertEqual(contents[index:index + 2], [observed[mode]['typed'], observed[mode]['leaf']])
            self.assertEqual(contents[:index] + contents[index + 2:], baseline_bytes[:index] + baseline_bytes[index + 1:])
            matches = observed[mode]['original'] == baseline_bytes[index]
            self.assertEqual(injection['original_matches_selected_baseline_owner_bytes'], matches)
            self.assertEqual(injection['original_owner_binding_verified'], matches)
            self.assertEqual(injection['selected_baseline_owner_sha256'], probe.hashlib.sha256(baseline_bytes[index]).hexdigest())
            self.assertTrue(injection['verified_before_candidate_link'])
            self.assertEqual(case['candidate_inputs'], 141)
            self.assertTrue(case['target_bytes_equal'])
            self.assertTrue(case['missing_leaf_detected'])
            self.assertTrue(case['wrong_predicate_detected'])

    def test_rejects_incomplete_wrong_mode_and_altered_bytes(self):
        def bad(kind):
            def supply(mode, original, typed, leaf):
                item = identity(mode, original, typed, leaf)
                if kind == 'incomplete':
                    del item['leaf']
                elif kind == 'mode':
                    item['mode'] = 'cpp' if mode == 'c' else 'c'
                else:
                    item[kind] = item[kind][:-1] + bytes([item[kind][-1] ^ 1])
                return item
            return supply
        for kind, message in (('incomplete', 'incomplete object supplier'),
                              ('mode', 'mode mismatch'),
                              ('typed', 'bytes mismatch: typed'),
                              ('leaf', 'bytes mismatch: leaf')):
            with self.subTest(kind=kind), self.assertRaisesRegex(ValueError, message):
                probe.experiment(BASELINE, object_supplier=bad(kind))

    def test_cross_mode_actual_objects_follow_byte_contract(self):
        spec = importlib.util.spec_from_file_location('typed_control', probe.ROOT / 'experiments/v4160-105c4-typed-split-next/probe.py')
        typed = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(typed)
        observed = {}
        typed.run(observer=lambda mode, original, split, leaf: observed.update({mode: (split, leaf)}))
        real_run = probe.run
        for requested in ('c', 'cpp'):
            calls = []
            def supply(mode, original, split, leaf):
                other = 'cpp' if mode == 'c' else 'c'
                return identity(mode, original, *observed[other]) if mode == requested else identity(mode, original, split, leaf)
            def record(command):
                if Path(command[-1]).name == 'candidate.o':
                    calls.append(Path(command[-1]).parent.name)
                return real_run(command)
            with self.subTest(mode=requested), mock.patch.object(probe, 'run', side_effect=record):
                if observed['c'] != observed['cpp']:
                    with self.assertRaisesRegex(ValueError, 'object supplier bytes mismatch'):
                        probe.experiment(BASELINE, object_supplier=supply)
                    self.assertNotIn(requested, calls)
                else:
                    report = probe.experiment(BASELINE, object_supplier=supply)
                    self.assertFalse(report['passed'])
                    self.assertIn(requested, calls)

    def test_failed_or_incomplete_observer_never_links_candidate(self):
        real_spec = probe.importlib.util.spec_from_file_location
        for case in ('failed', 'incomplete'):
            def fake_spec(name, path):
                spec = real_spec(name, path)
                def execute(module):
                    def run(observer):
                        if case == 'incomplete':
                            observer('c', b'original', b'typed', b'leaf')
                        return {'passed': case == 'incomplete'}
                    module.run = run
                spec.loader = SimpleNamespace(exec_module=execute, create_module=lambda spec: None)
                return spec
            with self.subTest(case=case), mock.patch.object(probe.importlib.util, 'spec_from_file_location', side_effect=fake_spec), mock.patch.object(probe, 'run') as link:
                with self.assertRaisesRegex(ValueError, 'incomplete typed observer'):
                    probe.experiment(BASELINE, object_supplier=identity)
                link.assert_not_called()

    def test_materialized_mutation_rejected_before_candidate_link(self):
        run = probe.run
        def mutate_after_baseline(command):
            run(command)
            if str(command[-1]).endswith('baseline.o'):
                split = Path(command[-1]).parent / 'split.o'
                raw = bytearray(split.read_bytes())
                raw[-1] ^= 1
                split.write_bytes(raw)
        with mock.patch.object(probe, 'run', side_effect=mutate_after_baseline):
            with self.assertRaisesRegex(ValueError, 'materialized object changed before aggregate: typed'):
                probe.experiment(BASELINE, object_supplier=identity)


if __name__ == '__main__':
    unittest.main()
