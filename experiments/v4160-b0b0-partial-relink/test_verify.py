"""Synthetic objects only: no compiler, linker, ELF input, target, or network."""
import copy
from pathlib import Path
import sys
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify as v


class Fake:
    def __init__(self, candidate=False, leaf=False):
        self.kind, self.flags = 1, 1
        self.sections = [dict(name='', index=0, flags=0),
            dict(name='.text.keep', index=1, flags=6, type=1, alignment=2, size=2, data=b'AB'),
            dict(name=v.SECTION, index=2, flags=6, type=1, alignment=2, size=10, data=b'0123456789'),
            dict(name='.comment', index=3, type=1, flags=48, size=3, alignment=1,
                 address=0, link=0, info=0, entry_size=0, data=b'abc')]
        self.symbols = [dict(name='keep', value=0, size=2, info=18, other=0, index=1),
            dict(name=v.NAME, value=0, size=10, info=18, other=0, index=2)]
        if leaf:
            self.symbols[0] = dict(name='', value=0, size=0, info=0, other=0, index=0)
        self.relocations = []
        if candidate:
            dest = dict(name='destination', value=0, size=0, info=16, other=0, index=0)
            anchor = dict(name='.Lhi', value=0, size=0, info=0, other=0, index=2)
            self.symbols.extend([dest, anchor])
            self.relocations.extend([dict(owner=v.SECTION, offset=0, type=23, addend=0, symbol=dest),
                                     dict(owner=v.SECTION, offset=4, type=25, addend=0, symbol=anchor)])
        self.symbols.append(dict(name='', value=0, size=0, info=3, other=0, index=3))
        if candidate:
            self.symbols.append(comment_mapping('$d.1'))

    def data(self, section):
        return section['data']

    def function_bytes(self, s):
        return self.data(self.sections[s['index']])[s['value']:s['value'] + s['size']]


def comment_mapping(name):
    return dict(name=name, value=0, size=0, info=0, other=0, index=3)


def make_partial(leaf):
    return copy.deepcopy(leaf)


def add_attributes(elf, count):
    index = len(elf.sections)
    elf.sections.append(dict(name='.riscv.attributes', index=index, type=0x70000003,
        flags=0, address=0, size=52, link=0, info=0, alignment=1, entry_size=0,
        data=bytes(range(52))))
    for n in range(count):
        elf.symbols.append(dict(name='$d.%d' % (n + 10), value=0, size=0,
                                info=0, other=0, index=index))


def final():
    f = Fake()
    f.kind = 2
    f.sections = [dict(name='', index=0, flags=0),
                  dict(name='.text', index=1, flags=6, type=1, address=0xb0b0, size=10, data=b'0123456789')]
    f.symbols = [dict(name=v.NAME, value=0xb0b0, size=10, info=18, other=0, index=1),
                 dict(name='destination', value=0x2000beeb, size=0, info=16, other=0, index=0xfff1)]
    return f


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prev = v.load_previous()

    def compare(self, baseline, candidate, leaf=None, leaf_partial=None):
        leaf = leaf if leaf is not None else Fake(True, leaf=True)
        leaf_partial = leaf_partial if leaf_partial is not None else make_partial(leaf)
        v.compare(self.prev, baseline, candidate, leaf, leaf_partial, {'keep', v.NAME})

    def test_target_bytes_match_leaf_not_baseline(self):
        a, b, leaf = Fake(), Fake(True), Fake(True, leaf=True)
        a.sections[2]['data'] = b'abcdefghij'
        self.compare(a, b, leaf)
        b.sections[2]['data'] = b'1123456789'  # Combined opcode only.
        with self.assertRaisesRegex(ValueError, 'combined target bytes differ'):
            self.compare(a, b, leaf)
        b.sections[2]['data'] = b'0123456789'
        leaf.sections[2]['data'] = b'1123456789'
        with self.assertRaisesRegex(ValueError, 'combined target bytes differ'):
            self.compare(a, b, leaf)

    def test_unique_target_and_inventory(self):
        for mutation in ('duplicate', 'weak', 'undefined', 'wrongsize', 'extra_function', 'missing'):
            a, b = Fake(), Fake(True)
            if mutation == 'duplicate':
                b.symbols.append(copy.deepcopy(b.symbols[1]))
            elif mutation == 'weak':
                b.symbols[1]['info'] = 34
            elif mutation == 'undefined':
                b.symbols[1]['index'] = 0
            elif mutation == 'wrongsize':
                b.symbols[1]['size'] = 9
            elif mutation == 'extra_function':
                b.symbols.append(dict(name='surprise', value=0, size=2, info=18, other=0, index=1))
            else:
                b.symbols.pop(1)
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                self.compare(a, b)

    def test_relocations_are_not_projected_without_validation(self):
        for mutation in ('baseline', 'type', 'hi_offset', 'lo_offset', 'hi_addend', 'lo_addend',
                         'hi_symbol', 'anchor_index', 'anchor_value', 'anchor_global',
                         'destination_defined', 'destination_duplicate', 'outside_reference', 'extra'):
            a, b = Fake(), Fake(True)
            if mutation == 'baseline':
                a.relocations.append(copy.deepcopy(b.relocations[0]))
            elif mutation == 'type':
                b.relocations[0]['type'] = 24
            elif mutation == 'hi_offset':
                b.relocations[0]['offset'] = 2
            elif mutation == 'lo_offset':
                b.relocations[1]['offset'] = 6
            elif mutation == 'hi_addend':
                b.relocations[0]['addend'] = 1
            elif mutation == 'lo_addend':
                b.relocations[1]['addend'] = 1
            elif mutation == 'hi_symbol':
                b.relocations[0]['symbol'] = b.symbols[3]
            elif mutation == 'anchor_index':
                b.symbols[3]['index'] = 1
            elif mutation == 'anchor_value':
                b.symbols[3]['value'] = 1
            elif mutation == 'anchor_global':
                b.symbols[3]['info'] = 16
            elif mutation == 'destination_defined':
                b.symbols[2]['index'] = 1
            elif mutation == 'destination_duplicate':
                b.symbols.append(copy.deepcopy(b.symbols[2]))
            elif mutation == 'outside_reference':
                b.relocations.append(dict(owner='.text.keep', offset=0, type=23, addend=0, symbol=b.symbols[2]))
            else:
                b.relocations.append(copy.deepcopy(b.relocations[0]))
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                self.compare(a, b)

    def test_leaf_relocations_and_target_checked_independently(self):
        for mutation in ('type', 'offset', 'addend', 'anchor', 'destination', 'duplicate_target'):
            a, b, leaf = Fake(), Fake(True), Fake(True, leaf=True)
            if mutation == 'type':
                leaf.relocations[0]['type'] = 24
            elif mutation == 'offset':
                leaf.relocations[1]['offset'] = 8
            elif mutation == 'addend':
                leaf.relocations[0]['addend'] = 1
            elif mutation == 'anchor':
                leaf.symbols[3]['value'] = 1
            elif mutation == 'destination':
                leaf.symbols[2]['index'] = 1
            else:
                leaf.symbols.append(copy.deepcopy(leaf.symbols[1]))
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                self.compare(a, b, leaf)

    def test_target_aliases_rejected_on_every_object(self):
        for side in range(3):
            for alias in ('.Lalias', '$x.1suffix', '$x.１', ''):
                objects = [Fake(), Fake(True), Fake(True, leaf=True)]
                objects[side].symbols.append(dict(name=alias, value=0, size=0, info=0, other=0, index=2))
                with self.subTest(side=side, alias=alias), self.assertRaisesRegex(ValueError, 'unexpected target symbol'):
                    self.compare(*objects)
        # Matching aliases on both sides are not silently projected away either.
        a, b, leaf = Fake(), Fake(True), Fake(True, leaf=True)
        for obj in (a, b, leaf):
            obj.symbols.append(dict(name='.Lalias', value=0, size=0, info=0, other=0, index=2))
        with self.assertRaisesRegex(ValueError, 'unexpected target symbol'):
            self.compare(a, b, leaf)

    def test_target_mapping_multisets_and_bounds(self):
        objects = [Fake(), Fake(True), Fake(True, leaf=True)]
        for obj, suffix in zip(objects, (10, 20, 30)):
            obj.symbols.extend([
                dict(name='$x.%d' % suffix, value=0, size=0, info=0, other=0, index=2),
                dict(name='$d.%d' % suffix, value=4, size=0, info=0, other=0, index=2),
                dict(name='$x.%d' % (suffix + 1), value=10, size=0, info=0, other=0, index=2)])
        self.compare(*objects)
        for side in range(3):
            for mutation in ('missing', 'extra', 'move', 'kind', 'out_of_bounds', 'other'):
                a, b, leaf = copy.deepcopy(objects)
                obj = (a, b, leaf)[side]
                if mutation == 'missing':
                    obj.symbols.pop(-2)
                elif mutation == 'extra':
                    obj.symbols.append(copy.deepcopy(obj.symbols[-2]))
                elif mutation == 'move':
                    obj.symbols[-2]['value'] = 5
                elif mutation == 'kind':
                    obj.symbols[-2]['name'] = '$x.2'
                elif mutation == 'out_of_bounds':
                    obj.symbols[-2]['value'] = 11
                else:
                    obj.symbols[-2]['other'] = 1
                with self.subTest(side=side, mutation=mutation), self.assertRaises(ValueError):
                    self.compare(a, b, leaf)

    def test_target_anchor_is_exact_and_section_symbols_are_shaped(self):
        a, b, leaf = Fake(), Fake(True), Fake(True, leaf=True)
        for obj in (a, b, leaf):
            obj.symbols.append(dict(name='', value=0, size=0, info=3, other=0, index=2))
        self.compare(a, b, leaf)
        for side in range(3):
            objs = copy.deepcopy([a, b, leaf])
            objs[side].symbols[-1]['value'] = 1
            with self.subTest(side=side), self.assertRaisesRegex(ValueError, 'invalid target section symbol'):
                self.compare(*objs)
        for side in (1, 2):
            objs = copy.deepcopy([a, b, leaf])
            obj = objs[side]
            obj.relocations[1]['symbol'] = copy.deepcopy(obj.symbols[3])
            with self.subTest(side=side, mutation='same-value fake anchor'), self.assertRaisesRegex(ValueError, 'LO12 must reference'):
                self.compare(*objs)
            objs = copy.deepcopy([a, b, leaf])
            objs[side].symbols.pop(3)
            with self.subTest(side=side, mutation='missing anchor'), self.assertRaisesRegex(ValueError, 'LO12 must reference'):
                self.compare(*objs)
            objs = copy.deepcopy([a, b, leaf])
            objs[side].symbols.append(copy.deepcopy(objs[side].symbols[3]))
            with self.subTest(side=side, mutation='extra alias'), self.assertRaisesRegex(ValueError, 'unexpected target symbol'):
                self.compare(*objs)
            objs = copy.deepcopy([a, b, leaf])
            objs[side].symbols[3]['name'] = '$x.1'
            with self.subTest(side=side, mutation='mapping anchor'), self.assertRaisesRegex(ValueError, 'anchor cannot be a mapping'):
                self.compare(*objs)

    def test_retained_facts_and_index_normalization(self):
        a, b = Fake(), Fake(True)
        # Reindex sections without changing their semantic owners.
        b.sections[1], b.sections[2] = b.sections[2], b.sections[1]
        for i, sec in enumerate(b.sections):
            sec['index'] = i
        for s in b.symbols:
            if s['index'] in (1, 2):
                s['index'] = 3 - s['index']
        self.compare(a, b)
        for mutation in ('section_bytes', 'section_flags', 'function', 'relocation', 'global'):
            b = Fake(True)
            if mutation == 'section_bytes':
                b.sections[1]['data'] = b'AC'
            elif mutation == 'section_flags':
                b.sections[1]['flags'] = 7
            elif mutation == 'function':
                b.symbols[0]['size'] = 1
            elif mutation == 'relocation':
                b.relocations.append(dict(owner='.text.keep', offset=0, type=17, addend=0, symbol=b.symbols[0]))
            else:
                b.symbols.append(dict(name='external', value=0, size=0, info=16, other=0, index=0))
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                self.compare(a, b)

    def test_retained_rela_reordering_fails_closed(self):
        a, b = Fake(), Fake(True)
        for obj in (a, b):
            obj.relocations.extend([
                dict(owner='.text.keep', offset=0, type=17, addend=0, symbol=obj.symbols[0]),
                dict(owner='.text.keep', offset=4, type=18, addend=0, symbol=obj.symbols[0]),
                dict(owner='.text.keep', offset=0, type=19, addend=0, symbol=obj.symbols[0]),
            ])
        self.compare(a, b)
        b.relocations[-2], b.relocations[-1] = b.relocations[-1], b.relocations[-2]
        with self.assertRaisesRegex(ValueError, 'retained function/allocated-section/relocation/symbol facts differ'):
            self.compare(a, b)

    def test_duplicate_relocation_sections_rejected_by_upstream_facts(self):
        for side in range(4):
            leaf = Fake(True, leaf=True)
            objects = [Fake(), Fake(True), leaf, make_partial(leaf)]
            obj = objects[side]
            for name in ('.rela.keep', '.rela.keep.extra'):
                obj.sections.append(dict(name=name, index=len(obj.sections), flags=0,
                                         type=4, info=1, size=0))
            with self.subTest(side=side), self.assertRaisesRegex(
                    ValueError, 'multiple relocation sections for owner'):
                self.compare(*objects)

    def test_partial_absolute_mapping_projection_and_multiplicity(self):
        a, b = Fake(), Fake(True)
        def absolute(name):
            return dict(name=name, value=0, size=0, info=0, other=0, index=0xfff1)
        a.symbols.extend([absolute('$d.69'), absolute('$d.70')])
        b.symbols.extend([absolute('$d.3'), absolute('$d.15')])
        self.compare(a, b)
        view, facts = v.partial_projection(a)
        self.assertEqual(facts, [('d', 0xfff1, 0, 0, 0)] * 2)
        self.assertEqual(view.symbols, a.symbols[:-2])
        self.assertEqual(len(a.symbols), 5)  # Original object is not mutated.
        for side in (0, 1):
            for mutation in ('absent', 'duplicate'):
                left, right = copy.deepcopy([a, b])
                obj = (left, right)[side]
                if mutation == 'absent':
                    obj.symbols.pop()
                else:
                    obj.symbols.append(absolute('$d.999'))
                with self.subTest(side=side, mutation=mutation), self.assertRaisesRegex(ValueError, 'absolute mapping multisets differ'):
                    self.compare(left, right)
        # Baseline absent entirely cannot be masked by a combined-only symbol.
        with self.assertRaisesRegex(ValueError, 'absolute mapping multisets differ'):
            self.compare(Fake(), b)

    def test_partial_absolute_mapping_rejects_bad_shapes_even_on_both_sides(self):
        for field, value in [('name', '$x.69'), ('value', 1), ('size', 1),
                             ('info', 1), ('info', 16), ('other', 1),
                             ('index', 0), ('index', 0xfff2), ('index', 0xffff),
                             ('index', 100)]:
            for sides in ((0,), (1,), (0, 1)):
                a, b = Fake(), Fake(True)
                for i, obj in enumerate((a, b)):
                    symbol = dict(name='$d.69', value=0, size=0, info=0, other=0, index=0xfff1)
                    if i in sides:
                        symbol[field] = value
                    obj.symbols.append(symbol)
                with self.subTest(field=field, value=value, sides=sides), self.assertRaisesRegex(ValueError, 'invalid special-index mapping symbol'):
                    self.compare(a, b)

    def test_partial_absolute_mapping_rejects_any_relocation_reference(self):
        for side in (0, 1):
            for owner in ('.text.keep', v.SECTION):
                a, b = Fake(), Fake(True)
                for obj in (a, b):
                    obj.symbols.append(dict(name='$d.69', value=0, size=0, info=0, other=0, index=0xfff1))
                obj = (a, b)[side]
                obj.relocations.append(dict(owner=owner, offset=0, type=17, addend=0, symbol=obj.symbols[-1]))
                with self.subTest(side=side, owner=owner), self.assertRaises(ValueError):
                    self.compare(a, b)
                # Exercise the projection guard directly even when other guards
                # reject a target relocation before projection is reached.
                with self.assertRaisesRegex(ValueError, 'absolute mapping symbol referenced'):
                    v.partial_projection(obj)

    def test_leaf_partial_accounts_for_exact_additional_absolute_mappings(self):
        def absolute(name):
            return dict(name=name, value=0, size=0, info=0, other=0, index=0xfff1)
        a, b, leaf = Fake(), Fake(True), Fake(True, leaf=True)
        add_attributes(leaf, 1)
        partial = make_partial(leaf)
        partial.symbols.pop()
        a.symbols.append(absolute('$d.69'))
        b.symbols.extend([absolute('$d.68'), absolute('$d.2')])
        partial.symbols.append(absolute('$d.5'))
        self.compare(a, b, leaf, partial)
        for mutation in ('unknown_extra', 'missing_combined', 'missing_partial',
                         'extra_partial', 'invalid_partial_type', 'invalid_partial_value', 'leaf_abs'):
            aa, bb, ll, pp = copy.deepcopy([a, b, leaf, partial])
            if mutation == 'unknown_extra':
                bb.symbols.append(absolute('$d.999'))
            elif mutation == 'missing_combined':
                bb.symbols.pop()
            elif mutation == 'missing_partial':
                pp.symbols.pop()
            elif mutation == 'extra_partial':
                pp.symbols.append(absolute('$d.999'))
            elif mutation == 'invalid_partial_type':
                pp.symbols[-1]['info'] = 1
            elif mutation == 'invalid_partial_value':
                pp.symbols[-1]['value'] = 1
            else:
                ll.symbols.append(absolute('$d.9'))
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                self.compare(aa, bb, ll, pp)

    def test_leaf_partial_target_and_other_facts_are_independently_checked(self):
        for mutation in ('bytes', 'hi', 'lo', 'anchor_value', 'anchor_identity', 'alias',
                         'mapping', 'global', 'local', 'section_bytes', 'relocation', 'extra_function'):
            a, b, leaf = Fake(), Fake(True), Fake(True, leaf=True)
            partial = make_partial(leaf)
            if mutation == 'bytes':
                partial.sections[2]['data'] = b'1123456789'
            elif mutation == 'hi':
                partial.relocations[0]['type'] = 24
            elif mutation == 'lo':
                partial.relocations[1]['offset'] = 6
            elif mutation == 'anchor_value':
                partial.symbols[3]['value'] = 1
            elif mutation == 'anchor_identity':
                partial.relocations[1]['symbol'] = copy.deepcopy(partial.symbols[3])
            elif mutation == 'alias':
                partial.symbols.append(dict(name='.Lalias', value=0, size=0, info=0, other=0, index=2))
            elif mutation == 'mapping':
                partial.symbols.append(dict(name='$x.1', value=0, size=0, info=0, other=0, index=2))
            elif mutation == 'global':
                partial.symbols.append(dict(name='external', value=0, size=0, info=16, other=0, index=0))
            elif mutation == 'local':
                partial.symbols.append(dict(name='.Lother', value=0, size=0, info=0, other=0, index=1))
            elif mutation == 'section_bytes':
                partial.sections[1]['data'] = b'AC'
            elif mutation == 'relocation':
                partial.relocations.append(dict(owner='.text.keep', offset=0, type=17, addend=0, symbol=partial.symbols[2]))
            else:
                partial.symbols.append(dict(name='extra', value=0, size=2, info=18, other=0, index=1))
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                self.compare(a, b, leaf, partial)

    def test_leaf_partial_absolute_mapping_alias_reference_uses_identity(self):
        def absolute(name):
            return dict(name=name, value=0, size=0, info=0, other=0, index=0xfff1)
        a, b, leaf = Fake(), Fake(True), Fake(True, leaf=True)
        add_attributes(leaf, 2)
        partial = make_partial(leaf)
        del partial.symbols[-2:]
        b.symbols.extend([absolute('$d.1'), absolute('$d.2')])
        partial.symbols.extend([absolute('$d.3'), absolute('$d.4')])
        self.compare(a, b, leaf, partial)
        for symbol_index in (-2, -1):
            pp = copy.deepcopy(partial)
            pp.relocations.append(dict(owner='.text.keep', offset=0, type=17, addend=0,
                                       symbol=pp.symbols[symbol_index]))
            with self.subTest(symbol_index=symbol_index), self.assertRaisesRegex(ValueError, 'absolute mapping symbol referenced'):
                self.compare(a, b, leaf, pp)

    def test_leaf_attribute_mapping_projection_is_narrow_and_preserves_other_symbols(self):
        a, b, leaf = Fake(), Fake(True), Fake(True, leaf=True)
        add_attributes(leaf, 1)
        leaf.symbols.append(dict(name='.Lkept', value=0, size=0, info=0, other=0, index=1))
        partial = make_partial(leaf)
        del partial.symbols[-2]
        absolute = dict(name='$d.4', value=0, size=0, info=0, other=0, index=0xfff1)
        partial.symbols.append(absolute)
        b.symbols.append(copy.deepcopy(absolute))
        self.compare(a, b, leaf, partial)
        view, _ = v.partial_projection(leaf)
        projected = v.leaf_attribute_projection(leaf, view, partial, [('d', 0xfff1, 0, 0, 0)])
        self.assertEqual([s['name'] for s in projected.symbols if s['name'] == '.Lkept'], ['.Lkept'])
        self.assertEqual(sum(s['name'] == '$d.10' for s in leaf.symbols), 1)

    def test_leaf_attribute_metadata_and_bytes_fail_closed(self):
        def setup():
            a, b, leaf = Fake(), Fake(True), Fake(True, leaf=True)
            add_attributes(leaf, 1)
            partial = make_partial(leaf)
            partial.symbols.pop()
            sym = dict(name='$d.4', value=0, size=0, info=0, other=0, index=0xfff1)
            partial.symbols.append(sym)
            b.symbols.append(copy.deepcopy(sym))
            return [a, b, leaf, partial]
        self.compare(*setup())
        for side in (2, 3):
            for field, value in [('type', 1), ('flags', 2), ('size', 0), ('size', 51),
                                 ('alignment', 2), ('address', 1), ('link', 1), ('info', 1),
                                 ('entry_size', 1), ('data', b'X' + bytes(range(1, 52))),
                                 ('name', '.other')]:
                objs = setup()
                objs[side].sections[4][field] = value
                with self.subTest(side=side, field=field, value=value), self.assertRaises(ValueError):
                    self.compare(*objs)
        # Even matching changes to the required section shape must fail.
        for field, value in [('type', 1), ('flags', 2), ('alignment', 2)]:
            objs = setup()
            objs[2].sections[4][field] = objs[3].sections[4][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.compare(*objs)

    def test_leaf_attribute_mapping_shape_multiplicity_and_reference_fail_closed(self):
        def setup():
            a, b, leaf = Fake(), Fake(True), Fake(True, leaf=True)
            add_attributes(leaf, 1)
            partial = make_partial(leaf)
            partial.symbols.pop()
            sym = dict(name='$d.4', value=0, size=0, info=0, other=0, index=0xfff1)
            partial.symbols.append(sym)
            b.symbols.append(copy.deepcopy(sym))
            return [a, b, leaf, partial]
        for mutation in ('offset', 'other', 'info', 'size', 'kind', 'owner',
                         'missing', 'duplicate', 'referenced'):
            a, b, leaf, partial = setup()
            sym = leaf.symbols[-1]
            if mutation == 'offset':
                sym['value'] = 1
            elif mutation == 'other':
                sym['other'] = 1
            elif mutation == 'info':
                sym['info'] = 16
            elif mutation == 'size':
                sym['size'] = 1
            elif mutation == 'kind':
                sym['name'] = '$x.10'
            elif mutation == 'owner':
                sym['index'] = 1
            elif mutation == 'missing':
                leaf.symbols.pop()
            elif mutation == 'duplicate':
                leaf.symbols.append(copy.deepcopy(sym))
            else:
                leaf.relocations.append(dict(owner='.text.keep', offset=0, type=17, addend=0, symbol=sym))
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                self.compare(a, b, leaf, partial)

    def test_comment_projection_multiset_and_retained_facts(self):
        def mapping(name):
            return dict(name=name, value=0, size=0, info=0, other=0, index=3)
        a, b, leaf = Fake(), Fake(True), Fake(True, leaf=True)
        partial = make_partial(leaf)
        a.symbols.extend([mapping('$d.1'), mapping('$d.2')])
        b.symbols.extend([mapping('$d.3'), mapping('$d.4')])
        self.compare(a, b, leaf, partial)
        views = [v.partial_projection(obj)[0] for obj in (a, b, partial)]
        projected = v.comment_projections(a, b, partial, views)
        for original, view in zip((a, b, partial), projected):
            section_symbol = next(s for s in original.symbols if s['index'] == 3 and s['info'] == 3)
            self.assertEqual([s for s in view.symbols if s['index'] == 3], [section_symbol])
            self.assertTrue(any(s is section_symbol for s in view.symbols))
        # Leaf is outside this exception, so its facts must still agree with partial.
        for mutation in ('missing', 'extra'):
            ll = copy.deepcopy(leaf)
            if mutation == 'missing':
                ll.symbols.pop()
            else:
                ll.symbols.append(mapping('$d.99'))
            with self.subTest(leaf_comment=mutation), self.assertRaisesRegex(ValueError, 'leaf/leaf_partial retained facts differ'):
                self.compare(a, b, ll, partial)
        # Different section indexes/offsets and suffixes are not semantic fields.
        b.sections[1], b.sections[3] = b.sections[3], b.sections[1]
        for i, sec in enumerate(b.sections):
            sec['index'] = i
        for sym in b.symbols:
            if sym['index'] in (1, 3):
                sym['index'] = 4 - sym['index']
        b.sections[1]['offset'] = 987
        self.compare(a, b, leaf, partial)
        for side in (0, 1, 3):
            for action in ('missing', 'extra'):
                objs = copy.deepcopy([a, b, leaf, partial])
                obj = objs[side]
                if action == 'missing':
                    obj.symbols.pop()
                else:
                    sym = mapping('$d.99')
                    sym['index'] = next(s['index'] for s in obj.sections if s['name'] == '.comment')
                    obj.symbols.append(sym)
                with self.subTest(side=side, action=action), self.assertRaisesRegex(ValueError, r'\.comment mapping|leaf_partial must'):
                    self.compare(*objs)
        objs = copy.deepcopy([a, b, leaf, partial])
        for side in (1, 3):
            sym = mapping('$d.77')
            sym['index'] = next(s['index'] for s in objs[side].sections if s['name'] == '.comment')
            objs[side].symbols.append(sym)
        with self.assertRaisesRegex(ValueError, 'leaf_partial must have exactly one'):
            self.compare(*objs)
        # Normal non-projected local/global symbols still participate in full facts.
        for name, info in (('.Lalias', 0), ('global_alias', 16)):
            objs = copy.deepcopy([a, b, leaf, partial])
            objs[1].symbols.append(dict(name=name, value=0, size=0, info=info, other=0, index=3))
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.compare(*objs)

    def test_comment_section_metadata_and_bytes_fail_closed(self):
        for side in (0, 1, 3):
            for field, value in [('type', 8), ('flags', 0), ('size', 2), ('size', 0),
                                 ('alignment', 2), ('address', 1), ('link', 1), ('info', 1),
                                 ('entry_size', 1), ('data', b'abd'), ('data', b'ab'),
                                 ('name', '.other')]:
                leaf = Fake(True, leaf=True)
                objs = [Fake(), Fake(True), leaf, make_partial(leaf)]
                objs[side].sections[3][field] = value
                with self.subTest(side=side, field=field, value=value), self.assertRaises(ValueError):
                    self.compare(*objs)
            leaf = Fake(True, leaf=True)
            objs = [Fake(), Fake(True), leaf, make_partial(leaf)]
            objs[side].sections.append(copy.deepcopy(objs[side].sections[3]))
            with self.subTest(side=side, mutation='duplicate'), self.assertRaisesRegex(ValueError, 'unique .comment'):
                self.compare(*objs)
        # All three empty sections are still forbidden.
        leaf = Fake(True, leaf=True)
        objs = [Fake(), Fake(True), leaf, make_partial(leaf)]
        for side in (0, 1, 3):
            objs[side].sections[3].update(size=0, data=b'')
        with self.assertRaisesRegex(ValueError, 'invalid .comment section'):
            self.compare(*objs)

    def test_comment_section_symbol_required_exact_and_unreferenced(self):
        leaf = Fake(True, leaf=True)
        objs = [Fake(), Fake(True), leaf, make_partial(leaf)]
        objs[0].symbols.append(comment_mapping('$d.10'))
        objs[1].symbols.append(comment_mapping('$d.11'))
        self.compare(*objs)  # Mapping counts 1/2/1 plus one section symbol per partial link.
        for side in (0, 1, 3):
            for mutation, value in [('missing', None), ('duplicate', None), ('name', '.alias'),
                                    ('value', 1), ('size', 1), ('info', 0), ('info', 0x13),
                                    ('other', 1), ('index', 1), ('referenced', None)]:
                leaf = Fake(True, leaf=True)
                objs = [Fake(), Fake(True), leaf, make_partial(leaf)]
                obj = objs[side]
                symbol = next(s for s in obj.symbols if s['index'] == 3 and s['info'] == 3)
                if mutation == 'missing':
                    obj.symbols.remove(symbol)
                elif mutation == 'duplicate':
                    obj.symbols.append(copy.deepcopy(symbol))
                elif mutation == 'referenced':
                    obj.relocations.append(dict(owner='.text.keep', offset=0, type=17, addend=0, symbol=symbol))
                else:
                    symbol[mutation] = value
                with self.subTest(side=side, mutation=mutation, value=value), self.assertRaises(ValueError):
                    self.compare(*objs)
                # Exercise the dedicated guard, including identity-based relocation rejection.
                views = [v.partial_projection(objs[i])[0] for i in (0, 1, 3)]
                with self.subTest(direct=True, side=side, mutation=mutation), self.assertRaisesRegex(
                        ValueError, r'\.comment (section symbol referenced|section symbol required)|'
                                    r'exactly one \.comment section symbol required|unexpected or invalid \.comment symbol'):
                    v.comment_projections(objs[0], objs[1], objs[3], views)

    def test_comment_three_matching_nobits_rejected_before_read(self):
        leaf = Fake(True, leaf=True)
        objs = [Fake(), Fake(True), leaf, make_partial(leaf)]
        for side in (0, 1, 3):
            objs[side].sections[3]['type'] = 8  # SHT_NOBITS, with identical fake data.
        with mock.patch.object(objs[0], 'data', side_effect=AssertionError('must not read NOBITS')):
            with self.assertRaisesRegex(ValueError, r'\.comment must be SHT_PROGBITS'):
                self.compare(*objs)

    def test_comment_symbols_fail_closed_even_when_matching(self):
        for mutation, value in [('name', '$x.1'), ('name', '$d.１'), ('name', '$d.1suffix'),
                                ('name', '.Lalias'), ('name', ''), ('value', 1), ('size', 1),
                                ('info', 1), ('info', 3), ('info', 16), ('other', 1)]:
            leaf = Fake(True, leaf=True)
            objs = [Fake(), Fake(True), leaf, make_partial(leaf)]
            for side in (0, 1, 3):
                sym = dict(name='$d.1', value=0, size=0, info=0, other=0, index=3)
                sym[mutation] = value
                objs[side].symbols.append(sym)
            with self.subTest(mutation=mutation, value=value), self.assertRaisesRegex(ValueError, 'unexpected or invalid .comment symbol'):
                self.compare(*objs)
        for side in (0, 1, 3):
            leaf = Fake(True, leaf=True)
            objs = [Fake(), Fake(True), leaf, make_partial(leaf)]
            # A reference to one of two equal-looking symbols is still rejected.
            objs[0].symbols.append(comment_mapping('$d.1'))
            objs[1].symbols.append(comment_mapping('$d.1'))
            sym = objs[side].symbols[-1]
            objs[side].relocations.append(dict(owner='.text.keep', offset=0, type=17, addend=0, symbol=sym))
            with self.subTest(side=side), self.assertRaisesRegex(ValueError, '.comment mapping symbol referenced'):
                self.compare(*objs)

    def test_final_checks(self):
        v.final_check(final(), b'0123456789')
        for mutation in ('bytes', 'address', 'size', 'extra', 'symbol', 'destination', 'undefined', 'reloc'):
            f = final()
            if mutation == 'bytes':
                f.sections[1]['data'] = b'1123456789'
            elif mutation == 'address':
                f.sections[1]['address'] += 2
            elif mutation == 'size':
                f.sections[1]['size'] = 9
            elif mutation == 'extra':
                f.sections.append(dict(name='.extra', index=2, flags=2, size=1))
            elif mutation == 'symbol':
                f.symbols.append(copy.deepcopy(f.symbols[0]))
            elif mutation == 'destination':
                f.symbols[1]['value'] += 1
            elif mutation == 'undefined':
                f.symbols.append(dict(name='other', index=0))
            else:
                f.relocations.append({})
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                v.final_check(f, b'0123456789')

    def test_final_script_does_not_discard_sections(self):
        self.assertEqual(v.SCRIPT, 'SECTIONS { .text 0xb0b0 : { KEEP(*(' + v.SECTION + ')) } }\n')

    def test_final_guard_rejects_extra_alloc_undefined_and_relocation(self):
        expected = b'0123456789'
        f = final()
        f.sections.append(dict(name='.comment', index=2, flags=0, size=3))
        f.sections.append(dict(name='.empty', index=3, flags=2, size=0))
        v.final_check(f, expected)  # Non-allocated and empty allocated sections are allowed.
        extra = copy.deepcopy(f)
        extra.sections.append(dict(name='.extra', index=4, flags=2, size=1))
        with self.assertRaisesRegex(ValueError, 'unexpected allocated final section'):
            v.final_check(extra, expected)
        undefined = copy.deepcopy(f)
        undefined.symbols.append(dict(name='surprise', index=0))
        with self.assertRaisesRegex(ValueError, 'final undefined symbols'):
            v.final_check(undefined, expected)
        relocated = copy.deepcopy(f)
        relocated.relocations.append(dict(owner='.text', offset=0, type=1, addend=0,
                                          symbol=relocated.symbols[0]))
        with self.assertRaisesRegex(ValueError, 'final relocations remain'):
            v.final_check(relocated, expected)

    def test_invocation_is_timed_and_checks_tool_before_and_after(self):
        path = Path('/fake/tool')
        with mock.patch.object(v, 'tool') as check, mock.patch.object(v.subprocess, 'run') as run:
            run.return_value.returncode = 0
            v.invoke(path, 'digest', ['-r', '--no-relax'], Path('/tmp'), {})
            self.assertEqual(check.call_count, 2)
            self.assertEqual(run.call_args.args[0], [str(path), '-r', '--no-relax'])
            self.assertEqual(run.call_args.kwargs['timeout'], 120)
            run.return_value.returncode = 1
            run.return_value.stderr = b'failed'
            with self.assertRaises(ValueError):
                v.invoke(path, 'digest', [], Path('/tmp'), {})

    def test_comment_guard_loader_checks_and_executes_same_bytes(self):
        source = b'def comment_projections(*args):\n    return args\n'
        path = mock.Mock()
        path.read_bytes.return_value = source
        digest = v.hashlib.sha256(source).hexdigest()
        args = (object(), object(), object(), object())
        with mock.patch.object(v, 'COMMENT_GUARD', path), mock.patch.object(v, 'COMMENT_GUARD_SHA', digest):
            self.assertEqual(v.comment_projections(*args), args)
            path.read_bytes.assert_called_once_with()
            path.read_bytes.reset_mock()
            path.read_bytes.return_value = b'raise RuntimeError("untrusted code executed")\n'
            with self.assertRaisesRegex(ValueError, 'comment guard SHA-256 mismatch'):
                v.comment_projections(*args)
            path.read_bytes.assert_called_once_with()

    def test_hash_guard(self):
        self.assertEqual(v.checked(b'a', 'ca978112ca1bbdcafac231b39a23dc4da786eff8147c4e72b9807785afee48bb', 'x'), b'a')
        with self.assertRaises(ValueError):
            v.checked(b'b', 'ca978112ca1bbdcafac231b39a23dc4da786eff8147c4e72b9807785afee48bb', 'x')


if __name__ == '__main__':
    unittest.main()
