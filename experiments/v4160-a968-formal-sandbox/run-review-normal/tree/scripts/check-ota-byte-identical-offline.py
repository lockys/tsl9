#!/usr/bin/env python3
"""Pinned local input contract only; never contacts a device or authorizes flashing."""
import argparse
import hashlib
from pathlib import Path
import struct
import sys

APP_SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BOOT_SHA = '650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb'
RESIDENT_SHA = '133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def pinned(data, size, digest, label):
    require(len(data) == size and hashlib.sha256(data).hexdigest() == digest,
            label + ': size or SHA-256 mismatch')


def word(data, offset):
    return struct.unpack_from('<I', data, offset)[0]


def jal_target(data, base):
    x = word(data, 0)
    require(x & 0xfff == 0x06f, 'entry is not JAL x0')
    imm = ((x >> 31) << 20) | (((x >> 21) & 1023) << 1) | (((x >> 20) & 1) << 11) | (((x >> 12) & 255) << 12)
    return base + imm - (1 << 21 if imm & (1 << 20) else 0)


def check(boot, reference, replacement, resident):
    pinned(boot, 12288, BOOT_SHA, 'BOOT')
    pinned(reference, 76800, APP_SHA, 'reference APP')
    require(replacement == reference, 'replacement is not byte-identical to pinned APP')
    pinned(resident, 0x2ea66, RESIDENT_SHA, 'candidate resident')
    require(word(boot, 0x38) == 0x1000 and jal_target(boot, 0x1000) == 0x2bd8,
            'BOOT header/reset shape')
    require(word(reference, 0x38) == 0x8000 and jal_target(reference, 0x8000) == 0x186aa
            and word(reference, 0x40) == 0x18738, 'APP header/reset shape')
    require(word(resident, 0x48) == 0x2000039c and word(resident, 0x4c) == 0x20000332 and word(resident, 0x80) == 0x43c4e,
            'candidate resident slot shape')
    pages = [i.to_bytes(2, 'big') + replacement[i*1024:(i+1)*1024] for i in range(75)]
    require(all(len(p) == 1026 and int.from_bytes(p[:2], 'big') == i and i <= 95
                for i, p in enumerate(pages)), 'synthetic page profile')
    return sum(map(sum, pages)) & 0xffff


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('boot', 'reference', 'replacement', 'resident'):
        parser.add_argument('--' + name, required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        checksum = check(*(getattr(args, n).read_bytes() for n in ('boot', 'reference', 'replacement', 'resident')))
    except (OSError, ValueError, struct.error) as exc:
        print('BLOCKED: ' + str(exc), file=sys.stderr)
        return 1
    print(f'LOCAL INPUT CONTRACT ONLY: synthetic 75 pages, CheckCode {checksum}; NOT FLASH AUTHORIZATION')
    return 0


if __name__ == '__main__':
    sys.exit(main())
