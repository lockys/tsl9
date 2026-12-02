#!/usr/bin/env python3
"""Negative controls against actual saved aggregate ELF, not firmware execution."""
import importlib.util
import os
from pathlib import Path
import runpy
import struct
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('aggregate_insert_probe', HERE / 'aggregate_insert_probe.py')
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)
ELF = runpy.run_path(str(probe.PARSER))['ELF']
BASELINE = Path(os.environ.get('TSL9_AGGREGATE_BASELINE',
    r'C:\Users\locky\AppData\Local\Temp\tsl9-105c4-aggregate-baseline-3a37d4ba86d6482b9402d3b0ae4080db'))


class ActualAggregateRelocations(unittest.TestCase):
    def test_mutated_real_relocations(self):
        for mode in ('c', 'cpp'):
            original = BASELINE / ('NOT-FLASHABLE-unplaced-' + mode + '.o')
            if not original.is_file():
                self.fail('missing baseline: ' + str(original))
            source = ELF(original)
            expected = probe.relocation_projection(source)
            rela = next(s for s in source.sections if s['type'] == 4 and s['size'] >= 12)
            # r_offset, low r_info/type byte, r_addend: all changes are actual ELF bytes.
            for offset in (rela['offset'], rela['offset'] + 4, rela['offset'] + 8):
                with self.subTest(mode=mode, byte_offset=offset), tempfile.TemporaryDirectory() as directory:
                    raw = bytearray(source.raw)
                    raw[offset] ^= 1
                    path = Path(directory) / 'mutated.o'
                    path.write_bytes(raw)
                    self.assertNotEqual(expected, probe.relocation_projection(ELF(path)))

    def test_real_relocation_header_mutations(self):
        for mode in ('c', 'cpp'):
            source = ELF(BASELINE / ('NOT-FLASHABLE-unplaced-' + mode + '.o'))
            expected = probe.relocation_headers(source)
            rela = next(s for s in source.sections if s['type'] == 4 and s['size'] >= 12)
            shoff = struct.unpack_from('<I', source.raw, 32)[0]
            header = shoff + 40 * rela['index']
            # sh_flags, sh_addralign and sh_info (owner section); actual header bytes.
            changes = ((header + 8, rela['flags'] ^ 1),
                       (header + 32, rela['alignment'] ^ 1),
                       (header + 28, next(s['index'] for s in source.sections
                                           if s['index'] and s['index'] != rela['info'] and s['name'])))
            for offset, replacement in changes:
                with self.subTest(mode=mode, field_offset=offset), tempfile.TemporaryDirectory() as directory:
                    raw = bytearray(source.raw)
                    struct.pack_into('<I', raw, offset, replacement)
                    path = Path(directory) / 'header-mutated.o'
                    path.write_bytes(raw)
                    self.assertNotEqual(expected, probe.relocation_headers(ELF(path)))
            # Invalid sh_link, malformed size, and entry size are rejected.
            for offset, replacement in ((header + 24, 0), (header + 20, rela['size'] - 1),
                                        (header + 36, 8)):
                with self.subTest(mode=mode, invalid_field=offset), tempfile.TemporaryDirectory() as directory:
                    raw = bytearray(source.raw)
                    struct.pack_into('<I', raw, offset, replacement)
                    path = Path(directory) / 'invalid.o'
                    path.write_bytes(raw)
                    with self.assertRaises(ValueError):
                        probe.relocation_headers(ELF(path))

    def test_actual_symbol_value_mutation(self):
        for mode in ('c', 'cpp'):
            source = ELF(BASELINE / ('NOT-FLASHABLE-unplaced-' + mode + '.o'))
            expected = probe.relocation_projection(source)
            rela = next(s for s in source.sections if s['type'] == 4 and s['size'] >= 12
                        and struct.unpack_from('<I', source.raw, s['offset'] + 4)[0] >> 8)
            symbol_index = struct.unpack_from('<I', source.raw, rela['offset'] + 4)[0] >> 8
            symtab = source.sections[rela['link']]
            raw = bytearray(source.raw)
            raw[symtab['offset'] + symbol_index * 16 + 4] ^= 1  # st_value
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / 'symbol-mutated.o'
                path.write_bytes(raw)
                self.assertNotEqual(expected, probe.relocation_projection(ELF(path)))


if __name__ == '__main__':
    unittest.main()
