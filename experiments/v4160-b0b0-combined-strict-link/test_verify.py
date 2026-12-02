"""Synthetic Python data only: no compiler, linker, ELF or target execution."""
import copy
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import types
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify as v


def fixtures():
    regions, sections, symbols = [], [], []
    for i in range(68):
        start = 0x8000 + 4 * i
        name = 'f_%x' % start
        regions.append(dict(name=name, start=start, end=start + 4, bytes=4,
                            original_sha256=hashlib.sha256(b'aaaa').hexdigest()))
        sections.append(dict(name='.text.' + name, index=i + 1, flags=6, type=1, size=4, alignment=2))
        symbols.append(dict(name=name, index=i + 1, value=0, size=4, info=18, other=0))
    return regions, types.SimpleNamespace(kind=1, flags=1, sections=sections, symbols=symbols, relocations=[])


class Tests(unittest.TestCase):
    def test_layout_spec(self):
        layout = v.load(v.LAYOUT, v.LAYOUT_SHA, 'synthetic_layout')
        regions, _ = fixtures()
        image = b'aaaa' * 68
        layout.validate_windows(regions, image, 0x8000)
        for mutation in ('duplicate', 'overlap', 'unaligned', 'bounds', 'size', 'suffix', 'hash'):
            data = copy.deepcopy(regions)
            if mutation == 'duplicate':
                data[1]['name'] = data[0]['name']
            elif mutation == 'overlap':
                data[0]['end'] += 2
                data[0]['bytes'] += 2
            elif mutation == 'unaligned':
                data[0]['start'] += 1
            elif mutation == 'bounds':
                data[-1]['end'] += 4
            elif mutation == 'size':
                data[0]['bytes'] += 1
            elif mutation == 'suffix':
                data[0]['name'] = 'f_8002'
            else:
                data[0]['original_sha256'] = '0' * 64
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                layout.validate_windows(data, image, 0x8000)
        with self.assertRaises(ValueError):
            layout.parse_spec(b'{"regions":[],"regions":[]}')

    def test_object_layout(self):
        r, obj = fixtures()
        v.check_object(obj, r)
        for mutation in ('overlap', 'duplicate_region', 'duplicate_section', 'alignment', 'odd_address',
                         'size', 'extra_alloc', 'duplicate_symbol', 'symbol_index', 'symbol_size'):
            regions, elf = copy.deepcopy((r, obj))
            if mutation == 'overlap':
                regions[0]['end'] += 2
            elif mutation == 'duplicate_region':
                regions[1]['name'] = regions[0]['name']
            elif mutation == 'duplicate_section':
                elf.sections[1]['name'] = elf.sections[0]['name']
            elif mutation == 'alignment':
                elf.sections[0]['alignment'] = 3
            elif mutation == 'odd_address':
                regions[0]['start'] += 1
            elif mutation == 'size':
                elf.sections[0]['size'] += 1
            elif mutation == 'extra_alloc':
                elf.sections.append(dict(name='.extra', flags=2, size=1))
            elif mutation == 'duplicate_symbol':
                elf.symbols.append(copy.deepcopy(elf.symbols[0]))
            elif mutation == 'symbol_index':
                elf.symbols[0]['index'] = 2
            else:
                elf.symbols[0]['size'] -= 1
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                v.check_object(elf, regions)

    def test_script(self):
        regions, _ = fixtures()
        text = v.script_for(regions)
        self.assertEqual(text.count('KEEP('), 68)
        self.assertNotIn('/DISCARD/', text)
        self.assertNotIn('defsym', text)
        self.assertIn('.text.f_8000 0x8000 : { KEEP(*(.text.f_8000)) }', text)
        regions[0]['name'] = 'x) *(.text'
        with self.assertRaises(ValueError):
            v.script_for(regions)

    def test_inventory(self):
        x = dict(name='missing', index=0)
        y = dict(name='unused', index=0)
        obj = types.SimpleNamespace(symbols=[x, y], relocations=[dict(symbol=x), dict(symbol=x)])
        self.assertEqual(v.undefined_inventory(obj), {'missing': 2, 'unused': 0})
        obj.symbols.append(dict(name='missing', index=0))
        with self.assertRaises(ValueError):
            v.undefined_inventory(obj)
        obj.symbols.pop()
        obj.relocations.append(dict(symbol=copy.deepcopy(x)))
        with self.assertRaises(ValueError):
            v.undefined_inventory(obj)

    def test_diagnostics_fail_closed(self):
        valid = 'ld.lld: error: undefined symbol: x\n>>> referenced by a.c\n>>>               file.o:(fn)\n'
        self.assertEqual(v.analyze_stderr(valid, {'x': 1}), ['x'])
        self.assertEqual(v.reported_names(valid.replace('\n', '\r\r\n')), {'x'})
        for bad in (valid[:-1], valid + 'ld.lld: error: overlap\n', valid + '>>> referenced 3 more times\n',
                    valid + valid, valid.replace('x\n', 'y\n', 1),
                    'ld.lld: error: undefined symbol: x\n',
                    'ld.lld: error: undefined symbol: x\n>>> referenced by a.c\n',
                    'ld.lld: error: undefined symbol: x\n>>> referenced by a.c\n>>>               \n',
                    'ld.lld: error: undefined symbol: x\n>>> referenced by \n>>>               file.o:(fn)\n',
                    valid + 'ld.lld: error: too many errors emitted\n'):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                v.analyze_stderr(bad, {'x': 1})

    def test_matching_names_and_silently_removed_reference_still_fail_whole_run(self):
        # One entire reference pair is absent with no truncation marker. Its
        # absence cannot be detected by syntax/name comparison alone.
        stderr = 'ld.lld: error: undefined symbol: x\n>>> referenced by a.c\n>>>               file.o:(fn)\n'
        full = stderr + '>>> referenced by b.c\n>>>               file.o:(other)\n'
        self.assertEqual(v.analyze_stderr(full, {'x': 2}), ['x'])
        self.assertEqual(v.analyze_stderr(stderr, {'x': 2}), ['x'])
        for message, statuses in ((full, (1, 1)), (stderr, (1, 1)), (full, (1, 0)), (full, (0, 1))):
            with self.subTest(message=message, statuses=statuses), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                for name, data in (('source', b'original'), ('origin', b'original'),
                                   ('leaf', b'leaf'), ('spec', b'spec'), ('image', b'image'),
                                   ('manifest', json.dumps({}).encode())):
                    (root / name).write_bytes(data)
                parser = types.SimpleNamespace(ELF=lambda path: object())
                flags = types.SimpleNamespace(flags=lambda unit, mode: [])
                p = types.SimpleNamespace(SOURCE='source', ORIGIN='origin', MANIFEST=root / 'manifest',
                    FLAGS_SCRIPT='flags', FLAGS_SHA='flags-hash', PARSER='parser', PARSER_SHA='parser-hash',
                    manifest_check=lambda *args: {}, split=lambda source: b'split',
                    load_pinned=lambda path, *args: flags if path == 'flags' else parser)
                q = types.SimpleNamespace(load_previous=lambda: p, tool=lambda *args: None,
                    checked=lambda data, *args: data, LEAF=root / 'leaf', LEAF_SHA='leaf-hash',
                    CLANG_SHA='clang-hash', LLD_SHA='lld-hash', EXTRA=[], NAME='entry', compare=lambda *args: None)
                layout = types.SimpleNamespace(SPEC_PATH=root / 'spec', BIN_PATH=root / 'image', BASE=0,
                    verify=lambda *args: None, validate_windows=lambda *args: [{}] * 68,
                    parse_spec=lambda data: {'regions': []}, source_inventory=lambda *args: ['entry'])
                calls = []
                status_iter = iter(statuses)
                def invoke(partial, path, digest, args, cwd, env, allow_failure=False):
                    calls.append((args, allow_failure))
                    status = next(status_iter) if allow_failure else 0
                    return types.SimpleNamespace(returncode=status, stdout=b'',
                                                 stderr=message.encode() if status else b'')
                output, errors = io.StringIO(), io.StringIO()
                with mock.patch.object(v, 'ROOT', root), mock.patch.object(v, 'HERE', root), \
                     mock.patch.object(v, 'load', side_effect=[q, layout]), \
                     mock.patch.object(v, 'invoke', side_effect=invoke), \
                     mock.patch.object(v, 'check_object'), mock.patch.object(v, 'check_final'), \
                     mock.patch.object(v, 'undefined_inventory', return_value={'x': 2}), \
                     mock.patch.object(v, 'script_for', return_value='SECTIONS {}\n'), \
                     mock.patch.object(sys, 'argv', ['verify.py', '--clang', '/fake/clang', '--lld', '/fake/lld']), \
                     redirect_stdout(output), redirect_stderr(errors):
                    self.assertEqual(v.main(), 1)
                self.assertEqual(sum(allow for _, allow in calls), 2)
                self.assertEqual(output.getvalue().count('undefined names match only'), sum(statuses))
                self.assertEqual(output.getvalue().count('reference-site completeness is unknown'), 2 * sum(statuses))
                self.assertEqual(output.getvalue().count('strict link succeeded'), 2 - sum(statuses))
                self.assertIn('one or more strict links failed', errors.getvalue())

    def test_hash_pins(self):
        with self.assertRaisesRegex(ValueError, 'SHA-256 mismatch'):
            v.load(v.PARTIAL, '0' * 64, 'bad')


if __name__ == '__main__':
    unittest.main()
