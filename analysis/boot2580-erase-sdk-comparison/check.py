"""Offline evidence identity and comparison gates; never accesses a device."""
import argparse
import base64
import binascii
import hashlib
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
BOOT = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2580-V1.0.00-decoded.bin'
PRIOR = ROOT / 'analysis/boot2580-w-erase-2026-11-01'
REFERENCE = ROOT / 'experiments/tsl9-NVM-record-layout/check-erase-page-reference.py'
API = Path(__file__).with_name('official-api-response.json')
BLOB = '3472a759060f399a5aa5f13b2a5711ee9918717a'
COMMIT = 'b375bbbc7dfe8642d6fb7c17e6d3207ee1c3c9c1'
SOURCE_PATH = 'EVT/EXAM/SRC/Peripheral/src/ch32v20x_flash.c'
HASHES = {
    'boot': '650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb',
    'listing': '4ff67c0379fcbecc9d87341a026f1d835caf5fdb33d0eb3cbfc401e0cb2d1f4c',
    'reference': '80d8f8d188384b5850c0b1536e48777a875903edf0678807e5aeffc7ff22f5b5',
    'sdk': '19c421e76984d9dcb3d9cb813814919333478fc19066787fd0d532f4d37153bd',
}


def pinned(data, kind):
    if hashlib.sha256(data).hexdigest() != HASHES[kind]:
        raise ValueError(kind + ' hash mismatch')
    return data


def sdk_check(data):
    text = pinned(data, 'sdk').decode('utf-8')
    for item in ('page size 4KB', '1page = 256Byte',
                 '#define CR_PAGE_ER                 ((uint32_t)0x00020000)',
                 '#define CR_STRT_Set                ((uint32_t)0x00000040)',
                 '#define SR_BSY                     ((uint32_t)0x00000001)'):
        if item not in text:
            raise ValueError('missing SDK anchor: ' + item)
    fast = text.split('void FLASH_ErasePage_Fast(uint32_t Page_Address)', 1)[1].split('\n}', 1)[0]
    for item in ('Page_Address &= 0xFFFFFF00', 'FLASH->CTLR |= CR_PAGE_ER',
                 'FLASH->ADDR = Page_Address', 'FLASH->CTLR |= CR_STRT_Set',
                 'while(FLASH->STATR & SR_BSY)', 'FLASH->CTLR &= ~CR_PAGE_ER'):
        if item not in fast:
            raise ValueError('missing SDK fast erase anchor: ' + item)


def official_check(response):
    expected_url = 'https://github.com/openwch/ch32v20x/blob/' + COMMIT + '/' + SOURCE_PATH
    if (response.get('path') != SOURCE_PATH or response.get('html_url') != expected_url
            or response.get('sha') != BLOB or response.get('size') != 34241
            or response.get('encoding') != 'base64' or response.get('type') != 'file'):
        raise ValueError('official metadata mismatch')
    try:
        data = base64.b64decode(''.join(response['content'].split()), validate=True)
    except (KeyError, TypeError, ValueError, binascii.Error) as exc:
        raise ValueError('invalid base64') from exc
    if len(data) != response['size']:
        raise ValueError('official size mismatch')
    blob = hashlib.sha1(b'blob ' + str(len(data)).encode('ascii') + b'\0' + data).hexdigest()
    if blob != BLOB:
        raise ValueError('Git blob mismatch')
    sdk_check(data)  # historical SHA-256 remains independently pinned
    fast = data.decode('utf-8').split('void FLASH_ErasePage_Fast(uint32_t Page_Address)', 1)[1].split('\n}', 1)[0]
    expected = '''\n{\n    Page_Address &= 0xFFFFFF00;\n\n    FLASH->CTLR |= CR_PAGE_ER;\n    FLASH->ADDR = Page_Address;\n    FLASH->CTLR |= CR_STRT_Set;\n    while(FLASH->STATR & SR_BSY);\n    FLASH->CTLR &= ~CR_PAGE_ER;'''
    if fast != expected:
        raise ValueError('fast erase body mismatch')
    return data


def audit():
    raw = pinned(BOOT.read_bytes(), 'boot')
    rows = json.loads(pinned((PRIOR / 'listing.json').read_bytes(), 'listing'))
    pinned(REFERENCE.read_bytes(), 'reference')
    # Independently enforce the retained instruction byte coverage without importing code.
    i = 0
    for start, end in ((0x2260, 0x229e), (0x20e6, 0x2126), (0x2fe2, 0x30a8)):
        pc = start
        while pc < end:
            if i >= len(rows):
                raise ValueError('missing listing row')
            row = rows[i]
            b = bytes.fromhex(row['bytes'])
            if row['addr'] != pc or row['size'] != len(b) or len(b) not in (2, 4) or pc + len(b) > end or raw[pc-0x1000:pc-0x1000+len(b)] != b:
                raise ValueError('listing mismatch')
            pc += len(b)
            i += 1
    if i != len(rows) or i != 119:
        raise ValueError('listing coverage mismatch')


class Negative(unittest.TestCase):
    def test_hash_rejects_mutation_and_truncation(self):
        for kind, data in [('boot', BOOT.read_bytes()), ('listing', (PRIOR / 'listing.json').read_bytes()), ('reference', REFERENCE.read_bytes())]:
            for changed in (data[:-1], bytes([data[0] ^ 1]) + data[1:]):
                with self.subTest(kind=kind), self.assertRaises(ValueError):
                    pinned(changed, kind)

    def test_official_response_rejects_corruption(self):
        response = json.loads(API.read_text(encoding='utf-8'))
        official_check(response)
        for key, value in [('sha', '0' * 40), ('size', 1), ('path', 'wrong'),
                           ('html_url', 'wrong'), ('encoding', 'wrong'),
                           ('content', response['content'][:-8]),
                           ('content', '!' + response['content'][1:])]:
            changed = dict(response, **{key: value})
            with self.subTest(key=key), self.assertRaises(ValueError):
                official_check(changed)

    def test_sdk_missing_or_wrong_not_accepted(self):
        for data in (b'', b'page size 4KB\n1page = 256Byte'):
            with self.assertRaises(ValueError):
                sdk_check(data)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--sdk', type=Path, help='optional retained WCH source with pinned SHA-256')
    args = parser.parse_args()
    audit()
    official_check(json.loads(API.read_text(encoding='utf-8')))
    print('Official response Git blob and historical SDK SHA-256 verified')
    if args.sdk:
        sdk_check(args.sdk.read_bytes())
        print('Pinned SDK anchors verified')
    else:
        print('No separate historical SDK file supplied; API-decoded bytes match its pinned SHA-256')
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Negative))
    if not result.wasSuccessful():
        raise SystemExit(1)
    print('BOOT/listing/reference identity and coverage verified; no hardware access')
