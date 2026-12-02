"""Offline adversarial tests on the pinned object; split fixture is synthetic, not a build."""
import importlib.util
import json
from pathlib import Path
import struct
import subprocess
import sys
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
spec = importlib.util.spec_from_file_location('observe', HERE / 'observe.py')
observe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(observe)
OBJECT = ROOT / 'experiments/tsl9-feature-state-records/build/native-v1/c/unit.o'


class RealObjectTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        receipt_bytes = observe.RECEIPT.read_bytes()
        if observe.digest(receipt_bytes) != '60ad17d54a1a916c82c3a8145d29eb79363db703709a350b4d4178b5757efc26':
            raise ValueError('receipt hash mismatch')
        receipt = json.loads(receipt_bytes)
        cls.original = OBJECT.read_bytes()
        if observe.digest(cls.original) != receipt['modes']['c']['artifacts']['unit.o']['sha256']:
            raise ValueError('historical object hash mismatch')
        f = struct.unpack_from('<16sHHIIIIIHHHHHH', cls.original)
        cls.shoff, cls.count, cls.ni = f[6], f[12], f[13]
        cls.hs = [struct.unpack_from('<10I', cls.original, cls.shoff + 40*i) for i in range(cls.count)]
        cls.si = next(i for i, h in enumerate(cls.hs) if h[1] == 2)
        cls.sym = cls.hs[cls.si]
        cls.entries, _ = observe.symbols(cls.original)
        cls.mapping = next(i for i, s in enumerate(cls.entries) if s[0] == '$x.13')
        cls.target = next(i for i, s in enumerate(cls.entries) if s[0] == observe.SYMBOL)
        cls.other_mapping = next(i for i, s in enumerate(cls.entries) if s[0] == '$x.0')
        cls.ordinary = next(i for i, s in enumerate(cls.entries) if s[1] == 1 and s[0] != observe.SYMBOL)
        # Delete one local mapping, adjust relocation indices and make target undefined.
        b = bytearray(cls.original)
        h = cls.sym
        table = bytes(b[h[4]:h[4]+h[5]])
        table = bytearray(table[:cls.mapping*16] + table[(cls.mapping+1)*16:])
        p = (cls.target - 1) * 16
        struct.pack_into('<IIBBH', table, p+4, 0, 0, 0x10, 0, 0)
        start = len(b)
        b.extend(table)
        struct.pack_into('<II', b, cls.shoff + cls.si*40 + 16, start, len(table))
        struct.pack_into('<I', b, cls.shoff + cls.si*40 + 28, h[7]-1)
        for rh in cls.hs:
            if rh[1] in (4, 9):
                for pos in range(rh[4], rh[4]+rh[5], rh[9]):
                    info = struct.unpack_from('<I', b, pos+4)[0]
                    if info >> 8 > cls.mapping:
                        struct.pack_into('<I', b, pos+4, info-256)
        cls.file = 'feature_state_records.v1.c'
        cls.split_file = 'split.c'
        files = [i for i, s in enumerate(cls.entries) if s[2] == 4]
        if len(files) != 1 or cls.entries[files[0]][0] != cls.file:
            raise ValueError('unexpected original FILE symbol')
        strings = cls.hs[h[6]]
        string_table = bytes(b[strings[4]:strings[4]+strings[5]])
        string_start = len(b)
        b.extend(string_table + cls.split_file.encode('ascii') + b'\0')
        struct.pack_into('<II', b, cls.shoff + h[6]*40 + 16, string_start, len(string_table) + len(cls.split_file) + 1)
        struct.pack_into('<I', b, start + files[0]*16, len(string_table))
        cls.split = bytes(b)
        cls.split_symoff = start

    def reason(self, reason, fn, *args):
        with self.assertRaises(ValueError) as cm:
            fn(*args)
        self.assertEqual(str(cm.exception), reason)

    def test_baseline(self):
        entries, refs = observe.symbols(self.original)
        self.assertEqual(len(entries), 255)
        self.assertEqual(refs, [('.text.tsl9_feature_external_10944', 8, 23, 0), ('.text.tsl9_feature_state_records_block_10bde', 6, 23, 0)])
        self.assertEqual([s[:8] for s in entries if s[0] == observe.SYMBOL], [(observe.SYMBOL, 1, 2, 0, observe.TARGET, 0, 12, 0)])
        self.assertEqual([s[0] for s in entries if s[4] == observe.TARGET], ['$x.13', observe.SYMBOL])
        self.assertEqual([s[0] for s in entries if s[2] == 4], [self.file])
        self.assertEqual([s[0] for s in observe.symbols(self.split)[0] if s[2] == 4], [self.split_file])
        self.assertTrue(observe.compare_symbols(self.original, self.split, self.file, self.split_file)['equal'])
        self.assertEqual(observe.target_symbols(self.original, self.split)['split_references'], refs)

    def test_bounds(self):
        for data, reason in [(self.original[:51], 'invalid ELF identification'), (self.original[:self.shoff+39], 'section table out of bounds')]:
            with self.subTest(reason=reason):
                self.reason(reason, observe.symbols, data)
        for field, val, reason in [(16, len(self.original), 'section data out of bounds'), (24, self.count, 'invalid symtab'), (36, 15, 'invalid symtab')]:
            b = bytearray(self.original)
            struct.pack_into('<I', b, self.shoff + self.si*40 + field, val)
            self.reason(reason, observe.symbols, b)
        b = bytearray(self.original)
        struct.pack_into('<I', b, self.sym[4] + self.target*16, 0xffffffff)
        self.reason('symbol string out of bounds', observe.symbols, b)
        rh = next(h for h in self.hs if h[1] == 4 and h[5])
        b = bytearray(self.original)
        struct.pack_into('<I', b, rh[4]+4, 0xffffff00)
        self.reason('relocation symbol out of bounds', observe.symbols, b)
        b = bytearray(self.original)
        struct.pack_into('<H', b, self.sym[4] + self.target*16 + 14, self.count)
        self.reason('invalid symbol section', observe.symbols, b)
        ri = self.hs.index(rh)
        b = bytearray(self.original)
        struct.pack_into('<I', b, self.shoff + ri*40 + 24, self.count)
        self.reason('invalid relocation table', observe.symbols, b)
        b = bytearray(self.original)
        struct.pack_into('<I', b, self.shoff + ri*40 + 16, len(b))
        self.reason('section data out of bounds', observe.symbols, b)

    def test_referenced_nonallocated_section_names(self):
        index = self.si  # referenced by relocation sections
        self.assertFalse(self.hs[index][2] & 2)
        for collision in ('duplicate', 'UND', 'ABS', 'COMMON', 'valid_unique_section'):
            b = bytearray(self.original)
            if collision == 'duplicate':
                nameoff = self.hs[self.ni][0]
                reason = 'duplicate or empty section name'
            else:
                shstr = self.hs[self.ni]
                encoded = collision.encode('ascii') + b'\0'
                table = bytes(b[shstr[4]:shstr[4]+shstr[5]]) + encoded
                nameoff = len(table)-len(encoded)
                start = len(b)
                b.extend(table)
                struct.pack_into('<II', b, self.shoff+self.ni*40+16, start, len(table))
                reason = 'section name collides with special index'
            struct.pack_into('<I', b, self.shoff+index*40, nameoff)
            if collision == 'valid_unique_section':
                observe.symbols(b)
            else:
                self.reason(reason, observe.symbols, b)

    def test_target_guards(self):
        b = bytearray(self.original)
        b[self.sym[4]+self.target*16+13] = 0x80
        self.reason('original target symbol mismatch', observe.target_symbols, b, self.split)
        # Repoint an existing named NOTYPE local to the target address.
        b = bytearray(self.original)
        p = self.sym[4]+self.other_mapping*16
        struct.pack_into('<H', b, p+14, self.entries[self.target][8])
        self.reason('target alias detected', observe.target_symbols, b, self.split)
        # Duplicate the exact target bookkeeping entry using an existing local slot.
        b = bytearray(self.original)
        p = self.sym[4]+self.other_mapping*16
        q = self.sym[4]+self.mapping*16
        b[p:p+16] = b[q:q+16]
        self.reason('target bookkeeping mismatch', observe.target_symbols, b, self.split)

    def test_normalized_mutations(self):
        for kind in ('address', 'name', 'type', 'binding'):
            b = bytearray(self.split)
            i = self.other_mapping if kind != 'binding' else self.ordinary-1
            p = self.split_symoff + i*16
            if kind == 'address':
                struct.pack_into('<I', b, p+4, 1)
            elif kind == 'name':
                strings = self.hs[self.sym[6]]
                string_pos, string_size = struct.unpack_from('<II', b, self.shoff+self.sym[6]*40+16)
                table = bytes(b[string_pos:string_pos+string_size])
                start = len(b)
                b.extend(table + b'$d.0\0')
                struct.pack_into('<II', b, self.shoff+self.sym[6]*40+16, start, len(table)+5)
                struct.pack_into('<I', b, p, len(table))
            elif kind == 'type':
                b[p+12] = 1
            else:
                b[p+12] = (2 << 4) | (b[p+12] & 15)
            result = observe.compare_symbols(self.original, b, self.file, self.split_file)
            with self.subTest(kind=kind):
                self.assertFalse(result['equal'])
                self.assertEqual([sum(x['count'] for x in result[k]) for k in ('normalized_original_only', 'normalized_split_only')], [1, 1])
                self.assertEqual(result['actual_file_counts'], [1, 1])
                old = self.entries[self.other_mapping if kind != 'binding' else self.ordinary]
                tag = 'mapping' if kind != 'binding' else 'exact'
                name = '$x' if kind != 'binding' else old[0]
                row = [tag, name, *old[1:8]]
                changed = row.copy()
                if kind == 'address':
                    changed[6] = 1
                elif kind == 'name':
                    changed[1] = '$d'
                elif kind == 'type':
                    changed[0:2] = ['exact', '$x.0']
                    changed[3] = 1
                else:
                    changed[2] = 2
                self.assertEqual(result['normalized_original_only'], [{'fields': row, 'count': 1}])
                self.assertEqual(result['normalized_split_only'], [{'fields': changed, 'count': 1}])

    def test_helper_mutations_and_file_names(self):
        results = observe.symbol_mutations(self.original, self.split, self.file, self.split_file)
        mapping = next(s for s in observe.symbols(self.split)[0] if s[4] not in ('UND', 'ABS', 'COMMON', observe.TARGET) and s[0].startswith('$x.'))
        ordinary = next(s for s in observe.symbols(self.split)[0] if s[0] and s[0] != observe.SYMBOL and s[1] == 1 and s[2] != 4)
        file_row = next(s for s in observe.symbols(self.split)[0] if s[2] == 4)
        m = ['mapping', '$x', *mapping[1:8]]
        address = m.copy()
        address[6] += 1
        named = m.copy()
        named[1] = '$d'
        exact = ['exact', *ordinary[:8]]
        binding = exact.copy()
        binding[2] = 2
        actual_file = ['actual-input', '', *file_row[1:8]]
        expected = {'mapping_address': ([m], [address]), 'mapping_x_to_d': ([m], [named]),
                    'extra_file': ([], [actual_file]), 'ordinary_binding': ([exact], [binding])}
        self.assertEqual(set(results), set(expected))
        for kind, (old, new) in expected.items():
            with self.subTest(kind=kind):
                self.assertFalse(results[kind]['equal'])
                self.assertEqual(results[kind]['normalized_original_only'], [{'fields': row, 'count': 1} for row in old])
                self.assertEqual(results[kind]['normalized_split_only'], [{'fields': row, 'count': 1} for row in new])
                self.assertEqual(results[kind]['actual_file_counts'], [1, 2 if kind == 'extra_file' else 1])
        wrong = observe.compare_symbols(self.original, self.split, self.file, 'wrong.c')
        self.assertFalse(wrong['equal'])
        self.assertEqual(wrong['actual_file_counts'], [1, 0])
        self.assertEqual(wrong['normalized_original_only'], [{'fields': actual_file, 'count': 1}])
        self.assertEqual(wrong['normalized_split_only'], [{'fields': ['exact', *file_row[:8]], 'count': 1}])

    def test_cli_disabled(self):
        for flags in ([], ['-O']):
            with self.subTest(flags=flags):
                p = subprocess.run([sys.executable, *flags, str(HERE / 'observe.py')], capture_output=True, text=True, check=False)
                self.assertEqual(p.returncode, 1)
                self.assertEqual(json.loads(p.stdout), {'passed': False, 'split_compile_succeeded': False, 'non_target_alloc_match': False, 'symbol_check': False, 'modes': {}, 'error': 'unsafe observation disabled: required mutation validation incomplete'})


if __name__ == '__main__':
    unittest.main()
