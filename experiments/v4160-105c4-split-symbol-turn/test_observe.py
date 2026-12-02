import json
import struct
import subprocess
import sys
import unittest
from unittest import mock
import observe


class RealObjects(unittest.TestCase):
    def test_real_objects_and_mutations(self):
        pairs = []
        original = observe.compare_symbols
        def capture(a, b):
            pairs.append((bytes(a), bytes(b)))
            return original(a, b)
        with mock.patch.object(observe, 'compare_symbols', side_effect=capture):
            result = observe.run_split()
        self.assertTrue(result['symbol_check'], result.get('error'))
        self.assertFalse(result['passed'])
        self.assertEqual(len(pairs), 2)
        for a, b in pairs:
            report = original(a, b)
            self.assertFalse(report['non_target_equal'])
            self.assertEqual(len(report['original_references']), 2)
            f = struct.unpack_from('<16sHHIIIIIHHHHHH', a)
            hs = [struct.unpack_from('<10I', a, f[6]+40*i) for i in range(f[12])]
            sym = next(h for h in hs if h[1] == 2)
            names = hs[sym[6]]
            strings = a[names[4]:names[4]+names[5]]
            def name(i):
                n = struct.unpack_from('<I', a, sym[4]+16*i)[0]
                return strings[n:strings.find(b'\0', n)].decode()
            index = next(i for i in range(sym[5]//16) if name(i) == observe.SYMBOL)
            pos = sym[4]+index*16
            target_section = struct.unpack_from('<H', a, pos+14)[0]
            malformed = bytearray(a)
            sym_index = next(i for i, h in enumerate(hs) if h[1] == 2)
            struct.pack_into('<I', malformed, f[6]+40*sym_index+20, sym[5]-1)
            with self.assertRaisesRegex(ValueError, '^invalid symtab$'):
                observe.symbols(malformed)
            for offset, fmt, value, error in [(12, '<B', 0x22, 'original target symbol mismatch'), (14, '<H', 0, 'original target symbol mismatch'), (8, '<I', 13, 'original target symbol mismatch'), (0, '<I', 0, 'original target symbol mismatch')]:
                altered = bytearray(a)
                struct.pack_into(fmt, altered, pos+offset, value)
                with self.assertRaisesRegex(ValueError, '^'+error+'$'):
                    original(altered, b)
            alias = next(i for i in range(sym[7], sym[5]//16) if i != index and name(i) and a[sym[4]+16*i+12] & 15 == 2)
            altered = bytearray(a)
            struct.pack_into('<H', altered, sym[4]+16*alias+14, target_section)
            struct.pack_into('<I', altered, sym[4]+16*alias+4, 0)
            altered[sym[4]+16*alias+12] &= 0xf0  # STT_NOTYPE
            with self.assertRaisesRegex(ValueError, '^target alias detected$'):
                original(altered, b)
            relocs = []
            for h in hs:
                if h[1] in (4, 9):
                    for r in range(h[4], h[4]+h[5], h[9]):
                        if struct.unpack_from('<I', a, r+4)[0] >> 8 == index:
                            relocs.append(r)
            self.assertEqual(len(relocs), 2)
            for r, value in ((relocs[0], 0), (relocs[0], (index << 8) | 24)):
                altered = bytearray(a)
                struct.pack_into('<I', altered, r+4, value)
                with self.assertRaisesRegex(ValueError, '^target references mismatch$'):
                    original(altered, b)
            altered = bytearray(a)
            altered[sym[4]+16*alias+13] ^= 0x80
            raw_report = original(altered, b)
            self.assertTrue(any(s['symbol'][0] == name(alias) and s['symbol'][7] & 0x80 for s in raw_report['raw_original_only']))
            self.assertEqual(raw_report['original_only'], report['original_only'])
            sf = struct.unpack_from('<16sHHIIIIIHHHHHH', b)
            sh = [struct.unpack_from('<10I', b, sf[6]+40*i) for i in range(sf[12])]
            sy = next(h for h in sh if h[1] == 2)
            st = sh[sy[6]]
            strings = b[st[4]:st[4]+st[5]]
            j = next(i for i in range(sy[5]//16) if strings[struct.unpack_from('<I', b, sy[4]+16*i)[0]:].split(b'\0', 1)[0].decode() == observe.SYMBOL)
            altered = bytearray(b)
            struct.pack_into('<H', altered, sy[4]+16*j+14, 1)
            with self.assertRaisesRegex(ValueError, '^split target symbol mismatch$'):
                original(a, altered)

    def test_source_guard(self):
        source = observe.SOURCE.read_bytes()
        split, offset = observe.split_source(source)
        self.assertEqual(split, source[:offset] + observe.DECL + source[offset+len(observe.BLOCK):])
        altered = bytearray(source)
        altered[offset + len(observe.BLOCK)//2] ^= 1
        with self.assertRaisesRegex(ValueError, '^exact raw block mismatch$'):
            observe.split_source(bytes(altered))
        altered = bytearray(source)
        altered[offset-1] ^= 1
        changed, changed_offset = observe.split_source(bytes(altered))
        self.assertEqual(changed_offset, offset)
        self.assertEqual(changed, bytes(altered[:offset]) + observe.DECL + bytes(altered[offset+len(observe.BLOCK):]))
        read = observe.Path.read_bytes
        def changed_source(path):
            return bytes(altered) if path == observe.SOURCE else read(path)
        with mock.patch.object(observe.Path, 'read_bytes', changed_source):
            result = observe.run_split()
        self.assertEqual(result['error'], 'pinned input mismatch')
        self.assertFalse(result['split_compile_succeeded'])

    def test_posthash_failure_clears_success(self):
        read = observe.Path.read_bytes
        compare = observe.compare_symbols
        calls = []
        def capture(a, b):
            result = compare(a, b)
            calls.append(1)
            return result
        def changed(path):
            data = read(path)
            return data + b'changed' if len(calls) == 2 and path == observe.SOURCE else data
        with mock.patch.object(observe, 'compare_symbols', side_effect=capture), mock.patch.object(observe.Path, 'read_bytes', changed):
            result = observe.run_split()
        self.assertEqual(result['error'], 'input changed during observation')
        for key in ('passed', 'split_compile_succeeded', 'symbol_check', 'non_target_alloc_match'):
            self.assertFalse(result[key])
        self.assertEqual(result['modes'], {})
        self.assertNotIn('replacement', result)

    def test_cli(self):
        for flags in ([], ['-O']):
            p = subprocess.run([sys.executable, *flags, observe.__file__], capture_output=True, text=True, timeout=180)
            record = json.loads(p.stdout)
            self.assertEqual(p.returncode, 1)
            self.assertFalse(record['passed'])
            self.assertTrue(record['symbol_check'], record.get('error'))
            self.assertTrue(record['non_target_alloc_match'])


if __name__ == '__main__':
    unittest.main()
