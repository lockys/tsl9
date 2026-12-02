#!/usr/bin/env python3
"""Narrow real-object relocation-header diagnostic, not a general ELF validator."""
import copy
import struct
import unittest

import test_compare_actual as fixtures


relocation_header_inventory = fixtures.survey.relocation_header_inventory


class RelocationHeaderProfile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixtures.ActualObjects.setUpClass()
        cls.helper = fixtures.ActualObjects.helper
        cls.objects = fixtures.ActualObjects.objects

    def test_real_profiles_and_shifted_indices(self):
        for lang in ('c', 'cpp'):
            a = self.helper.inspect(self.objects[lang, 'original'])
            b = self.helper.inspect(self.objects[lang, 'split'])
            projection = relocation_header_inventory(a)
            self.assertEqual(len(projection), 86)
            self.assertEqual(projection, relocation_header_inventory(b))
            left = {a['sections'][r['section']]['name']: r['target'] for r in a['relocations']}
            right = {b['sections'][r['section']]['name']: r['target'] for r in b['relocations']}
            self.assertTrue(any(left[name] != right[name] for name in left))

    def test_real_header_mutations(self):
        for lang in ('c', 'cpp'):
            raw = self.objects[lang, 'original']
            obj = self.helper.inspect(raw)
            rel = obj['relocations'][0]
            # A different large section keeps every relocation offset in bounds,
            # so the parser accepts the changed index but the profile rejects it.
            max_offset = max(e['offset'] for e in rel['entries'])
            other = next(s for s in obj['sections'] if s['index'] != rel['target']
                         and s['type'] == 1 and s['size'] > max_offset)
            shoff = struct.unpack_from('<I', raw, 32)[0]
            off = shoff + 40 * rel['section']
            for field, value, expected in ((28, other['index'], 'target name mismatch'),
                                            (8, 0, 'unsupported relocation header')):
                with self.subTest(lang=lang, field=field):
                    changed = bytearray(raw)
                    struct.pack_into('<I', changed, off + field, value)
                    parsed = self.helper.inspect(changed)
                    if field == 8:
                        # The older entry-only comparison does not see sh_flags.
                        self.assertEqual(fixtures.survey.relocation_rows(obj),
                                         fixtures.survey.relocation_rows(parsed))
                    with self.assertRaisesRegex(ValueError, expected):
                        relocation_header_inventory(parsed)
            changed = bytearray(raw)
            struct.pack_into('<I', changed, off + 24, 0)
            with self.assertRaisesRegex(ValueError, 'relocation sh_link'):
                self.helper.inspect(changed)

    def test_ambiguous_target_identity_is_rejected(self):
        for lang in ('c', 'cpp'):
            obj = self.helper.inspect(self.objects[lang, 'original'])
            altered = copy.deepcopy(obj)
            target_index = altered['relocations'][0]['target']
            other_index = next(s['index'] for s in altered['sections']
                               if s['index'] != target_index and s['type'] == 1)
            altered['sections'][other_index]['name'] = altered['sections'][target_index]['name']
            with self.assertRaisesRegex(ValueError, 'ambiguous relocation target name'):
                relocation_header_inventory(altered)


if __name__ == '__main__':
    unittest.main(verbosity=2)
