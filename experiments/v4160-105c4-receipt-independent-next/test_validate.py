import copy
import json
import unittest
import validate as v

class ReceiptFixtures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = v.BIN.read_bytes()
        cls.receipts = [json.loads((v.OLD / f).read_text(encoding='utf8')) for f in ('run-inventory.json','run-optimized.json')]

    def test_positive_both_receipts(self):
        for receipt in self.receipts:
            self.assertEqual(len(v.validate(receipt, self.image)), 4)

    def test_negative_receipt_fixtures(self):
        def changed_bytes(r): r['progress'][0]['sections'][0]['bytes'] = '00' + r['progress'][0]['sections'][0]['bytes'][2:]
        def missing(r): r['progress'][0]['sections'].pop()
        def address(r): r['progress'][0]['sections'][0]['address'] = '0x105c6'
        def hash_bad(r): r['input_sha256']['bin'] = '0' * 64
        def command_bad(r): r['commands'][0]['returncode'] = 1
        def missing_status(r): r['commands'][6]['returncode'] = 0
        def tool_bad(r): r['checked_tool_sha256']['clang.exe'] = '0' * 64
        def fake_executable(r): r['commands'][0]['argv'] = ['/fake/clang.exe']
        def missing_flag(r): r['commands'][7]['argv'].remove('-DNEGATIVE')
        def wrong_language(r): r['commands'][9]['argv'][r['commands'][9]['argv'].index('c++')] = 'c'
        def wrong_link_input(r): r['commands'][5]['argv'][-3] = 'other.o'
        def wrong_stderr(r): r['commands'][6]['stderr'] = ''
        def case_symbol(r): r['cases'][0]['sections'][0]['symbol'].update(name='wrong', value='0x0', section_index=0)
        def malformed_symbol(r): r['cases'][0]['sections'][0]['symbol'] = None
        def missing_negative_row(r): r['cases'].pop()
        def empty_elf_negatives(r): r['cases'][0]['elf_negatives'] = []
        def changed_symbol_negative(r): r['cases'][0]['symbol_negatives'][0] = 'wrong'
        def changed_negative_check(r): next(x for x in r['cases'] if 'case' not in x)['negative_checks'][0] = 'passed'
        def changed_relocation(r): next(x for x in r['cases'] if 'case' not in x)['selected_original_and_split_relocations']['owner'][0][1] = 0
        def missing_schema(r): del r['cases'][0]['symbol_negatives']
        def literal_placeholder(r):
            cmd = r['commands'][0]
            cmd['argv'] = [x.replace(cmd['cwd'], '<WORK>') for x in cmd['argv']]
        def both_symbol_indices(r):
            r['progress'][0]['sections'][0]['symbol']['section_index'] = 999999
            r['cases'][0]['sections'][0]['symbol']['section_index'] = 999999
        def boolean_relocation(r):
            next(x for x in r['cases'] if 'case' not in x)['selected_original_and_split_relocations']['owner'][0][4] = False
        for edit in (changed_bytes, missing, address, hash_bad, command_bad, missing_status, tool_bad,
                     fake_executable, missing_flag, wrong_language, wrong_link_input, wrong_stderr,
                     case_symbol, malformed_symbol, missing_negative_row, empty_elf_negatives,
                     changed_symbol_negative, changed_negative_check, changed_relocation, missing_schema,
                     literal_placeholder, both_symbol_indices, boolean_relocation):
            for source in self.receipts:
                with self.subTest(edit=edit.__name__):
                    fixture = copy.deepcopy(source)
                    edit(fixture)
                    with self.assertRaises(ValueError): v.validate(fixture, self.image)

    def test_image_mutation(self):
        image = bytearray(self.image)
        image[0x105ce-v.BASE] ^= 1
        with self.assertRaisesRegex(ValueError, 'image pin'): v.validate(self.receipts[0], bytes(image))

    def test_decoder_fixtures(self):
        fixtures = [(0x105ce,'8280',('c.jr',1,None)), (0x105d4,'91eb',('c.bnez',15,0x105e8)), (0x105da,'09e7',('c.bnez',14,0x105e4)), (0x105ea,'edbf',('c.j',None,0x105e4))]
        for pc, encoded, result in fixtures:
            self.assertEqual(v.decode(pc, bytes.fromhex(encoded)), result)
        for data in (b'', b'\x00\x00', b'\x82\x80\x00'):
            with self.assertRaises(ValueError): v.decode(0x105ce, data)
        self.assertNotEqual(v.decode(0x105d4, bytes.fromhex('95eb')), ('c.bnez',15,0x105e8))

if __name__ == '__main__':
    unittest.main(verbosity=2)
