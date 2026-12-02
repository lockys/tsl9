import struct
import unittest
from pathlib import Path
from unittest.mock import patch
import observe


class ClassificationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.objects = {}
        read = Path.read_bytes
        def capture(path):
            data = read(path)
            if path.name in ('c-original.o', 'c-split.o', 'cpp-original.o', 'cpp-split.o'):
                cls.objects[path.name] = data
            return data
        with patch.object(Path, 'read_bytes', capture):
            cls.result = observe.run_split()
        if len(cls.objects) != 4:
            raise AssertionError(cls.result.get('error'))

    def assert_inventory(self, result, original, split):
        inventory = observe.raw_symtab_observation(original, split)
        for side in ('original', 'split'):
            rows = [row[side] for group in ('target', 'file', 'mapping', 'other')
                    for row in result['groups'][group]]
            rows += [row['entry'] for row in result['groups']['unclassified'] if row['side'] == side]
            self.assertEqual(len(rows), len({row['index'] for row in rows}))
            self.assertEqual({row['index']: row for row in rows},
                             {row['index']: row for row in inventory[side]})

    def test_accounting(self):
        self.assertFalse(self.result['passed'])
        for mode in ('c', 'cpp'):
            r = self.result['modes'][mode]['symbol_classification']
            self.assertEqual(r['accounted'], [r['counts']['original'], r['counts']['split']])
            self.assert_inventory(r, self.objects[mode + '-original.o'], self.objects[mode + '-split.o'])
            self.assertEqual(len(r['groups']['target']), 1)
            self.assertEqual(len(r['groups']['file']), 1)
            self.assertTrue(r['groups']['mapping'])
            self.assertEqual(len(r['groups']['unclassified']), 1)
            self.assertEqual(r['groups']['unclassified'][0]['entry']['kind'], ('section', observe.TSEC))

    def test_mutations(self):
        for mode in ('c', 'cpp'):
            original = self.objects[mode + '-original.o']
            split = self.objects[mode + '-split.o']
            parsed = observe.parse(split, 'undef')
            mapping = next(s for s in parsed['symbols'] if s['name'].startswith('$x.') and s['kind'][1] != observe.TSEC)
            base = observe.classify_symbols(original, split)
            self.assertEqual(base['section_comparison'][observe.TSEC], ['absent in split'])
            original_index = next(x['original']['index'] for x in base['groups']['mapping'] if x['split']['index'] == mapping['index'])
            for field, offset, xor in [('value', 4, 1), ('kind', 12, 1), ('other', 13, 128)]:
                data = bytearray(split)
                data[mapping['entry_offset'] + offset] ^= xor
                result = observe.classify_symbols(original, bytes(data))
                self.assert_inventory(result, original, bytes(data))
                unmatched = result['groups']['unclassified']
                baseline = observe.classify_symbols(original, split)['groups']['unclassified']
                self.assertEqual({(x['side'], x['entry']['index']) for x in unmatched} - {(x['side'], x['entry']['index']) for x in baseline}, {('original', original_index), ('split', mapping['index'])}, field)
            file = next(s for s in parsed['symbols'] if s['type'] == 4)
            data = bytearray(split)
            struct.pack_into('<I', data, file['entry_offset'], mapping['st_name'])
            r = observe.classify_symbols(original, bytes(data))
            self.assertFalse(r['groups']['file'])
            self.assert_inventory(r, original, bytes(data))
            self.assertEqual({(x['side'], x['entry']['index']) for x in r['groups']['unclassified']} - {(x['side'], x['entry']['index']) for x in base['groups']['unclassified']}, {('original', base['groups']['file'][0]['original']['index']), ('split', file['index'])})
            data = bytearray(split)
            data[mapping['entry_offset'] + 12] = 4
            r = observe.classify_symbols(original, bytes(data))
            self.assertFalse(r['groups']['file'])
            self.assert_inventory(r, original, bytes(data))
            self.assertEqual({(x['side'], x['entry']['index']) for x in r['groups']['unclassified']} - {(x['side'], x['entry']['index']) for x in base['groups']['unclassified']}, {('original', base['groups']['file'][0]['original']['index']), ('split', file['index']), ('original', original_index), ('split', mapping['index'])})
            data = bytearray(split)
            sections = parsed['sections']
            idx = next(i for i, s in enumerate(sections) if s[1] == 2)
            sh = sections[idx]
            pos = len(data)
            data.extend(split[sh[4]:sh[4] + sh[5]])
            data.extend(split[parsed['target']['entry_offset']:parsed['target']['entry_offset'] + 16])
            struct.pack_into('<II', data, parsed['section_offset'] + idx * 40 + 16, pos, sh[5] + 16)
            r = observe.classify_symbols(original, bytes(data))
            self.assertFalse(r['groups']['target'])
            self.assert_inventory(r, original, bytes(data))
            self.assertEqual({(x['side'], x['entry']['index']) for x in r['groups']['unclassified']} - {(x['side'], x['entry']['index']) for x in base['groups']['unclassified']}, {('original', base['groups']['target'][0]['original']['index']), ('split', parsed['target']['index']), ('split', len(parsed['symbols']))})
            # Add an unknown global alias at the removed target section in original.
            original_parsed = observe.parse(original, 'def')
            osec = original_parsed['sections']
            oi = next(i for i, s in enumerate(osec) if s[1] == 2)
            osh = osec[oi]
            global_symbol = next(s for s in original_parsed['symbols'] if s['binding'] == 1 and s['name'] != observe.SYMBOL)
            data = bytearray(original)
            pos = len(data)
            data.extend(original[osh[4]:osh[4] + osh[5]])
            alias = bytearray(original[global_symbol['entry_offset']:global_symbol['entry_offset'] + 16])
            struct.pack_into('<I', alias, 4, 0)
            struct.pack_into('<H', alias, 14, original_parsed['target']['st_shndx'])
            data.extend(alias)
            struct.pack_into('<II', data, original_parsed['section_offset'] + oi * 40 + 16, pos, osh[5] + 16)
            r = observe.classify_symbols(bytes(data), split)
            self.assert_inventory(r, bytes(data), split)
            self.assertEqual({(x['side'], x['entry']['index']) for x in r['groups']['unclassified']} - {(x['side'], x['entry']['index']) for x in base['groups']['unclassified']}, {('original', len(original_parsed['symbols']))})
            data = bytearray(split)
            struct.pack_into('<I', data, parsed['section_offset'] + 2 * 40, sections[1][0])
            with self.assertRaisesRegex(ValueError, '^duplicate or empty section names$'):
                observe.classify_symbols(original, bytes(data))

    def test_mapping_special_indices(self):
        for mode in ('c', 'cpp'):
            original, split = (self.objects[mode + '-' + side + '.o'] for side in ('original', 'split'))
            base = observe.classify_symbols(original, split)
            pair = base['groups']['mapping'][0]
            baseline = {(row['side'], row['entry']['index']): row['reason']
                        for row in base['groups']['unclassified']}
            for shndx in (0, 0xfff1, 0xfff2):
                for sides in (('original',), ('split',), ('original', 'split')):
                    with self.subTest(mode=mode, shndx=shndx, sides=sides):
                        data = {'original': bytearray(original), 'split': bytearray(split)}
                        for side in sides:
                            struct.pack_into('<H', data[side], pair[side]['entry_offset'] + 14, shndx)
                        left, right = bytes(data['original']), bytes(data['split'])
                        result = observe.classify_symbols(left, right)
                        self.assert_inventory(result, left, right)
                        expected = dict(baseline)
                        for side in ('original', 'split'):
                            expected[(side, pair[side]['index'])] = ('mapping symbol has special section index'
                                if side in sides else 'no unique compatible pair')
                        self.assertEqual({(row['side'], row['entry']['index']): row['reason']
                                          for row in result['groups']['unclassified']}, expected)
                        self.assertEqual(result['accounted'], [result['counts']['original'], result['counts']['split']])
                        for group in ('target', 'file', 'mapping', 'other'):
                            for row in result['groups'][group]:
                                for side in ('original', 'split'):
                                    self.assertNotEqual(row[side]['index'], pair[side]['index'])

    def test_section_mutations(self):
        for mode in ('c', 'cpp'):
            original, split = (self.objects[mode + '-' + side + '.o'] for side in ('original', 'split'))
            base = observe.classify_symbols(original, split)
            parsed = observe.parse(split, 'undef')
            pair = next(row for row in base['groups']['other'] if row['split']['kind'][0] == 'section' and
                        parsed['sections'][row['split']['st_shndx']][1] == 1 and
                        parsed['sections'][row['split']['st_shndx']][5] > 0)
            name = pair['split']['kind'][1]
            index = pair['split']['st_shndx']
            section = parsed['sections'][index]
            affected = {(side, row[side]['index']) for group in ('mapping', 'other') for row in base['groups'][group]
                        for side in ('original', 'split') if row[side]['kind'] == ('section', name)}
            baseline = {(x['side'], x['entry']['index']) for x in base['groups']['unclassified']}
            for field in ('flags', 'raw contents'):
                data = bytearray(split)
                if field == 'flags':
                    data[parsed['section_offset'] + index * 40 + 8] ^= 1
                else:
                    data[section[4]] ^= 1
                result = observe.classify_symbols(original, bytes(data))
                self.assert_inventory(result, original, bytes(data))
                self.assertEqual(result['section_comparison'][name], [field])
                changed = [x for x in result['groups']['unclassified'] if (x['side'], x['entry']['index']) not in baseline]
                self.assertEqual({(x['side'], x['entry']['index']) for x in changed}, affected)
                self.assertTrue(all(x['reason'] == 'section differs: ' + field for x in changed))

    def test_posthash(self):
        read = Path.read_bytes
        calls = 0
        def changed(path):
            nonlocal calls
            data = read(path)
            if path == observe.SOURCE:
                calls += 1
                if calls > 1:
                    return data + b'changed'
            return data
        with patch.object(Path, 'read_bytes', changed):
            r = observe.run_split()
        self.assertIn('input changed during observation', r['error'])
        self.assertEqual(r['modes'], {})


if __name__ == '__main__':
    unittest.main()
