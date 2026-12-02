import copy
import unittest
import diagnose as d


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ns, cls.data, cls.elf = d.load()
        cls.base = d.snapshot(cls.ns, cls.elf, cls.data['seven-unplaced-c'])

    def test_input_pin(self):
        raw = bytearray(self.data['seven-unplaced-c'])
        raw[-1] ^= 1
        with self.assertRaisesRegex(ValueError, 'input identity mismatch'):
            self.ns['verify_identity']('seven-unplaced-c', bytes(raw))

    def test_real_section_byte_mutation(self):
        raw = self.data['seven-unplaced-c']
        e = self.elf(self.ns['MemoryFile'](raw))
        s = next(s for s in e.sections if s['flags'] & 2 and s['type'] != 8 and s['size'] and s['name'] != d.NEW_LEAF)
        raw = bytearray(raw)
        raw[s['offset']] ^= 1
        changed = d.snapshot(self.ns, self.elf, bytes(raw))
        delta = self.ns['delta'](self.base['sections'], changed['sections'])
        self.assertEqual([r['record']['name'] for r in delta['six_only']], [s['name']])
        self.assertEqual([r['record']['name'] for r in delta['seven_only']], [s['name']])

    def test_record_mutations_are_reported(self):
        for field in ('offset', 'owner', 'symbol'):
            with self.subTest(field=field):
                changed = copy.deepcopy(self.base)
                r = next(r for r in changed['relocations'] if r['owner'] != d.NEW_LEAF and r['symbol']['name'])
                if field == 'offset': r['offset'] += 1
                elif field == 'owner': r['owner'] += '_mutation'
                else: r['symbol']['name'] += '_mutation'
                diff = self.ns['delta'](self.base['relocations'], changed['relocations'])
                self.assertEqual((len(diff['six_only']), len(diff['seven_only'])), (1, 1))
                self.assertEqual(diff['seven_only'][0]['record'], r)

    def test_four_pairs_alloc(self):
        for name in ('unplaced-c', 'unplaced-cpp', 'aliases-c', 'aliases-cpp'):
            a = d.snapshot(self.ns, self.elf, self.data['six-'+name])
            b = d.snapshot(self.ns, self.elf, self.data['seven-'+name])
            result = d.compare(self.ns, a, b)
            self.assertTrue(result['alloc_except_leaf']['equal'])
            self.assertFalse(result['symbols']['equal'])
            self.assertFalse(result['relocations']['equal'])


if __name__ == '__main__':
    unittest.main()
