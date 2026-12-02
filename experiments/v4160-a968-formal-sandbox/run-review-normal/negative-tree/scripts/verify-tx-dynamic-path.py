#!/usr/bin/env python3
"""Pin the 13f66 -> 13b4c -> 8a56 instruction windows; no execution."""
import argparse
import hashlib
from pathlib import Path

BASE = 0x8000
SIZE = 76800
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
WINDOWS = {
    0x13f66: bytes.fromhex('01 11 a3 07 c1 00 85 46 13 06 f1 00 06 ce ef f0 9f bd f2 40 05 61 82 80'),
    0x13b4c: bytes.fromhex('79 71 26 d2 b7 04 04 00 bc 58 4a d0 4e ce 06 d6 22 d4 2a 89 36 85 ae 89 32 c6 36 c4 82 97 1d c5 a2 46 fc 44 b2 45 36 86 2a 84 82 97 a2 46 4a 85 22 86 ce 85 ef 40 7f ed 22 85 22 54 03 a3 84 06 b2 50 92 54 02 59 f2 49 45 61 02 83 b2 50 22 54 92 54 02 59 f2 49 45 61 82 80'),
}


def verify_windows(data):
    for pc, expected in WINDOWS.items():
        actual = data[pc - BASE:pc - BASE + len(expected)]
        if actual != expected:
            raise ValueError(f'instruction window mismatch at {pc:#x}')


def verify(data):
    if len(data) != SIZE or hashlib.sha256(data).hexdigest() != SHA:
        raise ValueError('reference image size or SHA-256 mismatch')
    verify_windows(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path)
    data = parser.parse_args().image.read_bytes()
    verify(data)
    print(f'OK sha256={SHA}; pinned windows 13f66..13f7e, 13b4c..13ba6; static only')


if __name__ == '__main__':
    main()
