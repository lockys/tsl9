#!/usr/bin/env python3
import os
from pathlib import Path
import re
import unittest
from unittest.mock import patch

import aggregate_dual_owner_link as bridge


class AggregateOwnerLink(unittest.TestCase):
    def test_real_both_modes(self):
        baseline = Path(os.environ['TSL9_AGGREGATE_BASELINE'])
        selected = bridge.selected
        original_observe = selected.observe
        original_subprocess = selected.subprocess.run
        exercised = set()

        def observe(mode, old, new, work, ELF, linker, mapping):
            # Establish the unmodified positive before attempting any controls.
            positive = original_observe(mode, old, new, work, ELF, linker, mapping)
            self.assertEqual(positive['bin_comparison']['different_bytes'], 0)
            for prefix, alias_name, owner, binding in (
                    ('', selected.counter.ALIAS, selected.counter.OWNER, 'provider binding'),
                    ('dual-', selected.ALIAS, selected.OWNER, 'dual provider binding')):
                alias = '--defsym=' + alias_name + '=' + owner
                for label, obj in (('baseline', old), ('candidate', new)):
                    for control in ('offset', 'missing', 'duplicate'):
                        intercepted = []
                        def run_command(command, **kwargs):
                            args = list(command)
                            if alias in args and str(obj) in args:
                                self.assertNotIn('--allow-multiple-definition', args)
                                if control == 'offset':
                                    args[args.index(alias)] = alias + '+2'
                                elif control == 'missing':
                                    args.remove(alias)
                                else:
                                    args.insert(args.index(str(obj)), str(obj))
                                result = original_subprocess(args, **kwargs)
                                intercepted.append((args, result))
                                return result
                            return original_subprocess(args, **kwargs)

                        with self.subTest(mode=mode, alias=prefix, label=label, control=control):
                            with patch.object(selected.subprocess, 'run', side_effect=run_command):
                                with self.assertRaises(ValueError) as caught:
                                    original_observe(mode, old, new, work, ELF, linker, mapping)
                            self.assertEqual(len(intercepted), 1)
                            args, result = intercepted[0]
                            if control == 'offset':
                                self.assertEqual(result.returncode, 0, result.stderr)
                                self.assertEqual(str(caught.exception), binding)
                            elif control == 'missing':
                                self.assertNotEqual(result.returncode, 0)
                                missing = set(re.findall(r'undefined (?:hidden )?symbol: ([^\r\n]+)', result.stderr))
                                self.assertEqual(missing, {alias_name})
                                self.assertEqual(str(caught.exception), 'witness link ' + label + ': ' + result.stderr[:4000])
                            else:
                                self.assertEqual(args.count(str(obj)), 2)
                                self.assertNotEqual(result.returncode, 0)
                                self.assertIn('duplicate symbol: ' + owner, result.stderr)
                                self.assertEqual(str(caught.exception), 'witness link ' + label + ': ' + result.stderr[:4000])
                            exercised.add((mode, prefix + control + '-' + label))

            for label, obj in (('baseline', old), ('candidate', new)):
                with self.subTest(mode=mode, control='owner bytes', label=label):
                    copy = work / (mode + '-' + label + '-mutated.o')
                    data = bytearray(Path(obj).read_bytes())
                    section = ELF(obj).byname[selected.counter.DATA]
                    data[section['offset']] ^= 1
                    copy.write_bytes(data)
                    inputs = (copy, new) if label == 'baseline' else (old, copy)
                    checks = []
                    require = selected.aggregate.require
                    def capture_check(ok, message):
                        if message == 'aggregate owner BIN mismatch ' + label:
                            checks.append(ok)
                        return require(ok, message)
                    with patch.object(selected.aggregate, 'require', side_effect=capture_check):
                        with self.assertRaisesRegex(ValueError, '^aggregate owner BIN mismatch ' + label + '$'):
                            original_observe(mode, *inputs, work, ELF, linker, mapping)
                    self.assertEqual(checks, [False])
                    intercepted = []
                    def run_mutant(command, **kwargs):
                        args = list(command)
                        alias = '--defsym=' + selected.counter.ALIAS + '=' + selected.counter.OWNER
                        if alias in args and str(obj) in args:
                            args[args.index(str(obj))] = str(copy)
                            result = original_subprocess(args, **kwargs)
                            intercepted.append(result)
                            return result
                        return original_subprocess(args, **kwargs)
                    with patch.object(selected.subprocess, 'run', side_effect=run_mutant):
                        with self.assertRaisesRegex(ValueError, '^provider BIN mismatch$'):
                            original_observe(mode, old, new, work, ELF, linker, mapping)
                    self.assertEqual(len(intercepted), 1)
                    self.assertEqual(intercepted[0].returncode, 0, intercepted[0].stderr)
                    exercised.add((mode, 'bytes-' + label))
            alias = '--defsym=' + selected.ALIAS + '=' + selected.OWNER
            for label, obj in (('baseline', old), ('candidate', new)):
                copy = work / (mode + '-dual-' + label + '-mutated.o')
                data = bytearray(Path(obj).read_bytes())
                data[ELF(obj).byname[selected.DATA]['offset']] ^= 1
                copy.write_bytes(data)
                inputs = (copy, new) if label == 'baseline' else (old, copy)
                checks = []
                require = selected.aggregate.require
                def capture_dual(ok, message):
                    if message == 'dual aggregate owner BIN mismatch ' + label:
                        checks.append(ok)
                    return require(ok, message)
                with patch.object(selected.aggregate, 'require', side_effect=capture_dual):
                    with self.assertRaisesRegex(ValueError, '^dual aggregate owner BIN mismatch ' + label + '$'):
                        original_observe(mode, *inputs, work, ELF, linker, mapping)
                self.assertEqual(checks, [False])
                intercepted = []
                def run_mutant(command, **kwargs):
                    args = list(command)
                    if alias in args and str(obj) in args:
                        args[args.index(str(obj))] = str(copy)
                        result = original_subprocess(args, **kwargs)
                        intercepted.append(result)
                        return result
                    return original_subprocess(args, **kwargs)
                with patch.object(selected.subprocess, 'run', side_effect=run_mutant):
                    with self.assertRaisesRegex(ValueError, '^dual provider BIN mismatch$'):
                        original_observe(mode, old, new, work, ELF, linker, mapping)
                self.assertEqual(len(intercepted), 1)
                self.assertEqual(intercepted[0].returncode, 0, intercepted[0].stderr)
                exercised.add((mode, 'dual-bytes-' + label))
            return positive

        with patch.object(selected, 'observe', side_effect=observe):
            report = bridge.run(baseline)
        self.assertEqual(exercised, {(mode, control) for mode in ('c', 'cpp')
                                     for control in ([prefix + control + '-' + label
                                                      for prefix in ('', 'dual-')
                                                      for control in ('offset', 'missing', 'duplicate')
                                                      for label in ('baseline', 'candidate')] +
                                                     [prefix + 'bytes-' + label for prefix in ('', 'dual-')
                                                      for label in ('baseline', 'candidate')])})
        for mode in ('c', 'cpp'):
            with self.subTest(mode=mode):
                obs = report['selected_link']['cases'][mode]['placed_observation']
                self.assertEqual(obs['bin_comparison']['different_bytes'], 0)
                self.assertEqual(len(obs['strict_undefined']['baseline']), 6)
                self.assertEqual(len(obs['strict_undefined']['candidate']), 6)
                for label in ('baseline', 'candidate'):
                    check = obs['aggregate_owner'][label]
                    self.assertEqual(check['owner_index'], check['alias_index'])
                    self.assertEqual((check['owner_address'], check['owner_size'], check['target']),
                                     (0x1ab48, 8, 0x1ab48))
                    check = obs['dual_aggregate_owner'][label]
                    self.assertEqual(check['owner_index'], check['alias_index'])
                    self.assertEqual((check['owner_address'], check['owner_size'], check['target']),
                                     (0x1a638, 48, 0x1a638))


if __name__ == '__main__':
    unittest.main()
