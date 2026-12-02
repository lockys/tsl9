import hashlib
import io
import struct
import unittest
from collections import Counter
from unittest.mock import patch
import probe


def raw_oracle(data):
    """Independent raw table walk; no probe/elf parser or identity helpers."""
    shoff = struct.unpack_from('<I', data, 32)[0]
    count, names_index = struct.unpack_from('<HH', data, 48)
    rows = [struct.unpack_from('<10I', data, shoff + 40*i) for i in range(count)]
    def blob(row):
        return data[row[4]:row[4]+row[5]]
    def text(table, offset):
        return table[offset:table.index(b'\0', offset)].decode('utf8')
    names = blob(rows[names_index])
    sig, = [r for r in rows if r[1] == 0x6fff4c03]
    sym = rows[sig[6]]
    strings = blob(rows[sym[6]])
    symbols = []
    for off in range(sym[4], sym[4]+sym[5], 16):
        name, value, size, info, other, section = struct.unpack_from('<IIIBBH', data, off)
        section_name = text(names, rows[section][0]) if section < count else {0xfff1:'SHN_ABS', 0xfff2:'SHN_COMMON'}[section]
        symbols.append((text(strings, name), value, size, info >> 4, info & 15, other, section_name))
    indices = []
    value = shift = 0
    for byte in blob(sig):
        value += (byte & 127) << shift
        if byte < 128:
            indices.append(value)
            value = shift = 0
        else:
            shift += 7
    if shift:
        raise ValueError('truncated oracle ULEB')
    providers = [i for i, s in enumerate(symbols) if s[0] == probe.NAME]
    if len(providers) != 1:
        raise ValueError('oracle provider inventory')
    return sig[6], indices, symbols, providers[0]


class Tests(unittest.TestCase):
    def raw(self, kind='original'):
        return (probe.SNAP / ('c-'+kind+'.o')).read_bytes()

    def test_independent_snapshot(self):
        result = probe.run()
        for mode in ('c', 'cpp'):
            case = result['cases'][mode]
            sequences = {}
            for kind, count, link in [('original',112,205),('split',111,204),('leaf',0,8)]:
                data = (probe.SNAP / (mode+'-'+kind+'.o')).read_bytes()
                self.assertEqual(hashlib.sha256(data).hexdigest(), probe.PINS[kind])
                actual_link, indices, symbols, provider_index = raw_oracle(data)
                self.assertEqual((actual_link, len(indices)), (link, count))
                self.assertEqual(indices, [e['index'] for e in case['objects'][kind]['addrsig']['entries']])
                self.assertEqual(provider_index, case['objects'][kind]['provider']['index'])
                sequences[kind] = [symbols[i] for i in indices]
                self.assertEqual(sequences[kind], [tuple(e['numeric_symtab_candidate'][k] for k in ('name','value','size','bind','type','other','section')) for e in case['objects'][kind]['addrsig']['entries']])
                self.assertEqual(indices.count(provider_index), 1 if kind == 'original' else 0)
            left, right = sequences['original'], sequences['split'] + sequences['leaf']
            def residual(counter):
                return [{'identity':list(k), 'count':v} for k,v in sorted(counter.items())]
            expected = {'original_only': residual(Counter(left)-Counter(right)),
                        'split_leaf_only': residual(Counter(right)-Counter(left)),
                        'ordered_equal': left == right, 'multiset_equal': Counter(left) == Counter(right)}
            self.assertEqual(case['exact_comparison'], expected)
            self.assertEqual(expected['original_only'], [{'identity':[probe.NAME,0,12,1,2,0,'.text.'+probe.NAME], 'count':1}])
            self.assertEqual(expected['split_leaf_only'], [])
            self.assertFalse(expected['ordered_equal'])
            self.assertFalse(expected['multiset_equal'])

    def test_multiplicity_and_independent_identity_fields(self):
        base = ('name', 1, 2, 1, 2, 0, '.text')
        for i, replacement in enumerate(('other', 3, 4, 2, 1, 1, '.data')):
            changed = base[:i] + (replacement,) + base[i+1:]
            self.assertNotEqual(probe.identity(dict(zip(('name','value','size','bind','type','other','section'), base))),
                                probe.identity(dict(zip(('name','value','size','bind','type','other','section'), changed))))
            self.assertFalse(probe.compare([base], [changed])['multiset_equal'])
        self.assertEqual(probe.compare([base,base],[base])['original_only'],[{'identity':list(base),'count':1}])
        self.assertEqual(probe.compare([base],[base,base])['split_leaf_only'],[{'identity':list(base),'count':1}])
        self.assertFalse(probe.compare([base,('x',)],[('x',),base])['ordered_equal'])

    def test_bad_link_and_uleb(self):
        data=bytearray(self.raw()); obj=probe.decode(data)
        shoff=struct.unpack_from('<I',data,32)[0]; sig=obj['addrsig']['section']
        bad=bytearray(data); struct.pack_into('<I',bad,shoff+40*sig+24,0)
        with self.assertRaises(ValueError): probe.decode(bad)
        bad=bytearray(data); sec=obj['sections'][sig]; bad[sec['offset']+sec['size']-1]=128
        with self.assertRaises(ValueError): probe.decode(bad)
        from elf import uleb
        for raw in (b'\x80',b'\xff\xff\xff\xff\x10',b'\x80'*5,b'\x80\x00'):
            with self.subTest(raw=raw), self.assertRaises(ValueError): uleb(raw)

    def test_synthetic_malformed(self):
        data = self.raw(); obj = probe.decode(data)
        shoff = struct.unpack_from('<I',data,32)[0]
        sig = obj['addrsig']['section']; sym = obj['symtab_index']
        mutations = [(0, b'BAD!'), (32, struct.pack('<I',len(data))),
                     (shoff+40*sig+24, struct.pack('<I',len(obj['sections']))),
                     (shoff+40*sym+36, struct.pack('<I',15)),
                     (shoff+40*sig+16, struct.pack('<I',len(data))),
                     (shoff+40*sym+24, struct.pack('<I',len(obj['sections'])))]
        for offset, value in mutations:
            bad = bytearray(data); bad[offset:offset+len(value)] = value
            with self.subTest(offset=offset, value=value), self.assertRaises((ValueError, UnicodeError)):
                probe.decode(bad)

    def test_hash_missing_and_bounded_read(self):
        with patch('pathlib.Path.open', return_value=io.BytesIO(b'changed')):
            with self.assertRaises(ValueError): probe.load(probe.SNAP/'x', probe.PINS['original'])
        with patch('pathlib.Path.open', side_effect=OSError('missing')):
            with self.assertRaises(OSError): probe.load(probe.SNAP/'x', probe.PINS['original'])
        class Stream(io.BytesIO):
            def read(self, size=-1):
                self.requested = size
                return super().read(size)
        stream = Stream(b'x'*(probe.MAX_INPUT+2))
        with patch('pathlib.Path.open', return_value=stream), patch('probe.sha') as digest:
            with self.assertRaisesRegex(ValueError, 'input too large'): probe.load(probe.SNAP/'x', '')
            digest.assert_not_called()
            self.assertEqual(stream.requested, probe.MAX_INPUT+1)

if __name__ == '__main__': unittest.main()
