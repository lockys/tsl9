#!/usr/bin/env python3
"""Pin the original APP scheduler window; byte identity, not execution proof."""
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
START = 0x9124
WINDOW = bytes.fromhex(
    '01114ac806ce22cc26ca4ec652c417390020130969cd39e6ca8701473d4883a84700639d0802b147b307f70262448545f240d244b249224ab395e500c205c181ca97c8c32380070094c7b7070400424903a3070503c5610a056102830507b107e31f07fb97370020938707c8368ab2892e843e878144bd4650436310a606b147b387f402ca97884709c5b7070400bc578297b147b387f402854503c5610ab3959500ca972380870023a447019307803e3386f902c20593071027c1813356f602b707040031c06244f240d2444249b249224a03a3c7220561028385043107e39dd4f80147bd46d04305eeb147b307f7028545b395e500ca97c8c32380870023a4470103c5610a5db7bc4f829713351500f2406244d2444249b249224a056182800507b107e311d7fc0545ddb7'
)


def check_window(data):
    offset = START - 0x8000
    if data[offset:offset + len(WINDOW)] != WINDOW:
        raise ValueError('window mismatch at 0x9124')


def verify(data):
    if len(data) != 76800 or hashlib.sha256(data).hexdigest() != SHA:
        raise ValueError('APP size or SHA-256 mismatch')
    check_window(data)


if __name__ == '__main__':
    verify(APP.read_bytes())
    print('APP identity and 0x9124..0x9250 scheduler window match')
