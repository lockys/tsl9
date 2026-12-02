import unittest
from copy import deepcopy
from check import Invalid, adapt_decoder, compare, project
import importlib.util
from pathlib import Path
from unittest.mock import patch

POLICY = 'synthetic-global-default-func-to-undef-notype'


def sym(name, section=1, value=4, typ=2, binding=1, other=0, size=4):
    return dict(name=name, section=section, value=value, type=typ,
                binding=binding, other=other, size=size)


class ProjectionTests(unittest.TestCase):
    def setUp(self):
        self.sections = ['', '.text', '.data']
        self.base = [sym('foo'), sym('alias'), sym('$x.1', value=8, typ=0, binding=0, size=0)]

    def check_changed(self, changed):
        self.assertFalse(compare(self.base, self.sections, changed, self.sections))

    def test_reorder_and_mapping_rename_with_section_reindex(self):
        split = [sym('$x.99', section=2, value=8, typ=0, binding=0, size=0),
                 sym('alias', section=2), sym('foo', section=2)]
        self.assertTrue(compare(self.base, self.sections, split, ['', '.data', '.text']))

    def test_alias_multiplicity(self):
        self.check_changed(self.base[1:])
        self.check_changed(self.base + [deepcopy(self.base[1])])

    def test_changed_fields(self):
        for field, value in [('value', 5), ('section', 2), ('type', 1),
                             ('binding', 2), ('other', 1), ('size', 5), ('name', 'extra')]:
            with self.subTest(field=field):
                changed = deepcopy(self.base)
                changed[0][field] = value
                self.check_changed(changed)

    def test_mapping_offset_and_kind(self):
        for field, value in [('value', 9), ('name', '$d.9')]:
            changed = deepcopy(self.base)
            changed[2][field] = value
            self.check_changed(changed)

    def test_unexpected_missing_extra(self):
        self.check_changed(self.base[:-1])
        self.check_changed(self.base + [sym('extra')])

    def test_ambiguities(self):
        for records, sections in [
            (self.base + [sym('foo', value=7)], self.sections),
            (self.base + [sym('$x.2', value=8, typ=0, binding=0, size=0)], self.sections),
            (self.base, ['', '.text', '.text']),
        ]:
            with self.subTest(records=records, sections=sections):
                with self.assertRaises(Invalid):
                    project(records, sections)

    def test_explicit_target_transition(self):
        original = [sym('target')]
        split = [sym('target', section=0, value=0, size=0, typ=0)]
        before = next(iter(project(original, self.sections)))
        after = next(iter(project(split, self.sections)))
        self.assertFalse(compare(original, self.sections, split, self.sections))
        self.assertTrue(compare(original, self.sections, split, self.sections, (before, after), policy=POLICY))
        with self.assertRaises(Invalid):
            compare(original * 2, self.sections, split, self.sections, (before, after), policy=POLICY)
        bad = [sym('target', section=0, value=1, size=0, typ=0)]
        bad_id = next(iter(project(bad, self.sections)))
        with self.assertRaises(Invalid):
            compare(original, self.sections, bad, self.sections, (before, bad_id), policy=POLICY)
        self.assertFalse(compare(original + [sym('extra')], self.sections, split, self.sections, (before, after), policy=POLICY))

    def test_validation_and_mapping_scope(self):
        for field, value in [('section', True), ('section', 1.0), ('section', 0xff00),
                             ('value', -1), ('size', 2**32), ('type', 16),
                             ('binding', False), ('other', 256)]:
            record = sym('a'); record[field] = value
            with self.subTest(field=field, value=value), self.assertRaises(Invalid):
                project([record], self.sections)
        for typ, binding in [(2, 0), (0, 1)]:
            self.assertFalse(compare([sym('$x.1', typ=typ, binding=binding)], self.sections,
                                     [sym('$x.2', typ=typ, binding=binding)], self.sections))
        records = [sym('', section=1, typ=3, binding=0), sym('', section=2, typ=3, binding=0),
                   sym('$x', value=1, typ=0, binding=0), sym('$x', value=2, typ=0, binding=0)]
        self.assertEqual(sum(project(records, self.sections).values()), 4)

    def test_policy_required_and_restricted(self):
        for binding, other in [(0, 0), (2, 0), (1, 2)]:
            left = [sym('target', binding=binding, other=other)]
            right = [sym('target', section=0, value=0, size=0, typ=0, binding=binding, other=other)]
            pair = (next(iter(project(left, self.sections))), next(iter(project(right, self.sections))))
            for policy in (None, POLICY):
                with self.assertRaises(Invalid):
                    compare(left, self.sections, right, self.sections, pair, policy=policy)

    def test_decoder_integration(self):
        root = Path(__file__).resolve().parent.parent / 'v4160-105c4-owner-symbol-reloc-next'
        def load(name, path):
            spec = importlib.util.spec_from_file_location(name, path)
            module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
            return module
        decoder = load('owner_decoder', root / 'check.py')
        with patch.dict('sys.modules', {'check': decoder}):
            fixture = load('owner_fixture', root / 'test_decode.py')
        decoded = decoder.decode(fixture.fixture()[0])
        records, sections = adapt_decoder(decoded)
        self.assertTrue(compare(records, sections, records, sections))
        self.assertEqual(sum(project(records, sections).values()), 3)
        bad = deepcopy(decoded); bad['symbols'][1]['table'] = 3
        with self.assertRaises(Invalid):
            adapt_decoder(bad)
        bad = deepcopy(decoded); bad['symbols'][1]['index'] = 2
        with self.assertRaises(Invalid):
            adapt_decoder(bad)


if __name__ == '__main__':
    unittest.main()
