import importlib.util
import struct
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('diagnose', Path(__file__).with_name('diagnose.py'))
d = importlib.util.module_from_spec(spec)
spec.loader.exec_module(d)


class InventoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ns, cls.elf, cls.objects = d.load()
        cls.old = cls.objects['seven', 'candidate-aliases-c']
        cls.new = cls.objects['eight', 'candidate-aliases-c']
        cls.snap = cls.ns['snapshot'](cls.new, cls.elf)

    def test_pin_guard(self):
        payload = bytearray(self.new)
        payload[0] ^= 1
        with self.assertRaises(ValueError) as err:
            d.checked(payload, d.PINS['eight']['candidate-aliases-c'], 'input identity mismatch: eight/candidate-aliases-c')
        self.assertEqual(str(err.exception), 'input identity mismatch: eight/candidate-aliases-c')

    def test_nonleaf_bytes_and_flags_visible(self):
        s = next(s for s in self.snap['sections'] if s['name'].startswith('.text.') and s['size'] and '10408' not in s['name'])
        for kind in ('bytes', 'flags'):
            payload = bytearray(self.new)
            if kind == 'bytes':
                payload[s['offset']] ^= 1
            else:
                shoff = struct.unpack_from('<I', payload, 32)[0]
                struct.pack_into('<I', payload, shoff + 40 * s['index'] + 8, s['flags'] ^ 1)
            result = d.inventory(self.ns, self.elf, self.old, bytes(payload))
            self.assertIn(s['name'], [v['name'] for v in result['changed_function_sections']])

    def test_symbol_and_relocation_visible(self):
        symbol = next(s for s in self.snap['symbols'] if s['name'] == 'tsl9_witness_10408')
        table = self.snap['sections'][symbol['table_index']]
        payload = bytearray(self.new)
        struct.pack_into('<I', payload, table['offset'] + symbol['symbol_index'] * 16 + 8, 1)
        result = d.inventory(self.ns, self.elf, self.old, bytes(payload))
        self.assertTrue(any(s[0] == symbol['name'] and s[4] == 1 for s in result['symbol_delta']['added']))
        r = next(r for r in self.snap['relocations'] if r['owner'] != '.text.tsl9_state_leaf_entry_10408' and r['type'] == 17)
        sec = self.snap['sections'][r['section_index']]
        payload = bytearray(self.new)
        struct.pack_into('<i', payload, sec['offset'] + 12 * r['index'] + 8, r['addend'] + 1)
        result = d.inventory(self.ns, self.elf, self.old, bytes(payload))
        self.assertTrue(any(v[0] == r['owner'] and v[1] == r['offset'] and v[3] == r['addend'] + 1 for v in result['relocation_delta']['added']))


if __name__ == '__main__':
    unittest.main()
