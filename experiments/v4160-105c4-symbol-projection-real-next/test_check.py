import contextlib
import copy
import hashlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import check


REFS = [('.text.tsl9_feature_external_10944', 8, 23, 0),
        ('.text.tsl9_feature_state_records_block_10bde', 6, 23, 0)]


def fixture(original):
    names = [''] + ['section%d' % i for i in range(1, 26)]
    names[2], names[3] = (x[0] for x in REFS)
    names[25] = '.text.tsl9_feature_state_records_provider_105c4'
    def symbol(name, index, section, typ=0, binding=0, size=0):
        return dict(name=name, index=index, table=1, section=section, type=typ,
                    binding=binding, other=0, value=0, size=size)
    symbols = [symbol('', 0, 0), symbol(check.TARGET, 1, 25 if original else 0,
               2 if original else 0, 1, 12 if original else 0),
               symbol('old.c' if original else 'new.c', 2, 0xfff1, 4)]
    if original:
        symbols.append(symbol('$x', 3, 25))
    refs = [dict(source_name=n, offset=o, type=t, addend=a, target_table=1, target_index=1)
            for n, o, t, a in REFS]
    return dict(section_names=names, symbols=symbols, relocations=refs)


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        check.decoder, check.projection = check.load_helpers()

    def test_exact_residual_multiset(self):
        original, split = fixture(True), fixture(False)
        # An extra copy on each side cancels by multiplicity, leaving one old.c.
        original['symbols'].append(dict(original['symbols'][2], index=4))
        split['symbols'].append(dict(original['symbols'][2], index=3))
        result = check.analyze(original, split)
        self.assertEqual(result['original_only_count'], 2)
        self.assertEqual(result['split_only_count'], 1)
        self.assertEqual(result['original_only'], [
            ("(('mapping', 'x'), ('section', '.text.tsl9_feature_state_records_provider_105c4'), 0, 0, 0, 0, 0)", 1),
            ("(('name', 'old.c'), ('special', 'ABS'), 4, 0, 0, 0, 0)", 1)])
        self.assertEqual(result['split_only'], [("(('name', 'new.c'), ('special', 'ABS'), 4, 0, 0, 0, 0)", 1)])
        self.assertFalse(result['comparator_equal_after_target_removal'])

    def test_unsafe_identities(self):
        for kind in ('symbol', 'section'):
            a = fixture(True)
            if kind == 'symbol':
                a['symbols'][2]['name'] = 'secret/path.c'
            else:
                a['section_names'][4] = 'secret/path'
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                check.analyze(a, fixture(False))

    def test_missing_oversized_and_hash_mismatch(self):
        with tempfile.TemporaryDirectory() as directory, mock.patch.object(check, 'SNAPSHOTS', Path(directory)):
            with self.assertRaises(ValueError):
                check.read_pinned()
            first = Path(directory) / next(iter(check.PINS))
            for data in (b'x' * (check.LIMIT + 1), b'wrong'):
                first.write_bytes(data)
                with self.assertRaises(ValueError):
                    check.read_pinned()

    def test_helper_mismatch_and_bounded(self):
        with tempfile.TemporaryDirectory() as directory, mock.patch.object(check, 'BASE', Path(directory)):
            helper = Path(directory) / check.HELPERS[0][1] / 'check.py'
            helper.parent.mkdir()
            for data in (b'raise RuntimeError("secret/path")', b'x' * (check.LIMIT + 1)):
                helper.write_bytes(data)
                with self.assertRaises(ValueError):
                    check.load_helpers()

    def test_main_sanitizes_failures_and_is_incomplete(self):
        for target, error in [('load_helpers', RuntimeError('secret/path')),
                              ('read_pinned', OSError('secret/path'))]:
            out = io.StringIO()
            with mock.patch.object(check, target, side_effect=error), contextlib.redirect_stdout(out):
                self.assertEqual(check.main(), 1)
            self.assertIn('INCOMPLETE', out.getvalue())
            self.assertNotIn('secret', out.getvalue())

    def test_malformed_elf_sanitized(self):
        blobs = {name: b'not an ELF' for name in check.PINS}
        out = io.StringIO()
        with mock.patch.object(check, 'read_pinned', return_value=blobs), contextlib.redirect_stdout(out):
            self.assertEqual(check.main(), 1)
        self.assertIn('ERROR:', out.getvalue())
        self.assertIn('INCOMPLETE', out.getvalue())

    def test_mutations(self):
        for field in ('type', 'binding', 'other', 'section', 'value', 'size'):
            a = fixture(True)
            a['symbols'][1][field] += 1
            with self.subTest(field=field), self.assertRaises(ValueError):
                check.analyze(a, fixture(False))

    def test_incoming_reference_mutations_on_each_side(self):
        for side in (0, 1):
            for index in range(len(REFS)):
                for field in ('source_name', 'offset', 'type', 'addend',
                              'target_table', 'target_index'):
                    pair = [fixture(True), fixture(False)]
                    ref = pair[side]['relocations'][index]
                    ref[field] = 'unexpected' if field == 'source_name' else ref[field] + 1
                    with self.subTest(side=side, index=index, field=field):
                        with self.assertRaisesRegex(ValueError, '^target incoming RELA set changed$'):
                            check.analyze(*pair)

            for index in range(len(REFS)):
                for operation in ('missing', 'duplicate'):
                    pair = [fixture(True), fixture(False)]
                    refs = pair[side]['relocations']
                    if operation == 'missing':
                        refs.pop(index)
                    else:
                        refs.append(dict(refs[index]))
                    with self.subTest(side=side, index=index, operation=operation):
                        with self.assertRaisesRegex(ValueError, '^target incoming RELA set changed$'):
                            check.analyze(*pair)

    def test_target_and_source_identity_cardinality_on_each_side(self):
        for side in (0, 1):
            for operation in ('missing', 'duplicate'):
                pair = [fixture(True), fixture(False)]
                symbols = pair[side]['symbols']
                if operation == 'missing':
                    symbols.pop(1)
                else:
                    symbols.append(dict(symbols[1]))
                with self.subTest(side=side, identity='target', operation=operation):
                    with self.assertRaisesRegex(ValueError, '^target missing, duplicated, or changed$'):
                        check.analyze(*pair)

            for index, (source, _, _, _) in enumerate(REFS):
                for operation in ('missing', 'duplicate'):
                    pair = [fixture(True), fixture(False)]
                    names = pair[side]['section_names']
                    if operation == 'missing':
                        names[2 + index] = 'missing_source'
                    else:
                        names[4] = source
                    with self.subTest(side=side, source=source, operation=operation):
                        with self.assertRaisesRegex(ValueError, '^incoming source section identity ambiguous$'):
                            check.analyze(*pair)


if __name__ == '__main__':
    unittest.main()
