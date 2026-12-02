#!/usr/bin/env python3
"""Targeted in-memory D754 negative tests against fresh aggregate objects."""
import copy
from pathlib import Path
import runpy
import unittest

HERE = Path(__file__).resolve().parent
A = runpy.run_path(str(HERE / 'audit.py'))

class Mutations(unittest.TestCase):
    def test_d754(self):
        for work in ('run-normal', 'run-optimized'):
            w = HERE / work
            ELF = runpy.run_path(str(w / 'tree/src/native/tx_candidate/postpass/elf32.py'))['ELF']
            for mode in ('c', 'cpp'):
                for linked in (False, True):
                    kind = 'candidate-aliases' if linked else 'unplaced'
                    e = ELF(w / 'aggregate' / f'NOT-FLASHABLE-{kind}-{mode}.o')
                    check = lambda: A['check_d754'](e, linked)
                    check()
                    s = A['unique'](e, 'tsl9_state_leaf_entry_d754')
                    alias = A['unique'](e, 'tsl9_events_external_d754')
                    witness = A['unique'](e, 'd754_witness')
                    rel = [r for r in e.relocations if r['owner'] == '.leaf_d754']
                    caller = next(r for r in e.relocations if r['symbol'] is alias)
                    rs = next(x for x in e.sections if x['name'] == '.rela.leaf_d754')
                    label = 'd754 linked' if linked else 'd754 unplaced'
                    # Model a second valid symtab without changing the parsed symbol inventory.
                    original_link = rs['link']
                    second_index = len(e.sections)
                    second_section = copy.copy(e.sections[original_link])
                    second_section['index'] = second_index
                    second_section['name'] = '.symtab.mock'
                    e.sections.append(second_section)
                    e.symbol_tables[second_index] = [copy.copy(x) for x in e.symbol_tables[original_link]]
                    try:
                        rs['link'] = second_index
                        with self.subTest(work=work, mode=mode, linked=linked, reason='relocation symtab identity'):
                            with self.assertRaises(ValueError) as exc: check()
                            self.assertEqual(str(exc.exception), label + ' relocation symtab identity')
                    finally:
                        rs['link'] = original_link
                        del e.symbol_tables[second_index]
                        e.sections.pop()
                    cases = [(rs, 'info', 0, 'relocation sh_info'),
                             (rs, 'link', 0, 'relocation sh_link'),
                             (rs, 'size', 36, 'relocation bounds'),
                             (witness, 'size', 1, 'witness'), (alias, 'size', 1, 'alias'),
                             (rel[0], 'symbol', copy.copy(witness), 'HI/LO identity'),
                             (rel[1], 'symbol', copy.copy(rel[1]['symbol']), 'RELAX null symbol'),
                             (rel[2], 'offset', 5, 'HI/LO RELAX inventory'),
                             (caller, 'symbol', copy.copy(alias), 'caller identity'),
                             (caller, 'offset', 7, 'caller inventory'),
                             (s, 'size', 9, 'definition')]
                    for obj, key, value, reason in cases:
                        with self.subTest(work=work, mode=mode, linked=linked, reason=reason):
                            old = obj[key]
                            try:
                                obj[key] = value
                                with self.assertRaises(ValueError) as exc: check()
                                self.assertEqual(str(exc.exception), label + ' ' + reason)
                            finally:
                                obj[key] = old

if __name__ == '__main__': unittest.main()
