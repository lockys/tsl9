import copy
import json
from pathlib import Path
import unittest
import probe

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = probe.load()

    def test_real_gap_length_and_address(self):
        raw = self.b[probe.GAPS]
        original = probe.gaps(raw)
        changed = raw.replace(b'tsl9_opaque_gap_00008446[2]', b'tsl9_opaque_gap_00008446[3]', 1)
        self.assertNotEqual(raw, changed)
        with self.assertRaisesRegex(ValueError, r'^gap length: tsl9_opaque_gap_00008446$'): probe.gaps(changed)
        moved = raw.replace(b'tsl9_opaque_gap_00008446[2]', b'tsl9_opaque_gap_00008447[2]', 1)
        updated = probe.gaps(moved)
        self.assertEqual(updated[0]['start'], original[0]['start'] + 1)
        self.assertEqual(updated[1:], original[1:])

    def test_real_payload_mutations(self):
        raw = self.b[probe.PAYLOAD]; image = self.b[probe.IMAGE]
        data = json.loads(raw)
        self.assertEqual(len(probe.ranges(raw, image)), 2)
        for field in ('end', 'start'):
            mutated = copy.deepcopy(data); mutated['ranges'][0][field] += 1
            with self.subTest(field=field):
                with self.assertRaisesRegex(ValueError, r'^payload length/range$'):
                    probe.ranges(json.dumps(mutated).encode(), image)

        mutated = copy.deepcopy(data)
        shifted = mutated['ranges'][0]
        shifted['start'] += 1; shifted['end'] += 1
        payload = bytes.fromhex(shifted['hex'])
        self.assertGreaterEqual(shifted['start'], 0x8000)
        self.assertLessEqual(shifted['end'] - 0x8000, len(image))
        self.assertEqual(len(payload), shifted['end'] - shifted['start'])
        self.assertEqual(probe.sha(payload), shifted['sha256'])
        self.assertNotEqual(payload, image[shifted['start'] - 0x8000:shifted['end'] - 0x8000])
        with self.assertRaisesRegex(ValueError, r'^payload reference mismatch$'):
            probe.ranges(json.dumps(mutated).encode(), image)

        mutated = copy.deepcopy(data); mutated['ranges'][1]['hex'] = '00000000'
        mutated['ranges'][1]['sha256'] = probe.sha(bytes.fromhex('00000000'))
        with self.assertRaisesRegex(ValueError, r'^payload reference mismatch$'):
            probe.ranges(json.dumps(mutated).encode(), image)

    def test_lexical_real_bytes(self):
        raw = self.b['src/native/receive/ota_ad_1417a.inc']
        before = probe.asm(raw)
        self.assertTrue(before)
        extra = b'\n/* __asm__("x") */\nconst char *s = "asm(foo)";\n'
        self.assertEqual(probe.asm(raw + extra), before)
        self.assertEqual(len(probe.asm(raw + b'\n__asm__("x");\n')), len(before) + 1)

    def test_stored_inventory(self):
        stored = json.loads(Path(__file__).with_name('result.json').read_text(encoding='utf-8'))
        fresh = probe.inventory(self.b)
        self.assertIs(fresh['passed'], False)
        self.assertEqual(fresh, stored, 'result.json is stale; review the inventory rather than rewriting it')

if __name__ == '__main__': unittest.main()
