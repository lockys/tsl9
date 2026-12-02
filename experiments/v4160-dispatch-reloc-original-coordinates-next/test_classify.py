import copy
import unittest
from classify import classify, project


def fragment():
    return {'start': 0x8a56, 'size': 8, 'section': '.text', 'sha256': 'x'}


def row(kind=17, addend=0):
    return {'owner': '.text', 'offset': 0, 'type': kind, 'addend': addend,
            'symbol': {'name': 'w', 'value': 0, 'size': 0, 'info': 16, 'other': 0, 'index': 0},
            'matches_witness_name': True, 'matches_tx_symbol_name': False, 'witness_address': 0x8a56}


def inventory(rows):
    f = fragment(); f['witness_relocations'] = rows
    return {'status': 'FRESH_OBJECT_INVENTORY_ONLY', 'passed': False,
            'profiles': {'c': {'fragments': [copy.deepcopy(f)]}, 'cpp': {'fragments': [copy.deepcopy(f)]}}}


class Tests(unittest.TestCase):
    def test_negative_and_tx_boundaries(self):
        for add, membership in [(-2, 'outside'), (0, 'inside'), (0x116, 'inside'), (0x118, 'outside')]:
            r = classify(fragment(), row(addend=add), {'w': 0x8a56})
            self.assertEqual(r['tx_membership'], membership)
            self.assertEqual(r['target'], 0x8a56 + add)

    def test_encoding_boundaries(self):
        for kind, lo, hi in [(16, -4096, 4094), (17, -1048576, 1048574), (44, -256, 254), (45, -2048, 2046)]:
            f = fragment(); f['start'] = 0x200000
            for delta, expected in [(lo, 'outside'), (hi, 'outside'), (lo - 2, 'unknown'), (hi + 2, 'unknown'), (1, 'unknown')]:
                r = row(kind, delta); r['witness_address'] = f['start']
                self.assertEqual(classify(f, r, {'w': f['start']})['tx_membership'], expected)

    def test_invalid(self):
        for change in [lambda r: r.update(type=999), lambda r: r.pop('addend'),
                       lambda r: r['symbol'].pop('value'), lambda r: r.update(offset=8),
                       lambda r: r.update(owner='wrong')]:
            r = row(); change(r)
            self.assertEqual(classify(fragment(), r, {'w': 0x8a56})['tx_membership'], 'unknown')
        f = fragment(); f['start'] = 0
        r = row(addend=-2); r['witness_address'] = 0
        self.assertEqual(classify(f, r, {'w': 0})['tx_membership'], 'unknown')
        f['start'] = 0xfffffffe
        self.assertEqual(classify(f, row(), {'w': 0x8a56})['tx_membership'], 'unknown')

    def test_local_section_index_does_not_prove_owner(self):
        # Index 3 could designate a different section; the JSON cannot distinguish it.
        for index in (3, 4):
            r = row(); r.update(matches_witness_name=False, witness_address=None)
            r['symbol'].update(name='.L', info=0, index=index)
            result = classify(fragment(), r, {})
            self.assertEqual(result['tx_membership'], 'unknown')
            self.assertIsNone(result['S'])
            self.assertIn('section mapping', result['reason'])

    def test_witness_mutation(self):
        data = inventory([row()])
        self.assertEqual(project(data)['profiles']['c']['records'][0]['tx_membership'], 'inside')
        data['profiles']['cpp']['fragments'][0]['witness_relocations'][0]['witness_address'] += 2
        result = project(data)
        for mode in ('c', 'cpp'):
            self.assertEqual(result['profiles'][mode]['records'][0]['tx_membership'], 'unknown')

    def test_consistent_tampering_is_not_detected(self):
        data = inventory([row()])
        for profile in data['profiles'].values():
            profile['fragments'][0]['witness_relocations'][0]['witness_address'] = 0x8b6e
        result = project(data)
        for mode in ('c', 'cpp'):
            self.assertEqual(result['profiles'][mode]['records'][0]['tx_membership'], 'outside')
        self.assertTrue(any('coherent tampering' in x for x in result['limitations']))
        self.assertEqual(result['inventory_completeness'], 'unverified')

    def test_empty_and_reduced_lists_are_not_verified(self):
        data = inventory([row(), row(addend=2)])
        for profile in data['profiles'].values():
            profile['fragments'][0]['witness_relocations'].pop()
        result = project(data)
        self.assertEqual(result['inventory_completeness'], 'unverified')
        self.assertEqual(len(result['profiles']['c']['records']), 1)
        for profile in data['profiles'].values():
            profile['fragments'][0]['witness_relocations'].clear()
        result = project(data)
        self.assertEqual(result['inventory_completeness'], 'unverified')
        self.assertEqual(result['profiles']['c']['counts'], {})
        self.assertEqual(result['profiles']['cpp']['counts'], {})


if __name__ == '__main__':
    unittest.main()
