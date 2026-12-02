#!/usr/bin/env python3
"""In-memory boundary tests for the independent reader; no toolchain required."""
import copy
import hashlib
import runpy
import struct
import unittest
from unittest.mock import MagicMock, Mock

check = runpy.run_path('experiments/v4160-addrsig-independent-real-input-next/check.py')
controls = runpy.run_path(str(check['CONTROLS']))


def fixture(stream=b'\x80\x01'):
    names = b'\0.shstrtab\0.strtab\0.symtab\0.llvm_addrsig\0'
    raw = bytearray(52)
    raw[:7] = b'\x7fELF\x01\x01\x01'
    struct.pack_into('<HH', raw, 16, 1, 243)
    def append(data):
        offset = len(raw)
        raw.extend(data)
        return offset, len(data)
    names_off, names_len = append(names)
    str_off, str_len = append(b'\0symbol\0')
    symbols = bytearray(130 * 16)
    struct.pack_into('<IIIBBH', symbols, 128 * 16, 1, 7, 4, 18, 0, 0)
    sym_off, sym_len = append(symbols)
    sig_off, sig_len = append(stream)
    shoff = len(raw)
    sections = [(0,)*10,
                (1, 3, 0, 0, names_off, names_len, 0, 0, 1, 0),
                (11, 3, 0, 0, str_off, str_len, 0, 0, 1, 0),
                (19, 2, 0, 0, sym_off, sym_len, 2, 0, 4, 16),
                (27, 0x6fff4c03, 0, 0, sig_off, sig_len, 3, 0, 1, 0)]
    for section in sections:
        raw.extend(struct.pack('<10I', *section))
    struct.pack_into('<I', raw, 32, shoff)
    struct.pack_into('<HHH', raw, 46, 40, len(sections), 1)
    return raw, shoff, sig_off, sym_off


class ReaderTests(unittest.TestCase):
    def inspect(self, raw):
        return check['inspect_inputs'](raw, controls)

    def test_multibyte_and_ledger_match(self):
        raw, _, _, _ = fixture()
        idx, header, stream, entries = self.inspect(raw)
        self.assertEqual(entries[0], {'ordinal': 0, 'offset': 0, 'encoding': '8001',
                         'symbol_index': 128, 'section_index': 0,
                         'identity': ['symbol', '<UND>', 7, 4, 18, 0]})
        item = {'object_sha256': hashlib.sha256(raw).hexdigest(), 'status': 'linked',
                'header': {'index': idx, 'link': header[6]}, 'raw_hex': stream.hex(), 'entries': entries}
        self.assertEqual(check['compare_input'](item, raw, controls), entries)
        for field in ('object_sha256', 'raw_hex', 'entries'):
            bad = copy.deepcopy(item)
            bad[field] = None
            with self.subTest(field=field), self.assertRaises(ValueError):
                check['compare_input'](bad, raw, controls)

    def test_bad_streams(self):
        for stream in (b'\x80', b'\x80\x00', b'\xff\xff\xff\xff\x10',
                       b'\x80\x80\x80\x80\x80\x00', b'\x82\x01'):
            with self.subTest(stream=stream), self.assertRaises(ValueError):
                self.inspect(fixture(stream)[0])

    def test_bad_indices_and_links(self):
        for kind in ('link-zero', 'link-range', 'link-not-symtab', 'sym-str-link', 'owner', 'extended-owner'):
            raw, shoff, _, symoff = fixture()
            if kind == 'link-zero':
                struct.pack_into('<I', raw, shoff + 4*40 + 24, 0)
            elif kind == 'link-range':
                struct.pack_into('<I', raw, shoff + 4*40 + 24, 99)
            elif kind == 'link-not-symtab':
                struct.pack_into('<I', raw, shoff + 4*40 + 24, 2)
            elif kind == 'sym-str-link':
                struct.pack_into('<I', raw, shoff + 3*40 + 24, 99)
            else:
                struct.pack_into('<H', raw, symoff + 128*16 + 14, 99 if kind == 'owner' else 0xffff)
            with self.subTest(kind=kind), self.assertRaises((ValueError, IndexError, struct.error)):
                self.inspect(raw)

    def test_metadata_overlap_rejected_before_control_reader(self):
        for target in ('header', 'section-table', 'names', 'symbols'):
            raw, shoff, _, symoff = fixture()
            offsets = {'header': 0, 'section-table': shoff,
                       'names': 52, 'symbols': symoff}
            struct.pack_into('<I', raw, shoff + 4 * 40 + 16, offsets[target])
            spy = dict(controls)
            spy['inspect'] = Mock(side_effect=AssertionError('control reader called'))
            with self.subTest(target=target), self.assertRaises(ValueError):
                self.inspect_with(raw, spy)
            spy['inspect'].assert_not_called()

    def inspect_with(self, raw, reader):
        return check['inspect_inputs'](raw, reader)

    def test_order_and_entry_mismatches(self):
        raw, _, _, _ = fixture(b'\x80\x01\x80\x01')
        idx, header, stream, entries = self.inspect(raw)
        item = {'object_sha256': hashlib.sha256(raw).hexdigest(), 'status': 'linked',
                'header': {'index': idx, 'link': header[6]}, 'raw_hex': stream.hex(), 'entries': entries}
        check['compare_input'](item, raw, controls)
        for kind in ('reordered', 'missing', 'duplicate', 'altered'):
            bad = copy.deepcopy(item)
            rows = bad['entries']
            if kind == 'reordered':
                rows.reverse()
            elif kind == 'missing':
                rows.pop()
            elif kind == 'duplicate':
                rows.append(copy.deepcopy(rows[0]))
            else:
                rows[0]['identity'][0] = 'altered'
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                check['compare_input'](bad, raw, controls)

    def test_capped_read(self):
        stream = MagicMock()
        stream.__enter__.return_value = stream
        stream.__exit__.return_value = False
        path = Mock()
        path.open.return_value = stream
        stream.read.return_value = b'ab'
        self.assertEqual(check['read_capped'](path, 3), b'ab')
        stream.read.assert_called_with(3)
        stream.read.return_value = b'abc'
        with self.assertRaises(ValueError):
            check['read_capped'](path, 3)

    def test_duplicate_sections(self):
        raw, shoff, _, _ = fixture()
        raw.extend(raw[shoff + 4*40:shoff + 5*40])
        struct.pack_into('<H', raw, 48, 6)
        with self.assertRaises(ValueError):
            self.inspect(raw)

    def test_unlinked_raw_and_mismatch(self):
        raw, shoff, _, _ = fixture()
        struct.pack_into('<I', raw, shoff + 4*40 + 24, 0)
        item = {'header': {'index': 4, 'link': 0, 'type': 0x6fff4c03}, 'raw_hex': '8001',
                'status': 'unlinked', 'identity': 'UNRESOLVED'}
        check['compare_unlinked'](item, raw, controls)
        bad = copy.deepcopy(item)
        bad['header']['type'] = 0
        with self.assertRaises(ValueError):
            check['compare_unlinked'](bad, raw, controls)
        for field in ('raw_hex', 'identity', 'status'):
            bad = copy.deepcopy(item)
            bad[field] = 'wrong'
            with self.subTest(field=field), self.assertRaises(ValueError):
                check['compare_unlinked'](bad, raw, controls)
        struct.pack_into('<I', raw, shoff + 4*40 + 24, 3)
        with self.assertRaises(ValueError):
            check['compare_unlinked'](item, raw, controls)


if __name__ == '__main__':
    unittest.main()
