#!/usr/bin/env python3
"""Mutation tests on freshly compiled objects, changed in memory only."""
import copy
import runpy
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

P = runpy.run_path(str(Path(__file__).with_name('probe.py')))


def run_suite(suite, runner=None):
    if suite.countTestCases() == 0:
        return 1
    runner = runner or unittest.TextTestRunner(verbosity=2)
    return 0 if runner.run(suite).wasSuccessful() else 1


class Projection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='bd46-tests-')
        cls.work = Path(cls.temp.name)
        cls.data, cls.spec, cls.ELF = P['snapshot_inputs']()
        # Compile all four even when the current unsupported addrsig prevents proof.
        try:
            P['compile_pair'](cls.work, cls.data, cls.spec, cls.ELF)
        except ValueError as exc:
            if 'unsupported addrsig' not in str(exc):
                raise
        cls.raw = {(lang, form): (cls.work / (lang + '-' + form + '.o')).read_bytes()
                   for lang in ('c', 'cpp') for form in ('original', 'split')}

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def setUp(self):
        self.a = self.ELF(self.raw['c', 'original'])
        self.b = self.ELF(self.raw['c', 'split'])
        # Synthetic supported case: erase only the addrsig payload, without
        # asserting that the real objects satisfy this unsupported case.
        self.a.section('.llvm_addrsig')['size'] = 0
        self.b.section('.llvm_addrsig')['size'] = 0
        P['compare'](self.a, self.b)

    def reject(self, a=None, b=None):
        with self.assertRaises(ValueError):
            P['compare'](a or self.a, b or self.b)

    def test_real_objects_fail_closed(self):
        for lang in ('c', 'cpp'):
            with self.subTest(lang=lang), self.assertRaisesRegex(ValueError, 'unsupported addrsig'):
                P['compare'](self.ELF(self.raw[lang, 'original']), self.ELF(self.raw[lang, 'split']))

    def test_each_incoming_field_on_each_side(self):
        for side in ('a', 'b'):
            for owner, offset, typ, addend, target in P['INCOMING']:
                for field in ('owner', 'offset', 'type', 'addend', 'target', 'targetattrs'):
                    with self.subTest(side=side, owner=owner, field=field):
                        a, b = copy.deepcopy(self.a), copy.deepcopy(self.b)
                        e = a if side == 'a' else b
                        r = next(r for r in e.relocations if e.sections[r['section']]['name'] == owner and r['offset'] == offset and e.symbols[r['symbol']]['name'] == target)
                        if field == 'owner': r['section'] = next(s['index'] for s in e.sections if s['name'] == '.text.tsl9_record_continuations_block_ee68')
                        elif field == 'offset': r['offset'] += 1
                        elif field == 'type': r['type'] = 16
                        elif field == 'addend': r['addend'] = 1
                        elif field == 'target': r['symbol'] = next(s['index'] for s in e.symbols if s['name'] == next(n for n in P['NAMES'] if n != target))
                        else: e.symbols[r['symbol']]['other'] = 2
                        self.reject(a, b)

    def test_leaf_bytes_and_metadata(self):
        for name in P['LEAVES']:
            for field in ('bytes', 'flags', 'align', 'link', 'info', 'type', 'size'):
                with self.subTest(leaf=name, field=field):
                    a = copy.deepcopy(self.a); s = a.section(name)
                    if field == 'bytes':
                        raw = bytearray(a.raw); raw[s['offset']] ^= 1; a.raw = bytes(raw)
                    else: s[field] ^= 1
                    self.reject(a=a)

    def test_mapping(self):
        for field in ('ref', 'info', 'other', 'owner', 'offset', 'kind', 'multiplicity', 'invalid_name'):
            with self.subTest(field=field):
                b = copy.deepcopy(self.b)
                s = next(s for s in b.symbols if s['name'].startswith('$x.'))
                if field == 'ref': b.relocations[0]['symbol'] = s['index']
                elif field == 'info': s['info'] = 16
                elif field == 'other': s['other'] = 2
                elif field == 'owner': s['section'] = 0
                elif field == 'offset': s['value'] = b.sections[s['section']]['size']
                elif field == 'kind': s['name'] = s['name'].replace('$x.', '$d.')
                elif field == 'invalid_name': s['name'] += 'tail'
                else:
                    other = next(x for x in b.symbols if x['name'].startswith('$x.') and x is not s)
                    other['section'] = s['section']
                    other['value'] = s['value']
                self.reject(b=b)

    def test_other_symbol_and_rela(self):
        b = copy.deepcopy(self.b); s = next(s for s in b.symbols if s['name'] == 'tsl9_callback_external_9124'); s['other'] = 2; self.reject(b=b)
        b = copy.deepcopy(self.b); b.relocations[0]['addend'] += 1; self.reject(b=b)
        b = copy.deepcopy(self.b); b.relocations[0], b.relocations[1] = b.relocations[1], b.relocations[0]; self.reject(b=b)
        b = copy.deepcopy(self.b); b.relocations[0]['type'] = 255; self.reject(b=b)
        b = copy.deepcopy(self.b); s = copy.deepcopy(b.symbols[-1]); s['index'] = len(b.symbols); s['name'] = 'extra'; b.symbols.append(s); b.section('.symtab')['size'] += 16; self.reject(b=b)

    def test_section_links_and_unsupported_types(self):
        for sec, field, value in (('.text', 'flags', 0x86), ('.text', 'flags', 0x206), ('.text', 'type', 17), ('.text', 'info', 1), ('.text', 'link', 1), ('.symtab', 'link', 2), ('.symtab', 'info', 0), ('.rela.text.tsl9_record_continuations_block_ee58', 'link', 1), ('.rela.text.tsl9_record_continuations_block_ee58', 'info', 2)):
            with self.subTest(section=sec, field=field):
                b = copy.deepcopy(self.b); b.section(sec)[field] = value; self.reject(b=b)

    def test_file_name_and_source(self):
        b = copy.deepcopy(self.b); next(s for s in b.symbols if s['info'] == 4)['name'] = 'original.c'; self.reject(b=b)
        with self.assertRaises(ValueError): P['split_source'](self.data[P['SRC']] + b'\n')

    def test_compile_failure_each_language_and_form(self):
        for failed_lang in ('c', 'cpp'):
            for failed_form in ('original', 'split'):
                with self.subTest(lang=failed_lang, form=failed_form), tempfile.TemporaryDirectory(prefix='bd46-failure-') as tmp:
                    calls = []
                    def runner(cmd, **kwargs):
                        obj = Path(cmd[-1]); lang, form = obj.stem.split('-'); calls.append((lang, form))
                        if (lang, form) == (failed_lang, failed_form): raise ValueError('simulated compiler failure')
                        obj.write_bytes(self.raw[lang, form])
                    with self.assertRaisesRegex(ValueError, 'simulated compiler failure'):
                        P['compile_pair'](Path(tmp), self.data, self.spec, self.ELF, runner)
                    self.assertEqual(len(calls), 4)

    def test_nonzero_compiler_exit(self):
        failed = mock.Mock(returncode=1, stdout='', stderr='failed')
        with mock.patch('subprocess.run', return_value=failed):
            with self.assertRaisesRegex(ValueError, 'compiler failed'):
                P['checked_run'](['clang'])

    def test_empty_suite(self):
        self.assertEqual(run_suite(unittest.TestSuite()), 1)


if __name__ == '__main__':
    sys.exit(run_suite(unittest.defaultTestLoader.loadTestsFromTestCase(Projection)))
