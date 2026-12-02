import copy
import unittest
from pathlib import Path
from types import SimpleNamespace

import probe


def fixture():
    symbols = [
        {'name': probe.CALLER, 'section': 1, 'info': 18, 'value': 0, 'size': 8},
        {'name': probe.ALIAS, 'section': 2, 'info': 16, 'value': 0},
        {'name': probe.TARGET, 'section': 2, 'info': 18, 'value': 0, 'size': 4},
    ]
    e = SimpleNamespace(header=[1], program_headers=[], symbols=symbols,
                        sections=[{}, {'size': 8, 'type': 1, 'flags': 4}, {'size': 4, 'type': 1, 'flags': 4}],
                        relocations=[{'section': 1, 'offset': 4, 'type': 17, 'symbol': 1, 'addend': 0}])
    e.data = lambda section: b'\0\0\0\0\xef\0\0\0'
    return e


class Controls(unittest.TestCase):
    def test_controls_specific_reasons(self):
        e = fixture()
        probe.linked(e)
        missing = copy.deepcopy(e)
        missing.symbols[2]['section'] = 0
        self.assertTrue(probe.defined(probe.symbol(missing, probe.ALIAS)))
        probe.negative('missing-provider', 'provider not defined global', lambda: probe.linked(missing))
        wrong = copy.deepcopy(e)
        wrong.symbols[1]['value'] = 1
        probe.negative('wrong-alias', 'alias/provider mismatch', lambda: probe.linked(wrong))
        for mode in ('missing', 'wrong-type'):
            mutant = copy.deepcopy(e)
            if mode == 'missing': mutant.relocations.clear()
            else: mutant.relocations[0]['type'] = 18
            probe.negative(mode, 'caller JAL relocation count', lambda: probe.linked(mutant))

    def test_unrelated_errors_not_accepted(self):
        for exc in (ValueError('other'), KeyError('bad')):
            def fail(): raise exc
            with self.assertRaises(type(exc)):
                probe.negative('control', 'expected', fail)
        with self.assertRaisesRegex(ValueError, 'unexpectedly passed'):
            probe.negative('control', 'expected', lambda: None)

    def test_site_bytes_and_bounds(self):
        for change, message in (
            (lambda e: e.relocations[0].update(offset=3), 'JAL offset'),
            (lambda e: e.symbols[0].update(size=7), 'JAL out of bounds'),
            (lambda e: e.sections[1].update(size=7), 'function extent out of bounds'),
            (lambda e: setattr(e, 'data', lambda section: b'\0' * 8), 'JAL bytes'),
        ):
            e = fixture(); change(e)
            with self.assertRaisesRegex(ValueError, message): probe.linked(e)

    def test_additional_site_relocations_and_original_target(self):
        for offset in range(4, 8):
            e = fixture()
            e.relocations.append({'section': 1, 'offset': offset, 'type': 51, 'symbol': 1, 'addend': 0})
            with self.assertRaisesRegex(ValueError, 'additional relocation starts at JAL'):
                probe.linked(e)
        for section, offset in ((1, 3), (1, 8), (2, 4)):
            e = fixture()
            e.relocations.append({'section': section, 'offset': offset, 'type': 51, 'symbol': 1, 'addend': 0})
            probe.linked(e)
        e = fixture(); e.relocations.append(dict(e.relocations[0]))
        with self.assertRaisesRegex(ValueError, 'caller JAL relocation count'):
            probe.linked(e)
        for mutate in (lambda e: e.symbols[1].update(name='wrong'),
                       lambda e: e.relocations[0].update(addend=1)):
            e = fixture(); e.symbols[1]['section'] = 0; mutate(e)
            with self.assertRaisesRegex(ValueError, 'wrong original JAL target/addend'):
                probe.original(e)

    def test_equivalent_linked_reference(self):
        e = fixture()
        e.symbols.append({'name': 'section-symbol', 'section': 2, 'info': 0, 'value': 0})
        e.relocations[0]['symbol'] = 3
        probe.linked(e)
        e.relocations[0]['addend'] = 1
        with self.assertRaisesRegex(ValueError, 'effective target'): probe.linked(e)

    def test_function_location_controls(self):
        for change, message in (
            (lambda e: e.symbols[2].update(info=16), 'not a defined global function'),
            (lambda e: e.symbols[2].update(section=3), 'function section out of bounds'),
            (lambda e: e.sections[2].update(flags=0), 'function section not executable'),
            (lambda e: e.sections[2].update(type=8), 'function section not executable'),
            (lambda e: e.symbols[2].update(value=4), 'function extent out of bounds'),
            (lambda e: e.symbols[2].update(size=5), 'function extent out of bounds'),
            (lambda e: e.symbols[2].update(size=0), 'function extent out of bounds'),
        ):
            e = fixture(); change(e)
            with self.assertRaisesRegex(ValueError, message): probe.linked(e)

    def test_restricted_dependencies(self):
        paths = [Path('C:/checkout/source.c'), Path('C:/ndk/stdint.h')]
        self.assertEqual(probe.dependency_paths('unit.o: C:/checkout/source.c \\\n C:/ndk/stdint.h\n', paths), [str(p).replace('\\', '/') for p in paths])
        for bad in ('C:/a b/f.c', 'C:/a#b/f.c', 'C:/a$b/f.c'):
            with self.assertRaisesRegex(ValueError, 'unsupported dependency path'):
                probe.dependency_paths('unit.o: x y', [Path(bad), paths[1]])
        for bad in ('unit.o: x $$y', 'unit.o: x \\#y'):
            with self.assertRaisesRegex(ValueError, 'unsupported dependency syntax'):
                probe.dependency_paths(bad, paths)
        self.assertEqual(probe.dependency_paths(r'unit.o: C:\checkout\source.c C:\ndk\stdint.h', paths), [r'C:\checkout\source.c', r'C:\ndk\stdint.h'])


if __name__ == '__main__': unittest.main()
