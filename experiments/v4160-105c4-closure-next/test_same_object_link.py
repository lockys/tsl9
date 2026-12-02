#!/usr/bin/env python3
import os
from pathlib import Path
import struct
import unittest
from unittest.mock import patch

import same_object_link as bridge

BASELINE = Path(os.environ.get('TSL9_AGGREGATE_BASELINE',
    r'C:\Users\locky\AppData\Local\Temp\tsl9-105c4-aggregate-baseline-3a37d4ba86d6482b9402d3b0ae4080db'))


class SameObjectLink(unittest.TestCase):
    def test_real_both_languages(self):
        report = bridge.run(BASELINE)
        self.assertEqual(report['status'], 'CONDITIONAL_SELECTED_LINK_PASS')
        self.assertFalse(report['passed'])
        for mode in ('c', 'cpp'):
            case = report['selected_link']['cases'][mode]
            selected = case['placed_observation']
            self.assertEqual(selected['bin_comparison']['different_bytes'], 0)
            self.assertEqual(selected['selected_bytes_sha256'], 'bec33ad5e949bcde7f12711a73fdcca773a043e615089d5dabcffdd7a174d35a')
            self.assertTrue(selected['zero_pt_load'])
            self.assertEqual(len(selected['prelink_relocation_pairs']['candidate']), 2)
            self.assertTrue(case['missing_leaf_detected'])
            self.assertTrue(case['wrong_predicate_detected'])

    def test_real_candidate_leaf_mutations(self):
        original = bridge.selected.observe
        for language, mutation in ((language, mutation) for language in ('c', 'cpp')
                                   for mutation in ('missing', 'decodable')):
            def alter(mode, old, new, work, ELF, linker, mapping):
                if mode != language:
                    return original(mode, old, new, work, ELF, linker, mapping)
                elf = ELF(new)
                section = elf.byname['.leaf']
                raw = bytearray(new.read_bytes())
                if mutation == 'missing':
                    # Remove its section identity while leaving the ELF decodable.
                    pos = struct.unpack_from('<I', raw, 32)[0] + 40 * section['index']
                    struct.pack_into('<I', raw, pos, 0)
                else:
                    # 0x1571 -> 0x1575 remains a valid compressed ADDI encoding.
                    raw[section['offset'] + 4] = 0x75
                bad = work / ('candidate-' + mutation + '.o')
                bad.write_bytes(raw)
                return original(mode, old, bad, work, ELF, linker, mapping)
            with self.subTest(language=language, mutation=mutation), patch.object(bridge.selected, 'observe', side_effect=alter):
                message = 'caller or target section missing' if mutation == 'missing' else 'placed sections differ'
                with self.assertRaisesRegex(ValueError, message):
                    bridge.run(BASELINE)

    def test_aggregate_comparisons_fail_closed(self):
        original = bridge.aggregate.experiment
        checks = (('c', 'other_allocated_sections_equal', False),
                  ('cpp', 'global_weak_undefined_names_equal', False),
                  ('c', 'alias_relocation_projection_equal', 1),
                  ('cpp', 'alias_undefined_names_equal', None))
        for language, field, value in checks:
            def alter(*args, **kwargs):
                result = original(*args, **kwargs)
                if value is None:
                    del result['cases'][language][field]
                else:
                    result['cases'][language][field] = value
                return result
            with self.subTest(language=language, field=field), patch.object(bridge.aggregate, 'experiment', side_effect=alter):
                with self.assertRaisesRegex(ValueError, field):
                    bridge.run(BASELINE)

    def test_absent_baseline_fails_closed(self):
        with self.assertRaises(OSError):
            bridge.run(BASELINE / 'definitely-missing')


if __name__ == '__main__':
    unittest.main(verbosity=2)
