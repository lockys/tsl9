#!/usr/bin/env python3
"""Static, partial survey only. No target execution or emulation."""
import hashlib
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SOURCE = ROOT / 'src/native/receive/ota_dispatch_145a0.inc'
EXPECTED = bytes.fromhex('''
83 47 81 02 03 47 91 02 50 10 a2 07 42 07 ba 97 03 47 71 02
95 45 05 45 ba 97 03 47 a1 02 62 07 ba 97 3e da 03 47 d1 02
83 47 c1 02 42 07 a2 07 ba 97 03 47 b1 02 ba 97 03 47 e1 02
62 07 ba 97 3e dc ef 30 7f cc
''')

def require(ok, message):
    if not ok:
        raise ValueError(message)

def run():
    data = BIN.read_bytes()
    source = SOURCE.read_bytes()
    require(len(data) == 76800, 'BIN size')
    require(hashlib.sha256(data).hexdigest() == '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667', 'BIN SHA-256')
    require(hashlib.sha256(source).hexdigest() == 'fcb305974375114c1a45a3ac1264427e342ef061080e5f6e2266856934b8984c', 'source SHA-256')
    actual = data[0xc5a0:0xc5e6]
    require(actual == EXPECTED, 'window mismatch')
    pc = 0x145a0
    while pc < 0x145e6:
        pos = pc - 0x145a0
        half = int.from_bytes(actual[pos:pos+2], 'little')
        length = 2 if half & 3 != 3 else 4
        require(not (length == 4 and half & 0x1f == 0x1f), 'unsupported long instruction')
        require(pos + length <= len(actual), 'truncated instruction')
        print(f'{pc:05x} {actual[pos:pos+length].hex()} length={length}' + (' [outside requested window]' if pc >= 0x145e2 else ''))
        pc += length
    require(pc == 0x145e6, 'end boundary')
    print('passed: static identity and instruction-length survey only; C model NOT IMPLEMENTED')

if __name__ == '__main__':
    try:
        run()
    except (OSError, ValueError) as exc:
        print('passed: false; ' + str(exc), file=sys.stderr)
        sys.exit(1)
