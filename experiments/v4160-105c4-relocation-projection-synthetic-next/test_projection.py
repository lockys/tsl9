import unittest
from dataclasses import replace

from projection import Object, Relocation, Section, Symbol, TARGET, TARGET_SECTION, compare, project


def fixture():
    sections = (Section('.text.caller', 64), Section(TARGET_SECTION, 12), Section('.text.other', 64))
    common = (Symbol('.Lanchor', 'LOCAL', 'NOTYPE', 0, 8, 0),
              Symbol('other', 'GLOBAL', 'FUNC', 2, 4, 8))
    original = Object(sections, (Symbol(TARGET, 'GLOBAL', 'FUNC', 1, 0, 12),) + common,
                      (Relocation(0, 8, 23, 0, 0), Relocation(0, 12, 24, 0, 1),
                       Relocation(0, 18, 17, 0, 2)))
    split = replace(original, symbols=(Symbol(TARGET, 'GLOBAL', 'NOTYPE', None, 0, 0),) + common)
    return original, split


class ProjectionTests(unittest.TestCase):
    def setUp(self):
        self.a, self.b = fixture()

    def mutate_reloc(self, index, **changes):
        rels = list(self.b.relocations)
        rels[index] = replace(rels[index], **changes)
        return replace(self.b, relocations=tuple(rels))

    def mutate_symbol(self, index, **changes):
        syms = list(self.b.symbols)
        syms[index] = replace(syms[index], **changes)
        return replace(self.b, symbols=tuple(syms))

    def test_reordering_indices_and_multiplicity(self):
        self.assertTrue(compare(self.a, self.b))
        b = replace(self.b, sections=(self.b.sections[2], self.b.sections[0], self.b.sections[1]),
                    symbols=(replace(self.b.symbols[2], section=0), self.b.symbols[0],
                             replace(self.b.symbols[1], section=1)),
                    relocations=(Relocation(1, 18, 17, 0, 0), Relocation(1, 12, 24, 0, 2),
                                 Relocation(1, 8, 23, 0, 1)))
        self.assertTrue(compare(self.a, b))
        self.assertFalse(compare(self.a, replace(self.b, relocations=self.b.relocations[:-1])))
        self.assertFalse(compare(self.a, replace(self.b, relocations=self.b.relocations + (self.b.relocations[1],))))
        self.assertTrue(compare(replace(self.a, relocations=self.a.relocations * 2),
                                replace(self.b, relocations=self.b.relocations * 2)))

    def test_relocation_fields_and_target(self):
        for changes in ({'offset': 14}, {'type': 17}, {'addend': 1}, {'symbol': 2}, {'section': 2}):
            with self.subTest(changes=changes):
                self.assertFalse(compare(self.a, self.mutate_reloc(1, **changes)))
        for changes in ({'type': 17}, {'addend': 1}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                compare(self.a, self.mutate_reloc(0, **changes))

    def test_mapping_label_redirect_and_non_target_metadata(self):
        for changes in ({'section': 2}, {'value': 9}, {'kind': 'FUNC'}, {'name': '.Lother'},
                        {'binding': 'GLOBAL'}, {'visibility': 'HIDDEN'}, {'size': 1}):
            with self.subTest(changes=changes):
                self.assertFalse(compare(self.a, self.mutate_symbol(1, **changes)))
        self.assertFalse(compare(self.a, self.mutate_symbol(2, kind='OBJECT')))

    def test_exception_is_exact(self):
        for changes in ({'name': TARGET + '_other'}, {'kind': 'FUNC'}, {'section': 0},
                        {'value': 1}, {'size': 1}, {'binding': 'WEAK'}, {'visibility': 'HIDDEN'}):
            with self.subTest(changes=changes):
                try:
                    self.assertFalse(compare(self.a, self.mutate_symbol(0, **changes)))
                except ValueError:
                    pass
        for changes in ({'kind': 'NOTYPE'}, {'section': 2}, {'value': 1}, {'size': 11}):
            symbols = (replace(self.a.symbols[0], **changes),) + self.a.symbols[1:]
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                compare(replace(self.a, symbols=symbols), self.b)
        # The same defined/undefined change for a different name is not normalized.
        a = replace(self.a, symbols=(replace(self.a.symbols[0], name='another'),) + self.a.symbols[1:])
        b = self.mutate_symbol(0, name='another')
        self.assertFalse(compare(a, b))

    def test_enum_strings_reject_subclasses(self):
        class MaliciousString(str):
            __hash__ = None

            def __eq__(self, other):
                raise AssertionError('subclass equality must not run')

        for field, value in (('binding', 'LOCAL'), ('kind', 'NOTYPE'),
                             ('visibility', 'DEFAULT')):
            with self.subTest(field=field), self.assertRaises(ValueError):
                compare(self.a, self.mutate_symbol(1, **{field: MaliciousString(value)}))
        with self.assertRaises(ValueError):
            project(self.a, MaliciousString('original'))

    def test_invalid_records(self):
        bad = [replace(self.b, sections=self.b.sections + (self.b.sections[0],)),
               replace(self.b, sections=(Section('', 10),)),
               self.mutate_reloc(1, section=-1), self.mutate_reloc(1, section=99),
               self.mutate_reloc(1, symbol=-1), self.mutate_reloc(1, symbol=99),
               self.mutate_reloc(1, type=255), self.mutate_reloc(1, offset=63),
               self.mutate_reloc(1, offset=True), self.mutate_symbol(1, section=99),
               self.mutate_symbol(1, section=-1), self.mutate_symbol(1, other=1),
               replace(self.b, symbols=self.b.symbols + (self.b.symbols[0],))]
        for obj in bad:
            with self.subTest(obj=obj), self.assertRaises(ValueError):
                compare(self.a, obj)


if __name__ == '__main__':
    unittest.main()
