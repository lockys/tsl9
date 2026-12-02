#!/usr/bin/env python3
"""Offline structural evidence, not C execution or equivalence proof."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
PINS = {
    ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin': '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
    ROOT / 'src/native/receive/ota_dispatch_146e8.inc': '81eaea395f412307b33ea35cd49e0c290ce129c9fd3405c17e29b2ddf6d928b3',
    HERE / 'candidate.c': '70662360ce92bbde8a6a848e88b6dcdf122ca93f245bd57df323e3a17ab316c4',
}
EXPECTED = [
    (0x146e8, '0d89', 'andi', 10, 10, 3),
    (0x146ea, '9317c501', 'slli', 15, 10, 28),
    (0x146ee, '1645', 'lwsp', 10, 2, 68),
    (0x146f0, '370700d0', 'lui', 14, 0, 0xd0000000),
    (0x146f4, '7d17', 'addi', 14, 14, -1),
    (0x146f6, '798d', 'and', 10, 10, 14),
    (0x146f8, '5d8d', 'or', 10, 10, 15),
    (0x146fa, 'aac2', 'swsp', 0, 2, 10, 68),
]

def check(condition, message):
    if not condition:
        raise ValueError(message)

def pins():
    for path, digest in PINS.items():
        check(hashlib.sha256(path.read_bytes()).hexdigest() == digest, 'pin: ' + str(path))

def sign(n, width):
    return n - (1 << width) if n & (1 << (width - 1)) else n

def decode(data):
    rows, i = [], 0
    while i < len(data):
        h = int.from_bytes(data[i:i+2], 'little')
        n = 4 if h & 3 == 3 else 2
        check(i + n <= len(data), 'truncated instruction')
        raw = data[i:i+n]; w = int.from_bytes(raw, 'little'); pc = 0x146e8 + i
        if n == 4 and w & 0x707f == 0x1013:
            fields = ('slli', (w >> 7) & 31, (w >> 15) & 31, (w >> 20) & 31)
            check(w >> 25 == 0, 'slli upper bits')
        elif n == 4 and w & 127 == 0x37:
            fields = ('lui', (w >> 7) & 31, 0, w & 0xfffff000)
        elif h & 0xfc03 == 0x8801:
            r = 8 + ((h >> 7) & 7); fields = ('andi', r, r, sign(((h >> 12) & 1) << 5 | ((h >> 2) & 31), 6))
        elif h & 0xe003 == 0x4002:
            fields = ('lwsp', (h >> 7) & 31, 2, ((h >> 12) & 1) << 5 | ((h >> 4) & 7) << 2 | ((h >> 2) & 3) << 6)
        elif h & 0xe003 == 0x0001:
            r = (h >> 7) & 31; fields = ('addi', r, r, sign(((h >> 12) & 1) << 5 | ((h >> 2) & 31), 6))
        elif h & 0xfc63 in (0x8c61, 0x8c41):
            r = 8 + ((h >> 7) & 7); fields = ('and' if h & 0x60 == 0x60 else 'or', r, r, 8 + ((h >> 2) & 7))
        elif h & 0xe003 == 0xc002:
            fields = ('swsp', 0, 2, (h >> 2) & 31, ((h >> 9) & 15) << 2 | ((h >> 7) & 3) << 6)
        else:
            raise ValueError('unsupported instruction at ' + hex(pc))
        rows.append((pc, raw.hex(), *fields)); i += n
    return rows

def validate_window(data):
    check(decode(data) == EXPECTED, 'literal decoded rows mismatch')

def run():
    pins()
    try:
        data = next(iter(PINS)).read_bytes()[0x146e8-0x8000:0x146fc-0x8000]
        validate_window(data)
        # Every bit is flipped in a copy of the actual reference window.
        for i in range(len(data) * 8):
            mutated = bytearray(data); mutated[i // 8] ^= 1 << (i % 8)
            try:
                validate_window(mutated)
            except ValueError:
                continue
            raise ValueError('undetected window bit ' + str(i))
    finally:
        pins()

def main():
    result = {'passed': False, 'local_checks_passed': False}
    try:
        pins()
        try:
            check(len(sys.argv) == 1, 'no arguments accepted')
            run(); result['local_checks_passed'] = True
        finally:
            pins()
    except Exception as exc:
        result['error'] = str(exc)
    print(json.dumps(result, sort_keys=True))
    return 1

if __name__ == '__main__':
    sys.exit(main())
