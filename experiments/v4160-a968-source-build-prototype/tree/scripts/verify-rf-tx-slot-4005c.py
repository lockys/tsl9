#!/usr/bin/env python3
"""Pin one RF TX caller and a separate public SDK candidate; not a runtime binding."""
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SDK = ROOT / 'analysis/wch-resident-candidate-2026-10-21/carrier-dec2023/REFERENCE-CANDIDATE-ONLY-00040000-0006EA66.bin'
APP_SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
SDK_SHA = '133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22'
CALLER = bytes.fromhex('b7070400fc4f411122c406c62a8489451755ff1f0345253a82979757ff1f2380073a9757ff1fa38c07389757ff1f9387873803a34700630b030022852244b2409757ff1f23ab073641010283b240224441018280')
BODY = bytes.fromhex('011122cc4ac84ec6b747024006ce26ca83a9c7202a892e8423a607200f10000097d0fb1fe780c094aa8419c123110500a2854a857d36b737002083c7c71963992701b737002003d7c71d598c239e871cb747024023a63721014591e01945f2406244d2444249b24905618280')
CLEAR = bytes.fromhex('b747024083a6c72023a607200f100000373700200347d7196372e50237360020131715000325461e93c5f5ff3a951a21f98d0ea123a6d7200145828023a6d7200d458280')
WINDOWS = ((0x173ee - 0x8000, CALLER),)
SDK_WINDOWS = ((0x5c, bytes.fromhex('a8390400')), (0x39a8, BODY), (0x358a, CLEAR))


def check_windows(app, sdk):
    for data, windows in ((app, WINDOWS), (sdk, SDK_WINDOWS)):
        for offset, expected in windows:
            if data[offset:offset + len(expected)] != expected:
                raise ValueError('window mismatch at offset %#x' % offset)


def verify(app, sdk):
    for data, size, digest in ((app, 76800, APP_SHA), (sdk, 191078, SDK_SHA)):
        if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
            raise ValueError('input size or SHA-256 mismatch')
    check_windows(app, sdk)


if __name__ == '__main__':
    verify(APP.read_bytes(), SDK.read_bytes())
    print('OK: pinned caller and separate SDK candidate; installed binding unknown')
