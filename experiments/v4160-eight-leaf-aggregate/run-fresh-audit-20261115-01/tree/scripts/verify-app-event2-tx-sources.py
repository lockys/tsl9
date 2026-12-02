#!/usr/bin/env python3
"""Bounded byte pins for event2's 13346 TX-source frontier; not an emulator."""
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
WINDOWS = {
    0x1333c: '9797ff1f238c07448280757106c722c54ac1ceded2dcd6dadad8ded63704040026c3ef607fb23c442316a1002318b1004181c1811306c0042317a1002319b1004808814582978347c1002808230a0100a30af1008347d100979aff1f938a0a40c169230bf100ef509ff16044ef901fe0aa854d46681802940149f919d68b054b37040400138a410593142900b3879a0003d72700638ee91c03c757001377f70f6318071c83c74700a30b610193f7f70f638f071c',
    0x1356e: '8347b1020a0583250a005d8da305a1027c4441466810829783250a007c444146938505061305f1048297de9403d524009306c00450089305000aef50efca',
    0x14c8a: 'b70704004111bc4722c41784ff1f130404b006c62285294681458297f9572311f40023020400a30204002313f40023040400a3040400b240224441018280',
}


def check_windows(data):
    for address, encoded in WINDOWS.items():
        expected = bytes.fromhex(encoded)
        offset = address - 0x8000
        if data[offset:offset + len(expected)] != expected:
            raise ValueError(f'window mismatch at {address:#x}')


def verify(data):
    if len(data) != 76800 or hashlib.sha256(data).hexdigest() != SHA:
        raise ValueError('APP size or SHA-256 mismatch')
    check_windows(data)


if __name__ == '__main__':
    verify(APP.read_bytes())
    print('APP identity and bounded event-2 TX-source windows match')
