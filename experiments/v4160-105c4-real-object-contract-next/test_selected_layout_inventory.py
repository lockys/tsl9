#!/usr/bin/env python3
import json
import os
from pathlib import Path
import runpy
import unittest

import aggregate_insert_probe as aggregate
import selected_layout_inventory as inventory

BASELINE = Path(os.environ.get('TSL9_AGGREGATE_BASELINE',
    r'C:\Users\locky\AppData\Local\Temp\tsl9-105c4-aggregate-baseline-3a37d4ba86d6482b9402d3b0ae4080db'))


class LayoutInventoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        elf = runpy.run_path(str(aggregate.PARSER))['ELF']
        cls.sections = elf(BASELINE / 'NOT-FLASHABLE-candidate-aliases-c.o').sections
        cls.mapping = json.loads((aggregate.ROOT / 'src/compact-layout.json').read_bytes())

    def test_actual_profiles(self):
        result = inventory.experiment(BASELINE)
        self.assertFalse(result['passed'])
        for mode, discarded in (('c', 46), ('cpp', 47)):
            with self.subTest(mode=mode):
                p = result['modes'][mode]
                self.assertEqual((len(p['selected']), p['selected_bytes']), (6278, 73672))
                self.assertEqual(len(p['discarded_allocated_names']), discarded)
                self.assertEqual(p['unselected_reference_bytes'], 3128)
                self.assertEqual([(g['start'], g['end_exclusive'], g['size']) for g in p['unselected_ranges']],
                                 [(0x14056, 0x14c8a, 3124), (0x1a69c, 0x1a6a0, 4)])
                target = [s for s in p['selected'] if s['name'] == inventory.TARGET]
                self.assertEqual(target, [{'name': inventory.TARGET, 'start': 0x105c4, 'size': 12}])
                self.assertEqual(p['candidate_rule']['input_name'], '.leaf')

    def test_partition_boundaries_and_negative_controls(self):
        reference = bytes([42]) * 0x12c00
        rows = [{'start': 0x8000, 'size': 2}, {'start': 0x8004, 'size': 3},
                {'start': 0x1abff, 'size': 1}]
        gaps = inventory.unselected_ranges(rows, reference)
        self.assertEqual([(g['start'], g['end_exclusive']) for g in gaps],
                         [(0x8002, 0x8004), (0x8007, 0x1abff)])
        self.assertEqual(sum(g['size'] for g in gaps) + 6, len(reference))
        self.assertEqual(inventory.unselected_ranges([{'start': 0x8000, 'size': len(reference)}], reference), [])
        with self.assertRaisesRegex(ValueError, 'reference size'):
            inventory.unselected_ranges(rows, reference[:-1])
        for bad in ([{'start': 0x7fff, 'size': 1}], [{'start': 0x8000, 'size': 0}],
                    [{'start': 0x1abff, 'size': 2}],
                    [{'start': 0x8000, 'size': 3}, {'start': 0x8002, 'size': 1}]):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, 'selection order or bounds'):
                inventory.unselected_ranges(bad, reference)

    def test_duplicate_and_overlap_rejected(self):
        target = next(s for s in self.sections if s['name'] == inventory.TARGET)
        with self.assertRaisesRegex(ValueError, 'duplicate section name'):
            inventory.plan(self.sections + [target.copy()], self.mapping)
        overlapping = target.copy()
        overlapping['name'] = '.text.synthetic_105c5'
        with self.assertRaisesRegex(ValueError, 'overlap'):
            inventory.plan(self.sections + [overlapping], self.mapping)

    def test_target_and_leaf_collision_rejected(self):
        modified = [s.copy() for s in self.sections]
        target = next(s for s in modified if s['name'] == inventory.TARGET)
        target['size'] = 11
        with self.assertRaisesRegex(ValueError, 'target selection'):
            inventory.plan(modified, self.mapping)
        collision = target.copy()
        collision['name'] = '.leaf'
        with self.assertRaisesRegex(ValueError, 'baseline leaf collision'):
            inventory.plan(self.sections + [collision], self.mapping)

    def test_excluded_range_rejected(self):
        target = next(s for s in self.sections if s['name'] == inventory.TARGET).copy()
        target['name'] = '.text.synthetic_14056'
        with self.assertRaisesRegex(ValueError, 'excluded range'):
            inventory.plan(self.sections + [target], self.mapping)


if __name__ == '__main__':
    unittest.main()
