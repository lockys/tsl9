#!/usr/bin/env python3
import os
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

import source_backed_same_object_link as bridge

BASELINE = Path(os.environ.get('TSL9_AGGREGATE_BASELINE',
    r'C:\Users\locky\AppData\Local\Temp\tsl9-105c4-aggregate-baseline-3a37d4ba86d6482b9402d3b0ae4080db'))


class SourceBackedSelected(unittest.TestCase):
    def test_real_both_modes(self):
        report = bridge.run(BASELINE)
        for mode in ('c', 'cpp'):
            obs = report['selected_link']['cases'][mode]['placed_observation']
            self.assertEqual(obs['bin_comparison']['different_bytes'], 0)
            self.assertEqual(len(obs['strict_undefined']['baseline']), 6)
            for label in ('baseline', 'candidate'):
                check = obs['source_provider'][label]
                self.assertEqual(check['owner_index'], check['alias_index'])
                self.assertEqual((check['owner_address'], check['owner_size'], check['target']), (0x1ab48, 8, 0x1ab48))
                replacement = obs['replacements'][label]
                self.assertEqual(replacement['overlapping_global_definitions'][bridge.selected.counter.OWNER],
                                 {'aggregate_count': 1, 'provider_count': 1})
                self.assertEqual(replacement['original_bytes'], replacement['provider_bytes'])
            self.assertIn('not a source-defined alias', obs['artificial_alias']['mechanism'])

    def test_real_negative_controls(self):
        bridge.run(BASELINE)  # Establish a successful unmodified run before controls.
        observer = bridge.selected
        original = subprocess.run
        for language in ('c', 'cpp'):
            for control in ('missing', 'offset', 'tamper'):
                hits = []
                def run(args, *a, **kw):
                    texts = list(map(str, args))
                    backed = '--allow-multiple-definition' in texts
                    provider = next((Path(x) for x in texts if x.endswith('source-counter-data\\unit.o') or
                                     x.endswith('source-counter-data/unit.o')), None)
                    if (backed and '-T' in texts and provider and provider.parent.parent.name == language
                            and any(x.endswith('baseline-witness.elf') for x in texts) and not hits):
                        hits.append((language, texts))
                        args = list(args)
                        if control == 'missing':
                            args = [x for x in args if str(x) != str(provider)]
                        elif control == 'offset':
                            args = [str(x) + '+2' if str(x) == '--defsym=' + observer.counter.ALIAS + '=' + observer.counter.OWNER else x for x in args]
                        else:
                            elf = ELF(provider)
                            raw = bytearray(provider.read_bytes())
                            raw[elf.byname[observer.counter.DATA]['offset']] ^= 1
                            provider.write_bytes(raw)
                    return original(args, *a, **kw)
                # Capture the parser provided to the actual observer, not a substitute checker.
                observe = observer.observe
                def capture(mode, old, new, work, parser, linker, mapping):
                    nonlocal ELF
                    ELF = parser
                    return observe(mode, old, new, work, parser, linker, mapping)
                ELF = None
                with self.subTest(language=language, control=control), \
                     patch.object(observer, 'observe', side_effect=capture), \
                     patch.object(observer.subprocess, 'run', side_effect=run):
                    with self.assertRaises(ValueError) as error:
                        bridge.run(BASELINE)
                    self.assertEqual(len(hits), 1, 'target link was not intercepted')
                    expected = {'missing': 'witness link baseline', 'offset': 'provider binding',
                                'tamper': 'provider BIN mismatch'}[control]
                    self.assertIn(expected, str(error.exception))


if __name__ == '__main__':
    unittest.main()
