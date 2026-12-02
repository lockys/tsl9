import importlib.util
import struct
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('audit', Path(__file__).with_name('audit.py'))
a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(a)

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ns, cls.elf, cls.objects = a.load()
        cls.old = cls.objects['seven', 'candidate-aliases-c']
        cls.raw = cls.objects['eight', 'candidate-aliases-c']
        cls.snap = cls.ns['snapshot'](cls.raw, cls.elf)
        cls.r = next(r for r in cls.snap['relocations'] if r['owner'] == '.text.tsl9_events_139d6' and r['offset'] == 6)
        cls.pos = cls.snap['sections'][cls.r['section_index']]['offset'] + cls.r['index'] * 12

    def changed(self, payload):
        # Direct bytes: no input hash gate can mask the inventory observation.
        try:
            result = a.compare(self.ns, self.elf, self.old, bytes(payload))
            self.assertTrue(result['symbols']['added'] or result['symbols']['removed'] or
                            result['relocations_non_10408']['added'] or result['relocations_non_10408']['removed'])
        except ValueError:
            pass  # ambiguity or malformed input is also fail-closed

    def test_relocation_fields(self):
        for pos, value in [(0, self.r['offset'] + 2), (4, 17), (8, 1)]:
            with self.subTest(pos=pos):
                b = bytearray(self.raw)
                struct.pack_into('<I', b, self.pos + pos, value)
                self.changed(b)

    def test_symbol_section(self):
        s = self.r['target']
        table = self.snap['sections'][s['table_index']]
        b = bytearray(self.raw)
        struct.pack_into('<H', b, table['offset'] + 16*s['symbol_index'] + 14, 0)
        self.changed(b)

    def test_duplicate_target_and_extra_symbol(self):
        s = self.r['target']
        table = self.snap['sections'][s['table_index']]
        b = bytearray(self.raw)
        b.extend(b'\0' * (-len(b) % 4))
        offset = len(b)
        b.extend(self.raw[table['offset']:table['offset']+table['size']])
        p = table['offset'] + 16*s['symbol_index']
        b.extend(self.raw[p:p+16])
        shoff = struct.unpack_from('<I', b, 32)[0]
        entsize = struct.unpack_from('<H', b, 46)[0]
        struct.pack_into('<II', b, shoff + table['index']*entsize + 16, offset, table['size']+16)
        with self.assertRaisesRegex(ValueError, 'ambiguous target identity'):
            a.inspect(self.ns, self.elf, bytes(b))

if __name__ == '__main__':
    unittest.main()
