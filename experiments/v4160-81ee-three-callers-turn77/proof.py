#!/usr/bin/env python3
"""Static bounded evidence only; never executes the input."""
import sys
if not sys.flags.isolated:
    print('{"passed":false,"local_checks":false,"error":"run with -I","pre":{"error":"not read: isolation required"},"actual":{"error":"not read: isolation required"},"post":{"error":"not read: isolation required"}}')
    sys.exit(1)
import hashlib
import json
from pathlib import Path

IMAGE = Path(__file__).resolve().parents[2] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
BASE, SIZE = 0x8000, 76800
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
WINDOWS = {
    0x81ee: '17450020034575ce8280',
    0xa114: 'a2470347a100a183bd8ba207d98f93877785c207c1831307200b636df70aefe0cf8b05479307807a6306e5028947630df50a',
    0xcd6a: '011122cc2ec606ce2a84efb0afc703c75116a947b24563e8e7009307e065b3d7e700858b81ef85476383f50ccdc90947',
    0xcde8: '630af5008947e317f5fc',
    0xce08: '6309b50089476309f500',
    0xfef0: '83c70112e5fbef808faf6df5ef80',
}

def need(ok, msg):
    if not ok:
        raise ValueError(msg)

def read(data, pc, size):
    offset = pc - BASE
    need(offset >= 0 and offset + size <= len(data), 'out of bounds at %#x' % pc)
    return int.from_bytes(data[offset:offset + size], 'little')

def sign(v, bits):
    return v - (1 << bits) if v & (1 << (bits - 1)) else v

def jal(data, pc):
    w = read(data, pc, 4)
    need(w & 127 == 0x6f and (w >> 7) & 31 == 1, 'not jal ra at %#x' % pc)
    imm = ((w >> 31) << 20) | (((w >> 12) & 255) << 12) | (((w >> 20) & 1) << 11) | (((w >> 21) & 1023) << 1)
    return sign(imm, 21), pc + sign(imm, 21), pc + 4

def branch(data, pc):
    w = read(data, pc, 4)
    need(w & 127 == 0x63, 'not branch at %#x' % pc)
    imm = ((w >> 31) << 12) | (((w >> 7) & 1) << 11) | (((w >> 25) & 63) << 5) | (((w >> 8) & 15) << 1)
    return (w >> 12 & 7, w >> 15 & 31, w >> 20 & 31, pc + sign(imm, 13))

def cb(data, pc):
    w = read(data, pc, 2)
    need(w & 3 == 1 and w >> 13 in (6, 7), 'not compressed branch')
    imm = ((w >> 12 & 1) << 8) | ((w >> 10 & 3) << 3) | ((w >> 5 & 3) << 6) | ((w >> 3 & 3) << 1) | ((w >> 2 & 1) << 5)
    return (w >> 13, 8 + (w >> 7 & 7), pc + sign(imm, 9))

def boundaries(data, start, end):
    result = []
    while start < end:
        result.append(start)
        half = read(data, start, 2)
        need(half & 3 != 3 or half & 0x1f != 0x1f, 'unsupported instruction length')
        start += 4 if half & 3 == 3 else 2
    need(start == end, 'entry hypothesis does not end on boundary')
    return result

def decode(data):
    need(len(data) == SIZE, 'image size')
    # Check all actual bytes separately from the identity hash.
    for pc, expected in WINDOWS.items():
        raw = bytes.fromhex(expected)
        need(data[pc-BASE:pc-BASE+len(raw)] == raw, 'window %#x' % pc)
    calls = {}
    for pc in (0xa132, 0xcd74, 0xfef6):
        imm, target, ret = jal(data, pc)
        need(target == 0x81ee and ret == pc + 4, 'call at %#x' % pc)
        calls[hex(pc)] = {'immediate': imm, 'target': hex(target), 'return_pc': hex(ret)}
    for start, call, end in ((0xa114,0xa132,0xa146),(0xcd6a,0xcd74,0xcd9e),(0xfef0,0xfef6,0xfefc)):
        need(call in boundaries(data, start, end), 'call not a boundary')
    for pc, expected in ((0xa13c,(0,10,14,0xa168)),(0xa142,(0,10,15,0xa1fc)),(0xcd80,(6,15,14,0xcd90)),(0xcde8,(0,10,15,0xcdfc)),(0xcdee,(1,10,15,0xcdbc)),(0xce08,(0,10,11,0xce1a)),(0xce0e,(0,10,15,0xce20))):
        need(branch(data, pc) == expected, 'branch %#x' % pc)
    need(cb(data, 0xfefa) == (7,10,0xfee4), 'fefa branch')
    # Scan every halfword, including embedded data and second halves of instructions.
    raw = []
    for pc in range(BASE, BASE + len(data) - 3, 2):
        w = read(data, pc, 4)
        if w & 127 == 0x6f and w >> 7 & 31 == 1 and jal(data, pc)[1] == 0x81ee:
            raw.append(hex(pc))
    return {'calls': calls, 'raw_halfword_candidates': raw, 'bounded_return_byte': [0,255],
            'a132_partition': {'1':'0xa168', '2':'0xa1fc', 'other':'0xa146'},
            'fef6_partition': {'0':'0xfefc', '1..255':'0xfee4'},
            'cd74_note': 'a0 retained through cd78..cd8e; conditional paths compare at cde8/cdee or ce08/ce0e; other paths may return or overwrite'}

def snapshot(path):
    try:
        data = path.read_bytes()
        return data, {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
    except OSError as exc:
        return None, {'error': str(exc)}

def main():
    args = sys.argv[1:]
    path = IMAGE
    if '--image' in args and args.index('--image') + 1 < len(args):
        path = Path(args[args.index('--image') + 1])
    pre_data, pre = snapshot(path)
    actual_data, actual = snapshot(path)
    result = {'passed': False, 'local_checks': False, 'input': str(path), 'pre': pre, 'actual': actual}
    try:
        need(args in ([], ['--skip-hash']) or (len(args) in (2,3) and args[0] == '--image' and (len(args) == 2 or args[2] == '--skip-hash')), 'usage: proof.py [--image PATH] [--skip-hash]')
        need(pre_data is not None and actual_data is not None and pre_data == actual_data, 'input read failed or changed')
        result['evidence'] = decode(actual_data)
        need('--skip-hash' in args or actual['sha256'] == SHA, 'pinned SHA-256 mismatch')
        result['local_checks'] = True
    except Exception as exc:
        result['error'] = str(exc)
    finally:
        post_data, result['post'] = snapshot(path)
        if post_data is None or post_data != pre_data or post_data != actual_data:
            result['local_checks'] = False
            result['error'] = 'input changed or could not be read'
    print(json.dumps(result, sort_keys=True))
    return 1

if __name__ == '__main__':
    sys.exit(main())
