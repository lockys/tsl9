#!/usr/bin/env python3
"""Mutate actual ELF relocations and label bindings; no device operation."""
import os
from pathlib import Path
import runpy
import struct
import tempfile
import unittest

import aggregate_insert_probe as aggregate
import selected_link_probe as probe
import selected_layout_inventory as inventory

BASELINE = Path(os.environ.get('TSL9_AGGREGATE_BASELINE',
    r'C:\Users\locky\AppData\Local\Temp\tsl9-105c4-aggregate-baseline-3a37d4ba86d6482b9402d3b0ae4080db'))
ELF = runpy.run_path(str(aggregate.PARSER))['ELF']


class ActualCallerPairs(unittest.TestCase):
    def test_actual_baseline_and_mutations(self):
        for mode in ('c', 'cpp'):
            source = ELF(BASELINE / ('NOT-FLASHABLE-candidate-aliases-' + mode + '.o'))
            self.assertEqual(len(probe.verify_prelink_pairs(source, inventory.TARGET)), 2)
            for caller, off, _ in probe.CALLERS:
                sec = source.byname[caller]
                relas = [s for s in source.sections if s['type'] == 4 and s['info'] == sec['index']]
                self.assertEqual(len(relas), 1)
                rela = relas[0]
                entries = {struct.unpack_from('<I', source.raw, pos)[0]: pos
                           for pos in range(rela['offset'], rela['offset'] + rela['size'], 12)}
                hi, lo = entries[off], entries[off + 4]
                hi_info = struct.unpack_from('<I', source.raw, hi + 4)[0]
                lo_info = struct.unpack_from('<I', source.raw, lo + 4)[0]
                label_index = lo_info >> 8
                symtab = source.sections[rela['link']]
                label_value = symtab['offset'] + label_index * 16 + 4
                mutations = ((hi + 4, hi_info ^ 1, 'caller HI20'),
                             (hi + 8, 1, 'caller HI20'),
                             (lo + 4, lo_info ^ 1, 'caller LO12'),
                             (lo + 8, 1, 'caller LO12'),
                             (lo + 4, (hi_info & ~255) | (lo_info & 255), 'target HI20 inventory'),
                             (label_value, off + 1, 'caller LO12 label'))
                for position, replacement, reason in mutations:
                    with self.subTest(mode=mode, caller=caller, position=position, reason=reason), tempfile.TemporaryDirectory() as td:
                        raw = bytearray(source.raw)
                        struct.pack_into('<I', raw, position, replacement)
                        path = Path(td) / 'mutated.o'
                        path.write_bytes(raw)
                        with self.assertRaisesRegex(ValueError, reason):
                            probe.verify_prelink_pairs(ELF(path), inventory.TARGET)


if __name__ == '__main__':
    unittest.main()
