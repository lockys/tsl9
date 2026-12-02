#!/usr/bin/env python3
import json
import os
from pathlib import Path
import re
import unittest
from unittest.mock import patch

import aggregate_triple_owner_link as bridge


class AggregateTripleOwnerLink(unittest.TestCase):
    def test_negative_controls(self):
        selected = bridge.selected
        observe_original = selected.observe
        run_original = selected.subprocess.run
        exercised = set()
        alias = '--defsym=' + selected.TRIPLE_ALIAS + '=' + selected.TRIPLE_OWNER + '+416'

        def observe(mode, old, new, work, ELF, linker, mapping):
            positive = observe_original(mode, old, new, work, ELF, linker, mapping)
            self.assertEqual(positive['bin_comparison']['different_bytes'], 0)
            for label, obj in (('baseline', old), ('candidate', new)):
                for control in ('missing', 'offset', 'duplicate'):
                    intercepted = []
                    def run_control(command, **kwargs):
                        args = list(command)
                        if alias in args and str(obj) in args:
                            self.assertNotIn('--allow-multiple-definition', args)
                            if control == 'missing':
                                args.remove(alias)
                            elif control == 'offset':
                                args[args.index(alias)] = alias + '+2'
                            else:
                                args.insert(args.index(str(obj)), str(obj))
                            result = run_original(args, **kwargs)
                            intercepted.append((args, result))
                            return result
                        return run_original(args, **kwargs)

                    with self.subTest(mode=mode, label=label, control=control):
                        with patch.object(selected.subprocess, 'run', side_effect=run_control):
                            with self.assertRaises(ValueError) as caught:
                                observe_original(mode, old, new, work, ELF, linker, mapping)
                        self.assertEqual(len(intercepted), 1)
                        args, result = intercepted[0]
                        if control == 'offset':
                            self.assertEqual(result.returncode, 0, result.stderr)
                            self.assertEqual(str(caught.exception), 'triple provider binding')
                        else:
                            self.assertNotEqual(result.returncode, 0)
                            if control == 'missing':
                                missing = set(re.findall(r'undefined (?:hidden )?symbol: ([^\r\n]+)', result.stderr))
                                self.assertEqual(missing, {selected.TRIPLE_ALIAS})
                            else:
                                self.assertEqual(args.count(str(obj)), 2)
                                self.assertIn('duplicate symbol: ' + selected.TRIPLE_OWNER, result.stderr)
                            self.assertEqual(str(caught.exception), 'witness link ' + label + ': ' + result.stderr[:4000])
                        exercised.add((mode, label, control))

                with self.subTest(mode=mode, label=label, control='bytes'):
                    copy = work / (mode + '-triple-' + label + '-mutated.o')
                    data = bytearray(Path(obj).read_bytes())
                    section = ELF(obj).byname[selected.TRIPLE_DATA]
                    self.assertEqual(section['size'], 432)
                    data[section['offset'] + 416] ^= 1
                    copy.write_bytes(data)
                    inputs = (copy, new) if label == 'baseline' else (old, copy)
                    checks = []
                    require = selected.aggregate.require
                    def capture_check(ok, message):
                        if message == 'triple aggregate owner BIN mismatch ' + label:
                            checks.append(ok)
                        return require(ok, message)
                    with patch.object(selected.aggregate, 'require', side_effect=capture_check):
                        with self.assertRaisesRegex(ValueError, '^triple aggregate owner BIN mismatch ' + label + '$'):
                            observe_original(mode, *inputs, work, ELF, linker, mapping)
                    self.assertEqual(checks, [False])

                    intercepted = []
                    def run_mutant(command, **kwargs):
                        args = list(command)
                        if alias in args and str(obj) in args:
                            self.assertNotIn('--allow-multiple-definition', args)
                            args[args.index(str(obj))] = str(copy)
                            result = run_original(args, **kwargs)
                            intercepted.append(result)
                            return result
                        return run_original(args, **kwargs)
                    with patch.object(selected.subprocess, 'run', side_effect=run_mutant):
                        with self.assertRaisesRegex(ValueError, '^triple provider BIN mismatch$'):
                            observe_original(mode, old, new, work, ELF, linker, mapping)
                    self.assertEqual(len(intercepted), 1)
                    self.assertEqual(intercepted[0].returncode, 0, intercepted[0].stderr)
                    exercised.add((mode, label, 'bytes'))
            return positive

        with patch.object(selected, 'observe', side_effect=observe):
            bridge.run(Path(os.environ['TSL9_AGGREGATE_BASELINE']))
        self.assertEqual(exercised, {(mode, label, control) for mode in ('c', 'cpp')
                                     for label in ('baseline', 'candidate')
                                     for control in ('missing', 'offset', 'duplicate', 'bytes')})

    def test_baseline_input_negative_controls(self):
        baseline = Path(os.environ['TSL9_AGGREGATE_BASELINE']).resolve(strict=True)
        manifest = json.loads(bridge.aggregate.survey.load_helper().snapshot()['manifest'])
        units = manifest['native_units'] + manifest['native_data_units'] + [manifest['window'], manifest['opaque']]
        names = {u['curated_unit']: u['name'] for u in units}
        owner = baseline / 'c' / names['src/native/receive/feature_state_records.c']
        grid = baseline / 'c' / names['src/native/receive/grid_read_windows.c']
        owner = owner / ('localized.o' if (owner / 'localized.o').is_file() else 'unit.o')
        grid = grid / ('localized.o' if (grid / 'localized.o').is_file() else 'unit.o')
        experiment = bridge.aggregate.experiment
        read_bytes = Path.read_bytes
        for control, error in (
            ('grid', 'c: grid aggregate input changed or duplicated'),
            ('missing', 'c: baseline owner input missing or duplicated'),
            ('tempfile', 'c: closure original tempfile changed'),
        ):
            hit = []
            def wrapped_experiment(*args, **kwargs):
                inject = bridge.aggregate.run
                def modify(command):
                    command = list(command)
                    texts = list(map(str, command))
                    if '-r' in texts and '--no-relax' in texts and '-o' in texts:
                        out = Path(command[texts.index('-o') + 1])
                        if out.parent.name == 'c' and out.name == 'baseline.o':
                            hit.append(control)
                            if control == 'missing':
                                self.assertEqual(command.count(owner), 1)
                                command.remove(owner)
                            def altered(path):
                                data = read_bytes(path)
                                if ((control == 'grid' and path == grid) or
                                    (control == 'tempfile' and path.name == 'c-original.o')):
                                    return data + b'changed'
                                return data
                            with patch.object(Path, 'read_bytes', altered):
                                return inject(command)
                    return inject(command)
                with patch.object(bridge.aggregate, 'run', side_effect=modify):
                    return experiment(*args, **kwargs)
            with self.subTest(control=control):
                with patch.object(bridge.aggregate, 'experiment', side_effect=wrapped_experiment):
                    with self.assertRaises(ValueError) as caught:
                        bridge.run(baseline)
                self.assertEqual(str(caught.exception), error)
                self.assertEqual(hit, [control])

    def test_real_both_modes(self):
        selected = bridge.selected
        run = selected.subprocess.run
        commands = []

        def capture(command, **kwargs):
            args = list(command)
            if any(str(x).startswith('--defsym=' + selected.TRIPLE_ALIAS + '=') for x in args):
                commands.append(args)
            return run(command, **kwargs)

        with patch.object(selected.subprocess, 'run', side_effect=capture):
            report = bridge.run(Path(os.environ['TSL9_AGGREGATE_BASELINE']))
        self.assertEqual(len(commands), 4)
        alias = '--defsym=' + selected.TRIPLE_ALIAS + '=' + selected.TRIPLE_OWNER + '+416'
        for args in commands:
            self.assertEqual(args.count(alias), 1)
            self.assertNotIn('--allow-multiple-definition', args)
        for mode in ('c', 'cpp'):
            obs = report['selected_link']['cases'][mode]['placed_observation']
            self.assertEqual(obs['bin_comparison']['different_bytes'], 0)
            self.assertNotIn(selected.TRIPLE_ALIAS, obs['assumed_witnesses'])
            for label in ('baseline', 'candidate'):
                self.assertEqual(len(obs['strict_undefined'][label]), 6)
                check = obs['triple_aggregate_owner'][label]
                self.assertEqual(check['owner_index'], check['alias_index'])
                self.assertEqual((check['owner_address'], check['owner_size'], check['alias_address'], check['target']),
                                 (0x19ed8, 432, 0x1a078, 0x1a078))
                self.assertEqual(check['hi_pc'], 0xcf4e)


if __name__ == '__main__':
    unittest.main()
