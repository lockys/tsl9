import collections
import contextlib
import hashlib
import io
import json
import pathlib
import stat
import struct
import tempfile
import unittest
from unittest.mock import patch
import inventory as inv


def fixture():
    names = b'\0' + inv.TARGET.encode() + b'\0.str\0.sym\0.rela\0'
    strings = b'\0x\0'
    syms = (bytes(16) + struct.pack('<IIIBBH', 0, 0, 0, 0x10, 7, 0xfff1)
            + struct.pack('<IIIBBH', 1, 0, 0, 0x12, 2, 1))
    relas = struct.pack('<IIi', 0, 3, 0) + struct.pack('<IIi', 1, (2 << 8) | 9, 0)
    chunks = [b'', b'1234', names, strings, syms, relas]
    data = bytearray(52); offsets = []
    for i, chunk in enumerate(chunks):
        if i in (4, 5): data.extend(bytes(-len(data) % 4))
        offsets.append(len(data)); data.extend(chunk)
    data.extend(bytes(-len(data) % 4)); shoff = len(data)
    name_str = names.index(b'.str'); name_sym = names.index(b'.sym'); name_rela = names.index(b'.rela')
    headers = [(0,)*10, (1,1,0,0,offsets[1],4,0,0,1,0),
               (name_str,3,0,0,offsets[2],len(names),0,0,1,0),
               (name_str,3,0,0,offsets[3],len(strings),0,0,1,0),
               (name_sym,2,0,0,offsets[4],len(syms),3,1,4,16),
               (name_rela,4,0,0,offsets[5],len(relas),4,1,4,12)]
    for header in headers: data.extend(struct.pack('<10I', *header))
    struct.pack_into('<16sHHIIIIIHHHHHH', data, 0, b'\x7fELF\x01\x01\x01'+bytes(9), 1,243,1,0,0,shoff,0,52,0,0,40,6,2)
    return data, offsets

def direct_distributions(data):
    """Minimal independent reader for the pinned ELF32 LE subset, not a validator."""
    if data[:7] != b'\x7fELF\x01\x01\x01':
        raise ValueError('not ELF32 LE')
    shoff = struct.unpack_from('<I', data, 32)[0]
    entsize, count = struct.unpack_from('<HH', data, 46)
    if entsize != 40:
        raise ValueError('unexpected section header size')
    sections = [struct.unpack_from('<10I', data, shoff + i * entsize) for i in range(count)]
    values = {k: [] for k in ('section_types', 'symbol_bindings', 'symbol_types',
                              'symbol_other_bytes', 'symbol_special_indexes', 'rela_types')}
    for section in sections:
        kind, offset, size, entry = section[1], section[4], section[5], section[9]
        values['section_types'].append(kind)
        if kind == 2:
            if entry != 16 or size % entry: raise ValueError('unexpected symbol table')
            for pos in range(offset, offset + size, entry):
                _, _, _, info, other, index = struct.unpack_from('<IIIBBH', data, pos)
                values['symbol_bindings'].append(info >> 4)
                values['symbol_types'].append(info & 15)
                values['symbol_other_bytes'].append(other)
                if index == 0 or index >= 0xff00:
                    values['symbol_special_indexes'].append(index)
        elif kind == 4:
            if entry != 12 or size % entry: raise ValueError('unexpected RELA table')
            for pos in range(offset, offset + size, entry):
                _, info, _ = struct.unpack_from('<IIi', data, pos)
                values['rela_types'].append(info & 255)
    return {key: dict(collections.Counter(str(v) for v in items))
            for key, items in values.items()}

FIXED_DISTRIBUTIONS = {
    'original': {
        'section_types': {'0': 1, '1': 115, '2': 1, '3': 1, '4': 86, '1879002115': 1, '1879048195': 1},
        'symbol_bindings': {'0': 132, '1': 123},
        'symbol_types': {'0': 142, '2': 112, '4': 1},
        'symbol_other_bytes': {'0': 255},
        'symbol_special_indexes': {'0': 12, '65521': 1},
        'rela_types': {'16': 14, '17': 20, '23': 16, '24': 16, '44': 35, '45': 14},
    },
    'split': {
        'section_types': {'0': 1, '1': 114, '2': 1, '3': 1, '4': 86, '1879002115': 1, '1879048195': 1},
        'symbol_bindings': {'0': 131, '1': 123},
        'symbol_types': {'0': 142, '2': 111, '4': 1},
        'symbol_other_bytes': {'0': 254},
        'symbol_special_indexes': {'0': 13, '65521': 1},
        'rela_types': {'16': 14, '17': 20, '23': 16, '24': 16, '44': 35, '45': 14},
    },
}


def available_snapshots(directory, pins):
    missing, data = [], {}
    for name, digest in pins.items():
        path = directory / name
        try:
            mode = path.lstat().st_mode
        except FileNotFoundError:
            missing.append(name)
            continue
        if not stat.S_ISREG(mode):
            raise ValueError('snapshot is not a regular file: ' + name)
        data[name] = inv.read_pinned(path, digest)
    return missing, data


SCALARS = {'section_count', 'symbol_table_count', 'rela_section_count',
           'duplicate_section_name_groups', 'provider_section_count', 'symbol_count',
           'null_symbols', 'unnamed_non_null_symbols', 'relocation_count',
           'relocations_to_null_symbol', 'relocations_from_provider_section',
           'relocations_to_provider_section', 'relocations_to_undefined_symbol'}
MAPS = {'section_types', 'duplicate_section_name_multiplicities', 'symbol_bindings',
        'symbol_types', 'symbol_other_bytes', 'symbol_special_indexes', 'rela_types',
        'provider_targets_by_source_type_section_symbol',
        'provider_targets_by_source_type_other_symbol'}

class Tests(unittest.TestCase):
    def schema(self, r):
        self.assertEqual(set(r), SCALARS | MAPS)
        for k in SCALARS:
            self.assertIs(type(r[k]), int); self.assertGreaterEqual(r[k], 0)
        for k in MAPS:
            self.assertIs(type(r[k]), dict)
            for key, value in r[k].items():
                self.assertRegex(key, r'^(0|[1-9][0-9]*)$')
                self.assertIs(type(value), int); self.assertGreater(value, 0)

    @classmethod
    def setUpClass(cls): cls.decoder = inv.load_helper()

    def assert_distributions(self, actual, expected):
        for key, value in expected.items():
            self.assertEqual(actual[key], value, key)

    def test_distribution_mutations_detected(self):
        data, _ = fixture()
        expected = direct_distributions(data)
        actual = inv.inventory(data, self.decoder)
        self.assert_distributions(actual, expected)
        for key in expected:
            with self.subTest(distribution=key):
                mutated = dict(actual)
                mutated[key] = dict(actual[key])
                category = next(iter(mutated[key]))
                mutated[key][category] += 1
                with self.assertRaises(AssertionError):
                    self.assert_distributions(mutated, expected)

    def test_fixed_distribution_mutations_detected(self):
        for variant, expected in FIXED_DISTRIBUTIONS.items():
            for key in expected:
                with self.subTest(variant=variant, distribution=key):
                    mutated = {k: dict(v) for k, v in expected.items()}
                    category = next(iter(mutated[key]))
                    mutated[key][category] += 1
                    with self.assertRaises(AssertionError):
                        self.assert_distributions(mutated, expected)

    def test_missing_does_not_hide_invalid_snapshots(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = pathlib.Path(tmp)
            pins = {'missing': '0' * 64, 'bad': '0' * 64}
            (directory / 'bad').write_bytes(b'corrupt')
            with self.assertRaises(inv.Invalid):
                available_snapshots(directory, pins)
            (directory / 'bad').unlink()
            (directory / 'bad').mkdir()
            with self.assertRaises(ValueError):
                available_snapshots(directory, pins)
            with patch.object(pathlib.Path, 'lstat', side_effect=PermissionError):
                with self.assertRaises(PermissionError):
                    available_snapshots(directory, pins)

    def test_inventory(self):
        data, _ = fixture(); r = json.loads(json.dumps(inv.inventory(data, self.decoder)))
        self.schema(r)
        self.assertEqual((r['symbol_count'], r['null_symbols'], r['unnamed_non_null_symbols']), (3,1,1))
        self.assertEqual(r['symbol_special_indexes'], {'0':1, '65521':1})
        self.assertEqual(r['symbol_bindings'], {'0':1,'1':2})
        self.assertEqual(r['symbol_types'], {'0':2,'2':1})
        self.assertEqual(r['symbol_other_bytes'], {'0':1,'2':1,'7':1})
        self.assertEqual(r['duplicate_section_name_multiplicities'], {'2':1})
        self.assertEqual(r['rela_types'], {'3':1,'9':1})
        self.assertEqual((r['relocations_to_null_symbol'], r['relocations_from_provider_section'], r['relocations_to_provider_section']), (1,2,1))
        self.assertEqual(r['relocations_to_undefined_symbol'], 1)
        self.assertEqual(r['provider_targets_by_source_type_other_symbol'], {'1': 1})
        self.assertEqual(r['provider_targets_by_source_type_section_symbol'], {})

    def test_section_symbol_and_source_type(self):
        data, offsets = fixture()
        data[offsets[4] + 2*16 + 12] = 0x13  # STT_SECTION
        shoff = struct.unpack_from('<I', data, 32)[0]
        struct.pack_into('<I', data, shoff + 40 + 4, 8)  # SHT_NOBITS source
        r = json.loads(json.dumps(inv.inventory(data, self.decoder)))
        self.schema(r)
        self.assertEqual(r['provider_targets_by_source_type_section_symbol'], {'8': 1})
        self.assertEqual(r['provider_targets_by_source_type_other_symbol'], {})

    def test_malformed(self):
        data, offsets = fixture()
        for b in (data[:20], data[:offsets[5]]):
            with self.assertRaises(Exception): inv.inventory(b, self.decoder)
        struct.pack_into('<I', data, offsets[5]+4, 99 << 8)
        with self.assertRaises(Exception): inv.inventory(data, self.decoder)

    def test_unpinned_and_bounded(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp)/'input'; p.write_bytes(b'not the helper')
            with self.assertRaises(inv.Invalid): inv.load_helper(p)
            with self.assertRaises(inv.Invalid): inv.read_pinned(p, '0'*64)
            p.write_bytes(b'x'*(inv.MAX_BYTES+1))
            with self.assertRaises(inv.Invalid): inv.read_pinned(p, hashlib.sha256(p.read_bytes()).hexdigest())

    def test_failure_sanitized_and_no_decode(self):
        err = io.StringIO(); out = io.StringIO()
        with patch.object(inv, 'SNAPSHOTS', pathlib.Path('/private/secret')), patch.object(self.decoder, 'decode') as decode, patch.object(inv, 'load_helper', return_value=self.decoder), contextlib.redirect_stderr(err), contextlib.redirect_stdout(out):
            self.assertEqual(inv.main(), 1); decode.assert_not_called()
        self.assertEqual(out.getvalue(), '')
        self.assertEqual(err.getvalue(), 'ERROR: inventory input or decoding rejected\n')

    def test_actual_snapshots(self):
        expected_pins = {
            'c-original.o': 'a58879219bfd653f73d11e11ddf24feab5ab14929ddc7b83a86534a9069fe62a',
            'cpp-original.o': 'a58879219bfd653f73d11e11ddf24feab5ab14929ddc7b83a86534a9069fe62a',
            'c-split.o': '811fb1f953d6ae54b7d1bc2e589cd1f53988b9031eed1494f71a8ccfa32d7fd5',
            'cpp-split.o': '811fb1f953d6ae54b7d1bc2e589cd1f53988b9031eed1494f71a8ccfa32d7fd5',
        }
        self.assertEqual(inv.PINS, expected_pins)
        missing, snapshots = available_snapshots(inv.SNAPSHOTS, expected_pins)
        if missing: self.skipTest('ignored snapshot files unavailable: ' + ', '.join(missing))
        out = io.StringIO(); err = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            self.assertEqual(inv.main(), 0)
        self.assertEqual(err.getvalue(), '')
        result = json.loads(out.getvalue())
        self.assertEqual(set(result), {'c-original.o', 'c-split.o', 'cpp-original.o', 'cpp-split.o'})
        for name in ('c-original.o', 'c-split.o', 'cpp-original.o', 'cpp-split.o'):
            with self.subTest(snapshot=name):
                r = result[name]; self.schema(r)
                data = snapshots[name]
                original = name.endswith('-original.o')
                fixed = FIXED_DISTRIBUTIONS['original' if original else 'split']
                self.assert_distributions(direct_distributions(data), fixed)
                self.assert_distributions(r, fixed)
                for key, expected in {
                    'section_count': 206 if original else 205, 'symbol_table_count': 1,
                    'symbol_count': 255 if original else 254, 'rela_section_count': 86,
                    'relocation_count': 115, 'null_symbols': 1, 'unnamed_non_null_symbols': 0,
                    'duplicate_section_name_groups': 0, 'relocations_to_null_symbol': 0,
                    'provider_section_count': 1 if original else 0,
                    'relocations_from_provider_section': 0,
                    'relocations_to_provider_section': 2 if original else 0,
                    'relocations_to_undefined_symbol': 19 if original else 21,
                    'duplicate_section_name_multiplicities': {},
                    'provider_targets_by_source_type_section_symbol': {},
                    'provider_targets_by_source_type_other_symbol': {'1': 2} if original else {},
                }.items(): self.assertEqual(r[key], expected, key)
        # The strict schema and fixed labels permit only numeric categories and counters.
        self.assertNotIn(inv.TARGET, out.getvalue())
        self.assertNotIn(str(inv.SNAPSHOTS), out.getvalue())

if __name__ == '__main__': unittest.main()
