#!/usr/bin/env python3
"""In-memory negative tests against both recorded aggregate variants."""
import copy
import unittest

import audit


class AuditMutations(unittest.TestCase):
    def test_recorded_and_mutations(self):
        for mode in ('c', 'cpp'):
            base = audit.ELF(audit.RUN / 'aggregate' / f'NOT-FLASHABLE-unplaced-{mode}.o')
            linked = audit.ELF(audit.RUN / 'aggregate' / f'NOT-FLASHABLE-candidate-aliases-{mode}.o')
            audit.audit(base, linked)

            def instruction(e, section, offset, mask):
                start = next(s['offset'] for s in e.sections if s['name'] == section) + offset
                raw = bytearray(e.raw)
                word = int.from_bytes(raw[start:start + 4], 'little') ^ mask
                raw[start:start + 4] = word.to_bytes(4, 'little')
                e.raw = bytes(raw)

            def wrong_anchor(e, _):
                rel = next(r for r in e.relocations if r['owner'] == audit.SEC and r['type'] == 24)
                rel['symbol'] = next(s for s in e.symbols if s['name'] == '.Lpcrel_hi0' and s['index'] != rel['symbol']['index'])

            def alias_field(field, value):
                def change(_, obj):
                    audit.unique_symbol(obj, audit.ALIAS)[field] = value
                return change

            def duplicate_section(obj, name):
                section = next(s for s in obj.sections if s['name'] == name)
                obj.sections.append(copy.deepcopy(section))

            def short_read(obj):
                section = obj.sections[audit.unique_symbol(obj, audit.LEAF)['index']]
                obj.raw = obj.raw[:section['offset'] + 8]

            cases = [
                ('duplicate leaf section', lambda e, _: duplicate_section(e, audit.SEC), 'duplicate section names'),
                ('duplicate unrelated section', lambda e, _: duplicate_section(e, '.symtab'), 'duplicate section names'),
                ('duplicate linked section', lambda _, obj: duplicate_section(obj, audit.SEC), 'duplicate section names'),
                ('truncated leaf section', lambda e, _: e.sections[audit.unique_symbol(e, audit.LEAF)['index']].__setitem__('size', 8), 'leaf section bounds'),
                ('truncated linked leaf section', lambda _, obj: obj.sections[audit.unique_symbol(obj, audit.LEAF)['index']].__setitem__('size', 8), 'leaf section bounds'),
                ('short leaf read', lambda e, _: short_read(e), 'leaf instruction bounds'),
                ('short linked leaf read', lambda _, obj: short_read(obj), 'leaf instruction bounds'),
                ('same-name anchor', wrong_anchor, 'LO anchor section/value'),
                ('anchor offset', lambda e, _: next(r for r in e.relocations if r['owner'] == audit.SEC and r['type'] == 24)['symbol'].__setitem__('value', 4), 'LO anchor section/value'),
                ('HI opcode', lambda e, _: instruction(e, audit.SEC, 0, 4), 'HI opcode'),
                ('HI rd', lambda e, _: instruction(e, audit.SEC, 0, 1 << 7), 'HI rd'),
                ('LO opcode', lambda e, _: instruction(e, audit.SEC, 4, 4), 'LO opcode/funct3'),
                ('LO funct3', lambda e, _: instruction(e, audit.SEC, 4, 1 << 12), 'LO opcode/funct3'),
                ('LO rd', lambda e, _: instruction(e, audit.SEC, 4, 1 << 7), 'LO registers'),
                ('LO rs1', lambda e, _: instruction(e, audit.SEC, 4, 1 << 15), 'LO registers'),
                ('JAL opcode', lambda e, _: instruction(e, audit.CALLER, 4, 4), 'caller JAL opcode'),
                ('JAL rd', lambda e, _: instruction(e, audit.CALLER, 4, 1 << 7), 'caller JAL rd'),
                ('JAL relocation', lambda e, _: next(r for r in e.relocations if r['symbol']['name'] == audit.ALIAS).__setitem__('type', 18), 'caller alias relocation'),
                ('alias section', alias_field('index', 0), 'linked alias section/value/type'),
                ('alias value', alias_field('value', 4), 'linked alias section/value/type'),
                ('alias type', alias_field('info', 0x10), 'linked alias section/value/type'),
            ]
            for name, mutate, reason in cases:
                with self.subTest(mode=mode, mutation=name):
                    e, obj = copy.deepcopy(base), copy.deepcopy(linked)
                    mutate(e, obj)
                    with self.assertRaises(ValueError) as caught:
                        audit.audit(e, obj)
                    self.assertEqual(str(caught.exception), reason)


if __name__ == '__main__':
    unittest.main()
