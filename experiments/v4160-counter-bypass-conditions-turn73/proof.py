#!/usr/bin/env python3
"""Offline, local instruction-window checks; no target code is executed."""
import sys
if not sys.flags.isolated:
    print('{"passed": false, "error": "run Python with -I", "pre": {"error": "not read: isolation required"}, "actual": {"error": "not read: isolation required"}, "post": {"error": "not read: isolation required"}}')
    sys.exit(1)

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
IMAGE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
BASE = 0x8000
WINDOWS = {
    0x81ee: '17450020034575ce828017450020034525cf8280',
    0xa0d4: 'b7070400fc473146ce8548008297',
    0xa0e2: 'efe06f9183c7a10a6386a710',
    0xa0ee: '2385a10a83c7010b85078d8b2388f10a',
    0xa114: 'a2470347a100a183bd8ba207d98f93877785c207c1831307200b636df70aefe0cf8b05479307807a6306e5028947630df50a',
    0xa1f6: 'e39f07f0e5b7',
}

def require(condition, message):
    if not condition:
        raise ValueError(message)

def signed(x, bits):
    return x - (1 << bits) if x & (1 << (bits - 1)) else x

def branch(data, pc):
    w = int.from_bytes(data[pc-BASE:pc-BASE+4], 'little')
    require(w & 0x7f == 0x63, 'branch opcode')
    imm = ((w >> 31) << 12) | (((w >> 7) & 1) << 11) | (((w >> 25) & 63) << 5) | (((w >> 8) & 15) << 1)
    return ((w >> 12) & 7, (w >> 15) & 31, (w >> 20) & 31, pc + signed(imm, 13))

def jal(data, pc):
    w = int.from_bytes(data[pc-BASE:pc-BASE+4], 'little')
    require(w & 0x7f == 0x6f and (w >> 7) & 31 == 1, 'jal opcode/rd')
    imm = ((w >> 31) << 20) | (((w >> 12) & 255) << 12) | (((w >> 20) & 1) << 11) | (((w >> 21) & 1023) << 1)
    return pc + signed(imm, 21)

def check_decode(data):
    require(jal(data, 0xa0e2) == 0x81f8 and jal(data, 0xa132) == 0x81ee, 'call targets')
    for pc, expected in [(0xa0ea, (0,15,10,0xa1f6)), (0xa1f6, (1,15,0,0xa114)),
                         (0xa12e, (6,14,15,0xa1e8)), (0xa13c, (0,10,14,0xa168)),
                         (0xa142, (0,10,15,0xa1fc))]:
        require(branch(data, pc) == expected, 'branch at %#x' % pc)
    # I-immediates are decoded from the actual instructions, not a hash.
    def word(pc):
        return int.from_bytes(data[pc-BASE:pc-BASE+4], 'little')
    require(signed(word(0x81fc) >> 20, 12) == -782, '81f8 load offset')
    require(signed(word(0x81f2) >> 20, 12) == -793, '81ee load offset')
    require(signed(word(0xa122) >> 20, 12) == -1961, 'range subtraction')
    require(signed(word(0xa12a) >> 20, 12) == 178, 'range limit')
    # Compressed addi/andi encode the increment and mask in bits 12 and 6:2.
    def c_imm(pc):
        w = int.from_bytes(data[pc-BASE:pc-BASE+2], 'little')
        require((w & 0xef83) == 0x0781 if pc == 0xa0f6 else (w & 0xef83) == 0x8b81, 'increment instruction')
        return signed(((w >> 12) & 1) << 5 | ((w >> 2) & 31), 6)
    require(c_imm(0xa0f6) == 1 and c_imm(0xa0f8) == 3, 'increment/mask immediates')

def check(data):
    check_decode(data)
    for address, expected in WINDOWS.items():
        raw = bytes.fromhex(expected)
        require(data[address-BASE:address-BASE+len(raw)] == raw, 'instruction window changed at %#x' % address)
    require(all(((((x - 1961) & 0xffff) <= 178) == (1961 <= x <= 2139)) for x in range(4096)), 'range algebra')
    return {'source_81f8': '0x2000beea', 'return_range': [0, 255], 'x_range': [1961, 2139]}

def snapshot(path):
    try:
        data = path.read_bytes()
        return data, {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
    except OSError as exc:
        return None, {'error': str(exc)}

def main():
    # One optional local input path; no writes to inputs.
    path = IMAGE
    if len(sys.argv) == 3 and sys.argv[1] == '--image':
        path = Path(sys.argv[2])
    pre_data, pre = snapshot(path)
    actual_data, actual = snapshot(path)
    result = {'passed': False, 'input': str(path), 'pre': pre, 'actual': actual}
    try:
        require(len(sys.argv) == 1 or (len(sys.argv) == 3 and sys.argv[1] == '--image'), 'usage: proof.py [--image PATH]')
        require(pre_data is not None and actual_data is not None, 'input read failed')
        require(pre_data == actual_data, 'input changed before analysis')
        result['conditions'] = check(actual_data)
        result['local_checks'] = True
    except Exception as exc:
        result['error'] = str(exc)
    finally:
        post_data, post = snapshot(path)
        result['post'] = post
        if post_data is None or post_data != pre_data or post_data != actual_data:
            result['error'] = 'input changed or could not be read'
        result.setdefault('local_checks', False)
        # Local static checks cannot establish the global bypass claim.
        result['passed'] = False
    print(json.dumps(result, sort_keys=True))
    return 0 if result['passed'] else 1

if __name__ == '__main__':
    sys.exit(main())
