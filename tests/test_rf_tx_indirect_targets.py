import copy
import json
import runpy
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / 'experiments/tsl9-original-RF-tx-path'
M = runpy.run_path(str(DIR / 'indirect-targets.py'))


class IndirectTargets(unittest.TestCase):
    def test_encodings_and_false_negatives(self):
        decode = M['indirect']
        for raw, expected in [('8297', ('call', 15, 0)), ('0283', ('jump', 6, 0)),
                              ('8280', ('return', 1, 0)), ('67800000', ('return', 1, 0)),
                              ('e7800700', ('call', 15, 0)), ('67830700', ('jump', 15, 0))]:
            self.assertEqual(decode(bytes.fromhex(raw)), expected)
        for raw in ['0290', '0280', '13000000', '73900000', '67801000']:
            self.assertNotEqual(decode(bytes.fromhex(raw)), ('return', 1, 0))
        for raw in ['0290', '0280', '13000000', '73900000']:
            self.assertIsNone(decode(bytes.fromhex(raw)))

    def test_real_listing_exhaustive_and_unexpected_transfer_rejected(self):
        refs = json.loads((DIR / 'evidence-v1.json').read_text(encoding='utf-8'))['APP']['references']
        rows = M['inventory'](refs)
        self.assertEqual(len([r for r in rows if r['kind'] == 'call']), 9)
        self.assertEqual(len([r for r in rows if r['kind'] == 'jump']), 2)
        self.assertEqual(len([r for r in rows if r['kind'] == 'return']), 4)
        changed = copy.deepcopy(refs)
        changed[0]['operations'][0]['bytes'] = '8297'
        with self.assertRaisesRegex(ValueError, 'unaccounted'):
            M['inventory'](changed)
        changed = copy.deepcopy(refs)
        next(o for o in changed[0]['operations'] if o['addr'] == 0x175ae)['bytes'] = '0100'
        with self.assertRaisesRegex(ValueError, 'missing expected'):
            M['inventory'](changed)


if __name__ == '__main__':
    unittest.main()
