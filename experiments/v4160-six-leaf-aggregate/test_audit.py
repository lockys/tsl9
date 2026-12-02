#!/usr/bin/env python3
"""In-memory negative tests against each actual GP object; never write the work tree."""
import copy
from pathlib import Path
import runpy
import unittest

HERE = Path(__file__).resolve().parent
WORK = HERE / 'run-01'
audit = runpy.run_path(str(HERE / 'audit.py'))
ELF = runpy.run_path(str(WORK / 'tree/src/native/tx_candidate/postpass/elf32.py'))['ELF']


class Mutations(unittest.TestCase):
    def test_gp(self):
        for mode in ('c', 'cpp'):
            for linked in (False, True):
                kind = 'candidate-aliases' if linked else 'unplaced'
                e = ELF(WORK / 'aggregate' / f'NOT-FLASHABLE-{kind}-{mode}.o')
                for n in audit['calls']:
                    check = lambda: audit['check'](e, linked, n)
                    check()
                    name = 'tsl9_state_leaf_entry_' + n
                    alias_name = 'tsl9_events_external_' + n
                    s = audit['unique'](e, name)
                    alias = audit['unique'](e, alias_name)
                    witness = audit['unique'](e, 'address_witness' if n == 'd190' else 'load_witness')
                    sec = e.sections[s['index']]
                    rel = [r for r in e.relocations if r['owner'] == sec['name']]
                    caller = [r for r in e.relocations if r['symbol']['name'] in (name, alias_name)]
                    cases = []
                    prefix = n + (' linked' if linked else ' unplaced')
                    def field(label, obj, key, value, reason):
                        cases.append((label, obj, key, value, reason))
                    for i, r in enumerate(rel):
                        for key, val in [('offset', r['offset'] + 1), ('type', 255), ('addend', 1), ('owner', '.wrong')]:
                            field(f'rel{i} {key}', r, key, val, prefix + ' HI/LO RELAX inventory')
                        reason = prefix + (' HI/LO symbol identity' if i in (0, 2) else ' RELAX null symbol')
                        field(f'rel{i} target', r, 'symbol', alias, reason)
                        field(f'rel{i} identity', r, 'symbol', copy.copy(r['symbol']), reason)
                    for key, val in [('index', 1), ('value', 1), ('size', 1), ('info', 0), ('other', 0)]:
                        field('witness ' + key, witness, key, val, prefix + ' witness')
                    for key, val in [('value', 1), ('size', 1), ('info', 0), ('index', 0 if linked else s['index'])]:
                        field('alias ' + key, alias, key, val, prefix + ' alias')
                    for key, val in [('value', 1), ('size', 9), ('info', 0), ('index', 0)]:
                        field('leaf ' + key, s, key, val, prefix + (' section' if key == 'index' else ' definition'))
                    for key, val in [('size', 9), ('type', 8), ('name', '.wrong')]:
                        field('section ' + key, sec, key, val, prefix + (' section' if key == 'name' else ' section size/type'))
                    for i in range(10):
                        raw = bytearray(e.raw); raw[sec['offset'] + i] ^= 1
                        field(f'leaf byte {i}', e.__dict__, 'raw', bytes(raw), prefix + ' bytes/bounds')
                    field('ET_REL', e.__dict__, 'kind', 2, prefix + ' ET_REL')
                    duplicate = dict(sec); field('duplicate section', e.__dict__, 'sections', e.sections + [duplicate], 'duplicate section names')
                    field('duplicate witness', e.__dict__, 'symbols', e.symbols + [copy.copy(witness)], witness['name'] + ': expected one symbol')
                    field('duplicate leaf', e.__dict__, 'symbols', e.symbols + [copy.copy(s)], name + ': expected one symbol')
                    field('duplicate alias', e.__dict__, 'symbols', e.symbols + [copy.copy(alias)], alias_name + ': expected one symbol')
                    for i, r in enumerate(caller):
                        for key, val in [('offset', r['offset'] + 1), ('type', 255), ('addend', 1), ('owner', '.wrong'), ('symbol', witness)]:
                            field(f'caller{i} {key}', r, key, val, prefix + ' caller inventory')
                        field(f'caller{i} identity', r, 'symbol', copy.copy(r['symbol']), prefix + ' caller symbol identity')
                        field(f'caller{i} other GP target', r, 'symbol', s if r['symbol'] is alias else alias, prefix + ' caller inventory')
                        field(f'caller{i} missing', e.__dict__, 'relocations', [x for x in e.relocations if x is not r], prefix + ' caller inventory')
                        field(f'caller{i} extra', e.__dict__, 'relocations', e.relocations + [copy.copy(r)], prefix + ' caller inventory')
                        cs = next(x for x in e.sections if x['name'] == r['owner'])
                        for label, mask in [('opcode', 1), ('rd', 0x80)]:
                            raw = bytearray(e.raw); raw[cs['offset'] + r['offset']] ^= mask
                            field(f'caller{i} {label}', e.__dict__, 'raw', bytes(raw), prefix + ' caller ' + label)
                    for label, obj, key, value, reason in cases:
                        with self.subTest(mode=mode, linked=linked, leaf=n, mutation=label):
                            old = obj[key]
                            try:
                                obj[key] = value
                                with self.assertRaises(ValueError) as error:
                                    check()
                                self.assertEqual(str(error.exception), reason)
                            finally:
                                obj[key] = old

    def test_pic_caller_inventory(self):
        for mode in ('c', 'cpp'):
            for linked in (False, True):
                kind = 'candidate-aliases' if linked else 'unplaced'
                e = ELF(WORK / 'aggregate' / f'NOT-FLASHABLE-{kind}-{mode}.o')
                for n in ('b3e4', 'b3ee', 'b3f8'):
                    with self.subTest(mode=mode, linked=linked, leaf=n):
                        audit['check_pic_callers'](e, linked, n)
                        entry = audit['unique'](e, 'tsl9_state_leaf_entry_' + n)
                        alias = audit['unique'](e, 'tsl9_events_external_' + n)
                        witness = audit['unique'](e, 'state_b3e4_byte' if n == 'b3e4' else 'witness_' + n)
                        prefix = n + (' linked' if linked else ' unplaced')
                        caller = next(r for r in e.relocations if r['symbol'] is alias)
                        for obj, key, value, reason in (
                            (witness, 'size', 7, prefix + ' PIC witness size'),
                            (alias, 'size', 7, prefix + ' PIC alias size'),
                            (caller, 'symbol', copy.copy(caller['symbol']), prefix + ' PIC caller symbol identity'),
                        ):
                            with self.subTest(mutation=reason):
                                old = obj[key]
                                try:
                                    obj[key] = value
                                    with self.assertRaises(ValueError) as error:
                                        audit['check_pic_callers'](e, linked, n)
                                    self.assertEqual(str(error.exception), reason)
                                finally:
                                    obj[key] = old
                        extra = dict(caller, symbol=entry)
                        e.relocations.append(extra)
                        try:
                            with self.assertRaises(ValueError) as error:
                                audit['check_pic_callers'](e, linked, n)
                            self.assertEqual(str(error.exception), n + (' linked' if linked else ' unplaced') + ' PIC caller inventory')
                        finally:
                            e.relocations.pop()


if __name__ == '__main__':
    unittest.main()
