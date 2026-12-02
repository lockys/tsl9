#!/usr/bin/env python3
"""Symbol inventory projection controls on real and synthetic ELF metadata."""
import importlib.util
import os
from pathlib import Path
import runpy
import tempfile
from types import SimpleNamespace
import unittest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('aggregate_insert_probe', HERE / 'aggregate_insert_probe.py')
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)
ELF = runpy.run_path(str(probe.PARSER))['ELF']
BASELINE = Path(os.environ.get('TSL9_AGGREGATE_BASELINE',
    r'C:\Users\locky\AppData\Local\Temp\tsl9-105c4-aggregate-baseline-3a37d4ba86d6482b9402d3b0ae4080db'))


class SymbolProjectionTests(unittest.TestCase):
    def test_real_target_metadata_mutations(self):
        for mode in ('c', 'cpp'):
            path = BASELINE / ('NOT-FLASHABLE-unplaced-' + mode + '.o')
            if not path.is_file():
                self.fail('missing baseline: ' + str(path))
            elf = ELF(path)
            expected = probe.symbol_projection(elf)
            tables = [(idx, i) for idx, syms in elf.symbol_tables.items()
                      for i, s in enumerate(syms) if s['name'] == probe.NAME and s['index'] != 0]
            self.assertEqual(len(tables), 1)
            tab, index = tables[0]
            entry = elf.sections[tab]['offset'] + 16 * index
            # st_value, st_size, st_info (binding/type), st_other (visibility)
            for delta in (4, 8, 12, 13):
                with self.subTest(mode=mode, delta=delta), tempfile.TemporaryDirectory() as tmp:
                    raw = bytearray(elf.raw)
                    raw[entry + delta] ^= 1
                    mutated = Path(tmp) / 'mutated.o'
                    mutated.write_bytes(raw)
                    self.assertNotEqual(expected, probe.symbol_projection(ELF(mutated)))

    def test_alias_checker_rejects_missing_wrong_and_duplicate(self):
        def sym(name, index, value):
            return {'name': name, 'index': index, 'value': value, 'info': 0x10}
        alias, target = sym('alias', 1, 20), sym('target', 1, 20)
        probe.verify_aliases(SimpleNamespace(symbols=[alias, target]), {'alias': 'target'})
        for symbols in ([target], [sym('alias', 0, 0), target],
                        [sym('alias', 1, 21), target], [alias, alias, target]):
            with self.subTest(symbols=symbols), self.assertRaises(ValueError):
                probe.verify_aliases(SimpleNamespace(symbols=symbols), {'alias': 'target'})

    def test_mapping_ordinals_and_duplicate_counts(self):
        def model(names):
            return SimpleNamespace(sections=[{'name': ''}, {'name': '.text.foo'}],
                symbols=[{'name': n, 'index': 1, 'value': 4, 'size': 0, 'info': 0, 'other': 0}
                         for n in names])
        self.assertEqual(probe.symbol_projection(model(['$x.1'])),
                         probe.symbol_projection(model(['$x.902'])))
        self.assertNotEqual(probe.symbol_projection(model(['$x.1'])),
                            probe.symbol_projection(model(['$d.1'])))
        self.assertNotEqual(probe.symbol_projection(model(['$x.1'])),
                            probe.symbol_projection(model(['$x.1', '$x.2'])))
        self.assertNotEqual(probe.symbol_projection(model(['$x.bad'])),
                            probe.symbol_projection(model(['$x.1'])))
        global_mapping = model(['$x.1'])
        global_mapping.symbols[0]['info'] = 0x10
        self.assertNotEqual(probe.symbol_projection(global_mapping),
                            probe.symbol_projection(model(['$x.1'])))
        unsupported = model(['x'])
        unsupported.symbols[0]['index'] = 0xffff
        with self.assertRaises(ValueError):
            probe.symbol_projection(unsupported)


if __name__ == '__main__':
    unittest.main()
