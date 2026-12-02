import json
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent


class AuditReceiptTests(unittest.TestCase):
    def test_receipts(self):
        for name in ('run-inventory.json', 'run-optimized.json'):
            with self.subTest(receipt=name):
                data = json.loads((HERE / name).read_text(encoding='utf-8'))
                self.assertEqual(data['status'], 'INCOMPLETE_FAIL_CLOSED')
                self.assertFalse(data['passed'])
                self.assertTrue(data['selected_checks_passed'], data.get('error'))
                self.assertEqual(len(data['commands']), 18)
                self.assertEqual(len(data['progress']), 4)
                for mode in ('c', 'cpp'):
                    cases = [p for p in data['progress'] if p['mode'] == mode]
                    self.assertEqual([p['case'] for p in cases], ['original', 'split'])
                    self.assertEqual(cases[0]['sections'], cases[1]['sections'])
                    self.assertEqual(cases[0]['edges'], cases[1]['edges'])
                    self.assertEqual(sum(len(bytes.fromhex(s['bytes'])) for s in cases[0]['sections']), 122)
                    inventory = cases[0]['edges']['instruction_inventory']
                    ret = next(i for i in inventory if i['pc'] == '0x105ce')
                    self.assertEqual((ret['kind'], ret['destination'], ret['fallthrough']), ('c.jr', 'register x1', None))
                    edges = cases[0]['edges']['boundary_assertions']
                    self.assertEqual(edges[0]['taken'], '0x105e8')
                    self.assertEqual(edges[0]['fallthrough'], '0x105d6')
                    self.assertEqual(edges[1]['taken'], '0x105e4')
                    self.assertEqual(edges[2]['jump'], '0x105e4')
                    negative = next(c for c in data['cases'] if c['mode'] == mode and 'negative_checks' in c)
                    self.assertEqual(negative['negative_checks'], ['missing-leaf undefined', 'wrong-target-address', 'wrong-leaf-constant'])
                    for case in (c for c in data['cases'] if c['mode'] == mode and 'case' in c):
                        self.assertEqual(len(case['symbol_negatives']), 44)
                        self.assertEqual(len(case['elf_negatives']), 3)


if __name__ == '__main__':
    unittest.main(verbosity=2)
