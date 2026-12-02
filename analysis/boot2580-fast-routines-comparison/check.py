"""Offline pinned-source and instruction comparison; no target execution."""
import base64
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
PRIOR = ROOT / 'analysis/boot2580-erase-sdk-comparison'
spec = importlib.util.spec_from_file_location('prior', PRIOR / 'check.py')
prior = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)

PROGRAM = '''\n{\n    uint8_t size = 64;\n\n    Page_Address &= 0xFFFFFF00;\n\n    FLASH->CTLR |= CR_PAGE_PG;\n    while(FLASH->STATR & SR_BSY);\n    while(FLASH->STATR & SR_WR_BSY);\n\n    while(size)\n    {\n        *(uint32_t *)Page_Address = *(uint32_t *)pbuf;\n        Page_Address += 4;\n        pbuf += 1;\n        size -= 1;\n        while(FLASH->STATR & SR_WR_BSY);\n    }\n\n    FLASH->CTLR |= CR_PG_STRT;\n    while(FLASH->STATR & SR_BSY);\n    FLASH->CTLR &= ~CR_PAGE_PG;'''
ANCHORS = {
    0x3020: 'andi a0, a0, -256', 0x3026: 'sw a4, 16(a5)',
    0x3028: 'sw a0, 20(a5)', 0x3030: 'sw a4, 16(a5)',
    0x3036: 'bnez a4, 0x3032', 0x3040: 'sw a4, 16(a5)',
    0x304c: 'andi a0, a0, -256', 0x3052: 'sw a5, 16(a4)',
    0x3058: 'bnez a5, 0x3054', 0x3062: 'bnez a5, 0x305e',
    0x3070: 'lw a6, 0(a3)', 0x3078: 'sw a6, 0(a3)',
    0x3080: 'bnez a3, 0x307c', 0x3082: 'addi a5, a5, 4',
    0x3084: 'bne a5, a2, 0x306c', 0x3090: 'sw a5, 16(a4)',
    0x309a: 'bnez a4, 0x3096', 0x30a4: 'sw a4, 16(a5)',
}

def check_program(data):
    text = data.decode('utf-8')
    signature = 'void FLASH_ProgramPage_Fast(uint32_t Page_Address, uint32_t *pbuf)'
    if text.count(signature) != 1 or text.split(signature, 1)[1].split('\n}', 1)[0] != PROGRAM:
        raise ValueError('SDK program sequence mismatch')
    for line in ('#define CR_PAGE_PG                 ((uint32_t)0x00010000)',
                 '#define CR_PG_STRT                 ((uint32_t)0x00200000)',
                 '#define SR_WR_BSY                  ((uint32_t)0x00000002)',
                 '#define SR_WRPRTERR                ((uint32_t)0x00000010)',
                 '#define SR_EOP                     ((uint32_t)0x00000020)'):
        if line not in text:
            raise ValueError('SDK constant mismatch: ' + line)

def check_rows(rows):
    indexed = {r['addr']: r['opcode'] for r in rows}
    for address, opcode in ANCHORS.items():
        if indexed.get(address) != opcode:
            raise ValueError('instruction anchor mismatch at %x' % address)

class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.response = json.loads(prior.API.read_text(encoding='utf-8'))
        cls.source = prior.official_check(cls.response)
        cls.rows = json.loads((prior.PRIOR / 'listing.json').read_bytes())

    def test_pinned_inputs_and_sequence(self):
        prior.audit()
        check_program(self.source)
        check_rows(self.rows)

    def test_program_mutation_and_reordering_rejected_even_without_hash_gate(self):
        for old, new in [(b'Page_Address &= 0xFFFFFF00;', b'Page_Address &= 0xFFFFFFFC;'),
                         (b'while(FLASH->STATR & SR_WR_BSY);', b'while(FLASH->STATR & SR_BSY);'),
                         (b'Page_Address += 4;\n        pbuf += 1;', b'pbuf += 1;\n        Page_Address += 4;')]:
            with self.subTest(old=old), self.assertRaises(ValueError):
                check_program(self.source.replace(old, new))

    def test_instruction_mutation_rejected(self):
        rows = [dict(r) for r in self.rows]
        row = next(r for r in rows if r['addr'] == 0x3080)
        row['opcode'] = 'bnez a3, 0x305e'
        with self.assertRaises(ValueError):
            check_rows(rows)

    def test_source_and_image_corruption_rejected(self):
        for kind, data in [('sdk', self.source), ('boot', prior.BOOT.read_bytes())]:
            for bad in (data[:-1], bytes([data[0] ^ 1]) + data[1:]):
                with self.subTest(kind=kind), self.assertRaises(ValueError):
                    prior.pinned(bad, kind)

    def test_alignment_and_status_policy(self):
        # Arithmetic/predicate checks only, not a flash or ISA emulator.
        for address, aligned in [(0, 0), (0xff, 0), (0x100, 0x100), (0x123, 0x100), (0xffffffff, 0xffffff00)]:
            self.assertEqual(address & 0xffffff00, aligned)
        for status in (0x10, 0x20, 0x30):
            self.assertFalse(status & 1)
            self.assertFalse(status & 2)
        for status in (1, 0x11, 2, 0x12):
            self.assertTrue(status & (1 if status & 1 else 2))
        self.assertEqual([4 * n for n in range(64)], list(range(0, 256, 4)))

if __name__ == '__main__':
    unittest.main(verbosity=2)
