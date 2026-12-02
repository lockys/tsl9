import struct
import unittest
from pathlib import Path
from unittest.mock import patch

import observe


class RawSymtabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        captured = []
        read = Path.read_bytes
        def capture(path):
            data = read(path)
            if path.name == 'c-original.o':
                captured.append(data)
            return data
        with patch.object(Path, 'read_bytes', capture):
            result = observe.run_split()
        if not result['split_compile_succeeded'] or len(captured) != 1:
            raise AssertionError('fresh C ELF capture failed: ' + result.get('error', 'unexpected capture count'))
        cls.data = captured[0]
        cls.parsed = observe.parse(cls.data, 'def')

    def record(self, symbol):
        return {k: list(symbol[k]) if k == 'kind' else symbol[k] for k in
                ('name', 'st_name', 'st_value', 'st_size', 'st_info', 'st_other', 'st_shndx', 'kind')}

    def differences(self, mutated, original_only, split_only):
        result = observe.raw_symtab_observation(self.data, bytes(mutated))
        self.assertEqual(result['original_only'], original_only)
        self.assertEqual(result['split_only'], split_only)
        return result

    def test_inventory_and_other_high_bits(self):
        entries = observe.raw_symtab_observation(self.data, self.data)['original']
        self.assertEqual(len(entries), len(self.parsed['symbols']))
        self.assertFalse(observe.raw_symtab_observation(self.data, self.data)['original_only'])
        symbol = next(s for s in self.parsed['symbols'] if s['name'] and s['name'] != observe.SYMBOL)
        data = bytearray(self.data)
        data[symbol['entry_offset'] + 13] ^= 0x80
        before = self.record(symbol)
        after = {**before, 'st_other': symbol['st_other'] ^ 0x80}
        self.differences(data, [{'record': before, 'count': 1}],
                         [{'record': after, 'count': 1}])

    def test_duplicate_string_offset(self):
        symbol = next(s for s in self.parsed['symbols'] if s['name'] and s['name'] != observe.SYMBOL)
        sections = self.parsed['sections']
        symtab = next(s for s in sections if s[1] == 2)
        idx = symtab[6]
        st = sections[idx]
        data = bytearray(self.data)
        strings = self.data[st[4]:st[4] + st[5]]
        new_offset = len(strings)
        pos = len(data)
        data.extend(strings + symbol['name'].encode('ascii') + b'\0')
        header = self.parsed['section_offset'] + idx * 40
        struct.pack_into('<II', data, header + 16, pos, len(data) - pos)
        struct.pack_into('<I', data, symbol['entry_offset'], new_offset)
        before = self.record(symbol)
        after = {**before, 'st_name': new_offset}
        self.differences(data, [{'record': before, 'count': 1}],
                         [{'record': after, 'count': 1}])

    def test_alias(self):
        target = self.parsed['target']
        symbol = next(s for s in self.parsed['symbols'] if s['name'] and s['name'] != observe.SYMBOL and s['index'] != target['index'] and s['binding'] != 0)
        symtab_index = next(i for i, s in enumerate(self.parsed['sections']) if s[1] == 2)
        symtab = self.parsed['sections'][symtab_index]
        data = bytearray(self.data)
        pos = len(data)
        data.extend(self.data[symtab[4]:symtab[4] + symtab[5]])
        alias = bytearray(self.data[symbol['entry_offset']:symbol['entry_offset'] + 16])
        struct.pack_into('<I', alias, 4, target['value'])
        struct.pack_into('<H', alias, 14, target['st_shndx'])
        data.extend(alias)
        header = self.parsed['section_offset'] + symtab_index * 40
        struct.pack_into('<II', data, header + 16, pos, symtab[5] + 16)
        expected = {**self.record(symbol), 'st_value': target['value'],
                    'st_shndx': target['st_shndx'], 'kind': list(target['kind'])}
        self.differences(data, [], [{'record': expected, 'count': 1}])

    def test_posthash_failure_suppresses_inventory(self):
        original = Path.read_bytes
        calls = 0
        def changed(path):
            nonlocal calls
            data = original(path)
            if path == observe.SOURCE:
                calls += 1
                if calls > 1:
                    return data + b'changed'
            return data
        with patch.object(Path, 'read_bytes', changed):
            result = observe.run_split()
        self.assertIn('input changed during observation', result['error'])
        self.assertFalse(result['symbol_check'])
        self.assertFalse(result['passed'])
        self.assertEqual(result['modes'], {})

    def test_fail_closed_on_missing_inputs(self):
        with patch.object(observe, 'SOURCE', Path('nonexistent-test-input')):
            result = observe.run_split()
        self.assertFalse(result['passed'])
        self.assertFalse(result['symbol_check'])
        self.assertIn('unapproved', result['unresolved'])
        self.assertFalse(any('raw_symtab' in mode for mode in result['modes'].values()))


if __name__ == '__main__':
    unittest.main()
