import json
import unittest
import inventory


class LoaderTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(inventory.load_jsonl(b'["clang", "-c"]\r\n'), [['clang', '-c']])

    def test_invalid(self):
        for raw in (b'', b'[]', b'[]\n', b'["x"]\n\n', b'["x"] garbage\n',
                    b'["x", NaN]\n', b'["x", {"a":1,"a":2}]\n',
                    b'["x", 1]\n', b'["x", "\\u0000"]\n', b'\xff\n'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                inventory.load_jsonl(raw)

    def test_duplicate_manifest_key(self):
        with self.assertRaisesRegex(ValueError, 'duplicate JSON key'):
            inventory.strict_json(b'{"a": 1, "a": 2}')


class RecordTests(unittest.TestCase):
    def test_real_record_mutations(self):
        manifest = inventory.strict_json(inventory.pinned(inventory.ROOT / list(inventory.PINS)[2], inventory.PINS[list(inventory.PINS)[2]]))
        for name in list(inventory.PINS)[:2]:
            raw = inventory.pinned(inventory.ROOT / name, inventory.PINS[name])
            result = inventory.analyze(raw, manifest)
            self.assertEqual(result['counts']['c']['unique_outputs'], 149)
            original = inventory.load_jsonl(raw)
            for mutation, error in [('missing-c', 'exactly one -c'), ('duplicate-c', 'exactly one -c'),
                                    ('missing-o', 'exactly one trailing -o'), ('duplicate-o', 'exactly one trailing -o'),
                                    ('source', 'wrong source'), ('language', 'wrong output or language'),
                                    ('duplicate', 'duplicate compile output'), ('missing-record', 'record count')]:
                records = [r[:] for r in original]
                r = records[2]
                if mutation == 'missing-c': r.remove('-c')
                elif mutation == 'duplicate-c': r.append('-c')
                elif mutation == 'missing-o': r.remove('-o')
                elif mutation == 'duplicate-o': r.insert(-2, '-o')
                elif mutation == 'source': r[-3] = r[-3].replace('interrupt_registers.c', 'wrong.c')
                elif mutation == 'language': r[r.index('-x') + 1] = 'c++'
                elif mutation == 'duplicate': records[4] = r[:]
                else: records.pop()
                mutated = b''.join((json.dumps(row) + '\n').encode() for row in records)
                with self.subTest(run=name, mutation=mutation), self.assertRaisesRegex(ValueError, error):
                    inventory.analyze(mutated, manifest)
            records = [r[:] for r in original]
            records[2][-1] = records[2][-1].replace('irq', 'unknown-unit')
            mutated = b''.join((json.dumps(row) + '\n').encode() for row in records)
            self.assertTrue(any(x['reason'].startswith('unresolved') for x in inventory.analyze(mutated, manifest)['unresolved_differences']))


if __name__ == '__main__':
    unittest.main()
