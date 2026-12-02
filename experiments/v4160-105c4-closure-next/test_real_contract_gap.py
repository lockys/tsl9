#!/usr/bin/env python3
"""Real compiled triple and negative controls, including optimized Python."""
import struct
import unittest
from unittest.mock import patch
import real_contract_gap as gap


class RealContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.actual = gap.closure.load(gap.closure.ACTUAL)
        cls.helper = cls.actual.load_helper()
        cls.triples = []
        check = gap.check_triple
        def capture(actual, helper, raw):
            cls.triples.append(raw.copy())
            return check(actual, helper, raw)
        with patch.object(gap, 'check_triple', side_effect=capture):
            cls.report = gap.run()

    def check(self, raw):
        return gap.check_triple(self.actual, self.helper, raw)

    def test_actual(self):
        self.assertEqual(self.report['status'], 'NARROW_CHECK_PASS')
        self.assertEqual(len(self.triples), 2)
        for triple in self.triples:
            self.check(triple)

    def test_addrsig_link_and_owner_transitions(self):
        for triple in self.triples:
            for kind in ('original', 'split', 'leaf'):
                raw = triple[kind]
                obj = self.helper.inspect(raw)
                shoff = struct.unpack_from('<I', raw, 32)[0]
                changed = bytearray(raw)
                struct.pack_into('<I', changed, shoff + 40 * obj['addrsig']['section'] + 24, 0)
                with self.subTest(kind=kind, mutation='link'):
                    with self.assertRaises(ValueError):
                        self.check(dict(triple, **{kind: bytes(changed)}))
                symbol = next(s for s in obj['symbols'] if s['name'] == self.actual.NAME)
                tab = obj['sections'][obj['symtab_index']]
                changed = bytearray(raw)
                struct.pack_into('<I', changed, tab['offset'] + 16 * symbol['index'] + 8, symbol['size'] + 1)
                with self.subTest(kind=kind, mutation='size'):
                    with self.assertRaises(ValueError):
                        self.check(dict(triple, **{kind: bytes(changed)}))

    def test_relocation_and_missing_leaf(self):
        for triple in self.triples:
            raw = triple['original']
            obj = self.helper.inspect(raw)
            rel = next(r for r in obj['relocations'] if any(obj['symbols'][e['symbol_index']]['name'] == self.actual.NAME for e in r['entries']))
            entry = next(i for i, e in enumerate(rel['entries']) if obj['symbols'][e['symbol_index']]['name'] == self.actual.NAME)
            changed = bytearray(raw)
            pos = obj['sections'][rel['section']]['offset'] + 12 * entry + 8
            changed[pos] ^= 1
            with self.assertRaises(ValueError):
                self.check(dict(triple, original=bytes(changed)))
            with self.assertRaises(ValueError):
                self.check({'original': triple['original'], 'split': triple['split']})


if __name__ == '__main__':
    unittest.main(verbosity=2)
