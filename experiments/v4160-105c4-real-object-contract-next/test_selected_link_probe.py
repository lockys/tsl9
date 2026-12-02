#!/usr/bin/env python3
import os
from pathlib import Path
import unittest

import aggregate_insert_probe as aggregate
import selected_link_probe as probe

BASELINE = Path(os.environ.get('TSL9_AGGREGATE_BASELINE',
    r'C:\Users\locky\AppData\Local\Temp\tsl9-105c4-aggregate-baseline-3a37d4ba86d6482b9402d3b0ae4080db'))


class SelectedLinkTests(unittest.TestCase):
    def test_paired_actual_links(self):
        result = aggregate.experiment(BASELINE, placed_observer=probe.observe)
        self.assertFalse(result['passed'])
        for mode in ('c', 'cpp'):
            with self.subTest(mode=mode):
                entry = result['cases'][mode]['placed_observation']
                self.assertEqual((entry['selected_sections'], entry['selected_bytes']), (6278, 73672))
                self.assertTrue(entry['baseline_candidate_selected_sections_equal'])
                self.assertTrue(entry['zero_pt_load'])
                self.assertEqual(entry['target_bytes'], '034535007115133515008280')
                self.assertEqual(entry['bin_comparison']['different_bytes'], 0)
                self.assertEqual(entry['bin_comparison']['different_sections'], 0)
                self.assertEqual(entry['selected_bytes_sha256'],
                                 'bec33ad5e949bcde7f12711a73fdcca773a043e615089d5dabcffdd7a174d35a')
                self.assertEqual(set(entry['strict_undefined']['baseline']), set(probe.WITNESSES))
                self.assertEqual(entry['strict_undefined']['baseline'], entry['strict_undefined']['candidate'])

    def test_bin_comparison_real_bytes_and_negative_controls(self):
        reference = aggregate.survey.load_helper().snapshot()['bin']
        row = {'name': 'target', 'start': 0x105c4, 'size': 12}
        data = reference[0x105c4 - 0x8000:0x105d0 - 0x8000]
        snapshot = (1, 6, 0x105c4, 12, data)
        self.assertEqual(probe.compare_to_reference([row], [snapshot], reference)['different_bytes'], 0)
        mutated = bytearray(data)
        mutated[-1] ^= 1
        changed = probe.compare_to_reference([row], [(*snapshot[:4], bytes(mutated))], reference)
        self.assertEqual((changed['different_bytes'], changed['different_sections']), (1, 1))
        self.assertEqual(changed['sections'][0]['first_address'], 0x105cf)
        with self.assertRaisesRegex(ValueError, 'reference projection length'):
            probe.compare_to_reference([row], [], reference)
        with self.assertRaisesRegex(ValueError, 'selected reference bounds'):
            probe.compare_to_reference([row], [(*snapshot[:4], data[:-1])], reference)
        with self.assertRaisesRegex(ValueError, 'selected reference bounds'):
            probe.compare_to_reference([dict(row, start=0x7fff)], [snapshot], reference)

    def test_caller_pair_decoder_and_mutations(self):
        for pc, raw in ((0x1094c, '17050000130585c7'), (0x10be4, '970600009386069e')):
            with self.subTest(pc=pc):
                pair = bytes.fromhex(raw)
                self.assertEqual(probe.decode_pcrel_pair(pair, pc), 0x105c4)
                damaged = bytearray(pair)
                damaged[0] ^= 1
                with self.assertRaisesRegex(ValueError, 'caller AUIPC'):
                    probe.decode_pcrel_pair(damaged, pc)
                damaged = bytearray(pair)
                damaged[5] ^= 0x80
                with self.assertRaisesRegex(ValueError, 'caller ADDI'):
                    probe.decode_pcrel_pair(damaged, pc)
                with self.assertRaisesRegex(ValueError, 'caller pair width'):
                    probe.decode_pcrel_pair(pair[:-1], pc)

    def test_actual_leaf_mutation_is_detected_after_link(self):
        def mutate(mode, baseline, candidate, work, ELF, linker, mapping):
            elf = ELF(candidate)
            raw = bytearray(candidate.read_bytes())
            sec = elf.byname['.leaf']
            raw[sec['offset']] ^= 1
            bad = work / 'candidate-real-leaf-bit-flip.o'
            bad.write_bytes(raw)
            return probe.observe(mode, baseline, bad, work, ELF, linker, mapping)
        with self.assertRaisesRegex(ValueError, 'placed sections differ'):
            aggregate.experiment(BASELINE, placed_observer=mutate)


if __name__ == '__main__':
    unittest.main()
