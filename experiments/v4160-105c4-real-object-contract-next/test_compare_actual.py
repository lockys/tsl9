#!/usr/bin/env python3
"""Exercise survey projections on freshly compiled objects, including mutations.

These are regression controls, not a complete ELF or firmware acceptance gate.
"""
import struct
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch
import compare_actual as survey


class ActualObjects(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.helper = survey.load_helper()
        cls.objects = {}
        real_run = subprocess.run

        def capture(args, **kwargs):
            result = real_run(args, **kwargs)
            if result.returncode == 0 and '-o' in args:
                path = Path(args[args.index('-o') + 1])
                cls.objects[(path.parent.parent.name, path.parent.name)] = path.read_bytes()
            return result

        with patch.object(survey.subprocess, 'run', side_effect=capture):
            cls.report = survey.run()
        if len(cls.objects) != 6:
            raise ValueError('did not capture six actual object files')

    def test_observed_comparisons_and_signatures(self):
        self.assertFalse(self.report['passed'])
        for language in ('c', 'cpp'):
            case = self.report['cases'][language]
            with self.subTest(language=language):
                self.assertTrue(case['non_target_sections_equal'])
                self.assertTrue(case['checked_section_headers_equal'])
                self.assertEqual(case['checked_section_header_count'], 115)
                self.assertTrue(case['relocations_equal_normalizing_target_definition'])
                self.assertTrue(case['relocation_header_inventory_equal'])
                self.assertEqual(case['relocation_header_count'], 86)
                self.assertFalse(case['non_target_symbol_multisets_equal'])
                self.assertGreater(case['non_target_symbol_raw_difference_count'], 0)
                self.assertTrue(case['non_target_symbols_equal_normalizing_local_mapping_ordinals'])
                self.assertEqual(case['unexpected_original_target_section_symbols'], [])
                self.assertEqual(case['unexpected_split_target_section_symbols'], [])
                self.assertEqual(len(case['incoming_target_relocations']), 2)
                original = case['original_addrsig_names']
                self.assertEqual(original.count(survey.NAME), 1)
                self.assertEqual([x for x in original if x != survey.NAME], case['split_addrsig_names'])
                self.assertEqual(case['leaf_addrsig_names'], [survey.NAME])
                self.assertTrue(case['addrsig_non_target_identities_equal'])
                self.assertEqual(case['addrsig_original_target_count'], 1)
                self.assertEqual(case['addrsig_leaf_identities'], [(survey.NAME,)])

    def test_real_section_and_relocation_mutations(self):
        for language in ('c', 'cpp'):
            raw = self.objects[(language, 'original')]
            obj = self.helper.inspect(raw)
            with self.subTest(language=language, mutation='section'):
                sec = next(s for s in obj['sections'] if s['type'] == 1 and s['name'].startswith('.text.') and s['name'] != '.text.' + survey.NAME and s['size'] > 0)
                changed = bytearray(raw); changed[sec['offset']] ^= 1
                other = self.helper.inspect(changed)
                self.assertNotEqual(survey.semantic_sections(obj), survey.semantic_sections(other))
            with self.subTest(language=language, mutation='relocation addend'):
                rel = next(r for r in obj['relocations'] if r['type'] == 4 and r['entries'])
                sec = obj['sections'][rel['section']]
                changed = bytearray(raw); changed[sec['offset'] + 8] ^= 1
                other = self.helper.inspect(changed)
                self.assertNotEqual(survey.relocation_rows(obj), survey.relocation_rows(other))

    def test_selected_section_header_fields_and_index_shift(self):
        for language in ('c', 'cpp'):
            raw = self.objects[(language, 'original')]
            obj = self.helper.inspect(raw)
            split = self.helper.inspect(self.objects[(language, 'split')])
            inventory = survey.checked_section_header_inventory(obj)
            self.assertEqual(inventory, survey.checked_section_header_inventory(split))
            before = {s['name']: s['index'] for s in obj['sections'] if s['name'] in inventory}
            after = {s['name']: s['index'] for s in split['sections'] if s['name'] in inventory}
            self.assertTrue(any(before[n] != after[n] for n in before))
            sec = next(s for s in obj['sections'] if s['name'] in inventory and s['type'] == 1 and s['flags'] == 6)
            shoff = struct.unpack_from('<I', raw, 32)[0]
            for field_offset, value, error in ((24, obj['symtab_index'], 'nonzero selected'),
                                                (28, 1, 'nonzero selected'),
                                                (8, 0x86, 'unsupported selected')):
                with self.subTest(language=language, field_offset=field_offset):
                    changed = bytearray(raw)
                    struct.pack_into('<I', changed, shoff + 40 * sec['index'] + field_offset, value)
                    mutated = self.helper.inspect(changed)
                    with self.assertRaisesRegex(ValueError, error):
                        survey.checked_section_header_inventory(mutated)

    def test_non_target_symbol_mutation_is_detected(self):
        for language in ('c', 'cpp'):
            raw = self.objects[(language, 'original')]
            obj = self.helper.inspect(raw)
            sym = next(s for s in obj['symbols'] if s['bind'] == 1 and s['name'] != survey.NAME and s['section'].startswith('.text.') and s['size'] > 0)
            tab = obj['sections'][obj['symtab_index']]
            changed = bytearray(raw)
            struct.pack_into('<I', changed, tab['offset'] + 16 * sym['index'] + 8, sym['size'] + 1)
            mutated = self.helper.inspect(changed)
            with self.subTest(language=language):
                self.assertNotEqual(survey.non_target_symbols(obj, True), survey.non_target_symbols(mutated, True))

    def test_non_target_alias_in_target_section_is_reported(self):
        for language in ('c', 'cpp'):
            raw = self.objects[(language, 'original')]
            obj = self.helper.inspect(raw)
            sym = next(s for s in obj['symbols'] if s['bind'] == 1 and s['name'] != survey.NAME and s['section'].startswith('.text.') and s['size'] > 0)
            target = next(s for s in obj['symbols'] if s['name'] == survey.NAME)
            tab = obj['sections'][obj['symtab_index']]
            changed = bytearray(raw)
            struct.pack_into('<H', changed, tab['offset'] + 16 * sym['index'] + 14, target['shndx'])
            mutated = self.helper.inspect(changed)
            with self.subTest(language=language):
                self.assertEqual(survey.unexpected_target_section_symbols(obj), [])
                self.assertEqual([s[0] for s in survey.unexpected_target_section_symbols(mutated)], [sym['name']])

    def test_addrsig_same_name_different_symbol_metadata(self):
        symbol = {'name': 'same', 'section': '.text.a', 'value': 0, 'size': 4,
                  'bind': 0, 'type': 2, 'other': 0}
        other = dict(symbol, section='.text.b')
        obj = {'symtab_index': 2, 'addrsig': {'link': 2, 'entries': [{'numeric_symtab_candidate': symbol}]}}
        redirected = {'symtab_index': 2, 'addrsig': {'link': 2, 'entries': [{'numeric_symtab_candidate': other}]}}
        self.assertEqual(survey.sig_names(obj), survey.sig_names(redirected))
        self.assertNotEqual(survey.sig_identities(obj), survey.sig_identities(redirected))
        # Identical projected metadata remains indistinguishable; this is not a complete ELF identity proof.
        indistinguishable = {'symtab_index': 2, 'addrsig': {'link': 2, 'entries': [{'numeric_symtab_candidate': dict(symbol)}]}}
        self.assertEqual(survey.sig_identities(obj), survey.sig_identities(indistinguishable))

    def test_real_addrsig_link_and_target_metadata_mutations(self):
        for language in ('c', 'cpp'):
            raw = self.objects[(language, 'original')]
            obj = self.helper.inspect(raw)
            with self.subTest(language=language, mutation='unlinked addrsig'):
                shoff = struct.unpack_from('<I', raw, 32)[0]
                changed = bytearray(raw)
                struct.pack_into('<I', changed, shoff + 40 * obj['addrsig']['section'] + 24, 0)
                parsed = self.helper.inspect(changed)
                with self.assertRaisesRegex(ValueError, 'not linked'):
                    survey.sig_names(parsed)
                with self.assertRaisesRegex(ValueError, 'not linked'):
                    survey.sig_identities(parsed)
            with self.subTest(language=language, mutation='target size'):
                sym = next(s for s in obj['symbols'] if s['name'] == survey.NAME)
                tab = obj['sections'][obj['symtab_index']]
                changed = bytearray(raw)
                struct.pack_into('<I', changed, tab['offset'] + 16 * sym['index'] + 8, sym['size'] + 1)
                parsed = self.helper.inspect(changed)
                with self.assertRaisesRegex(ValueError, 'target symbol metadata'):
                    self.helper.check_target(parsed, 'original', bytes.fromhex('034535007115133515008280'))


if __name__ == '__main__':
    unittest.main(verbosity=2)
