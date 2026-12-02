#!/usr/bin/env python3
import unittest
import diagnose as d


class Tests(unittest.TestCase):
    def test_non_d754_section_mutation_rejected_by_baseline(self):
        data, ELF = d.load_inputs()
        raw = data['seven-unplaced-c']
        e = ELF(d.MemoryFile(raw))
        s = next(s for s in e.sections if s['name'].startswith('.text.') and s['size'] and 'd754' not in s['name'].lower())
        changed = bytearray(raw)
        changed[s['offset']] ^= 1
        with self.assertRaisesRegex(ValueError, 'input identity mismatch'):
            d.verify_identity('seven-unplaced-c', bytes(changed))
        before = d.inventory(ELF, raw)
        after = d.inventory(ELF, bytes(changed))
        self.assertFalse(d.delta(before['sections'], after['sections'])['equal'])

    def test_deterministic_and_duplicate_preservation(self):
        data, ELF = d.load_inputs()
        self.assertEqual(d.key(d.build(data, ELF)), d.key(d.build(data, ELF)))
        self.assertFalse(d.delta([{'x': 1}, {'x': 1}], [{'x': 1}])['equal'])

if __name__ == '__main__': unittest.main()
