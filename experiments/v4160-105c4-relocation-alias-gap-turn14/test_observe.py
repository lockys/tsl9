import struct
import unittest
from pathlib import Path
from unittest.mock import patch

import observe as o


class FreshObjectTests(unittest.TestCase):
    def test_extra_incoming_and_count_guard(self):
        read = Path.read_bytes
        def altered(path):
            data = read(path)
            if path.name not in ('c-original.o', 'c-split.o', 'cpp-original.o', 'cpp-split.o'):
                return data
            mode = 'undef' if '-split.' in path.name else 'def'
            parsed = o.parse(data, mode)
            target = parsed['target']
            entry = next(r for r in parsed['all_relocs'] if r['provenance']['symbol_index'] == target['index'])
            section = entry['raw']['relocation_section']
            changed = bytearray(data)
            changed.extend(data[section['sh_offset']:section['sh_offset'] + section['sh_size']])
            changed.extend(struct.pack('<IIi', entry['canonical'][3], target['index'] << 8 | entry['canonical'][4], 0))
            struct.pack_into('<II', changed, section['header_offset'] + 16, len(data), section['sh_size'] + 12)
            return bytes(changed)
        # Mutation self-tests require an unmodified baseline; isolate the injected objects
        # to the production inventory and bypass unrelated comparison guards.
        with patch.object(Path, 'read_bytes', altered), patch.object(o, 'relocation_gap_mutations', return_value=[]), patch.object(o, 'target_alias_mutations', return_value=[]):
            result = o.run_split()
        self.assertFalse(result['passed'])
        self.assertEqual(result['target_alias_status'], 'unapproved')
        for mode in ('c', 'cpp'):
            for variant in ('original', 'split'):
                details = result['modes'][mode]
                gap = details['relocation_alias_gap'][variant]
                self.assertEqual(gap['errors'], ['target incoming relocation set mismatch', 'inventory_count_guard_failed'])
                self.assertEqual(gap['total'], 116)
                self.assertEqual(len(details['raw_relocations'][variant]), 116)
                self.assertFalse(details['relocation_counts_match'][variant])

    def test_posthash_failure_discards_records(self):
        read = Path.read_bytes
        calls = 0
        def altered(path):
            nonlocal calls
            data = read(path)
            if path == o.BASELINE:
                calls += 1
                if calls > 1:
                    return data + b'changed'
            return data
        with patch.object(Path, 'read_bytes', altered):
            result = o.run_split()
        self.assertEqual(result['error'], 'input changed during observation')
        self.assertEqual(result['modes'], {})
        self.assertFalse(result['passed'])
        self.assertFalse(result['all_relocation_checks_passed'])
        self.assertEqual(result['target_alias_status'], 'unapproved')


if __name__ == '__main__':
    unittest.main()
