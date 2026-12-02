#!/usr/bin/env python3
"""Pin the TX retry tail and an independent V1.31 SDK candidate, offline."""
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SDK = ROOT / 'analysis/wch-resident-candidate-2026-10-21/carrier-dec2023/REFERENCE-CANDIDATE-ONLY-00040000-0006EA66.bin'
HEADER = ROOT / 'analysis/wch-resident-candidate-2026-10-21/original-dec2023/wchble_rom.h'
IDENTITIES = ((76800, '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'),
              (191078, '133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22'),
              (243435, '647a185941fedeb6ba16d544d9bca91a6f53219bb649a5513b59abeb21a9a94c'))
RETRY = bytes.fromhex('9757ff1f83c76736fd1793f7f70f1757ff1f230cf73481e705456ff03ff9b707040003a38705094685451755ff1f034545330283')
BODY = bytes.fromhex('797126d252ccb744024006d622d44ad04ece56ca5ac85ec603aac42023a604200f100000b737002083c7d7196378f500b737002083ab071e63970b00b747024023a6472199a03739002013094923ae8a032b490083558900b74736fe938707c83e9bb387c5022a84b2898146b3b5c50213850732b337f50013060064be95efa04277')
DECL = b'#define    tmos_start_task  ((  BOOL  (*)  ( tmosTaskID taskID, tmosEvents event, tmosTimer time  ))  BLE_LIB_JT(9))'


def check_windows(app, sdk, header):
    for data, offset, expected in ((app, 0x17442-0x8000, RETRY),
                                   (sdk, 0x58, bytes.fromhex('28370400')),
                                   (sdk, 0x3728, BODY)):
        if data[offset:offset + len(expected)] != expected:
            raise ValueError('opcode/slot window mismatch at offset %#x' % offset)
    if header.count(DECL) != 1:
        raise ValueError('SDK declaration mismatch')


def verify(app, sdk, header):
    for data, (size, digest) in zip((app, sdk, header), IDENTITIES):
        if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
            raise ValueError('input size or SHA-256 mismatch')
    check_windows(app, sdk, header)


if __name__ == '__main__':
    verify(APP.read_bytes(), SDK.read_bytes(), HEADER.read_bytes())
    print('OK: static TX tail and V1.31 candidate only; installed ABI unknown')
