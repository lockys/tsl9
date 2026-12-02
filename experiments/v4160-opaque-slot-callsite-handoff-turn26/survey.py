#!/usr/bin/env python3
"""Pinned offline instruction evidence, not an execution or completeness proof."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE = 0x8000
CALLS = {0x145e2: ('ef307fcc', 0x145a0), 0x14632: ('ef307fc7', 0x145e6),
         0x1465c: ('ef30dfc4', 0x14636), 0x14676: ('ef303fc3', 0x14660)}
WINDOWS = {
    0x82a8: bytes.fromhex('b707040003a3c704b147b385f50297470020938727f032873146ae9701c5be853a850283ba853e85edbf'),
    0x1459c: bytes.fromhex('ef30dfd083478102034791025010a2074207ba970347710295450545ba970347a1026207ba973eda0347d1028347c1024207a207ba970347b102ba970347e1026207ba973edcef307fcc2257925685679385f7ff13d6a6019376f7039a06d18eed8e139606018646b70701f0fd17fd8e93578700ed8fd18ec20713974600c1831396c7011183518f9183501099450545bac02302f104ef307fc78347a102034791025010a207d98f231ff1028347c1020347b1029d45a207d98f0545231ef102ef30dfc48347a102034791025010a207d98f8d4505452310f104ef303fc3'),
}


def decode_jal(word, pc):
    if word & 127 != 0x6f:
        return None
    imm = ((word >> 31 & 1) << 20 | (word >> 12 & 255) << 12 |
           (word >> 20 & 1) << 11 | (word >> 21 & 1023) << 1)
    if imm & (1 << 20):
        imm -= 1 << 21
    return (word >> 7 & 31, imm, (pc + imm) & 0xffffffff, (pc + 4) & 0xffffffff)


def check_call(data, pc, boundary):
    if pc not in CALLS or boundary != CALLS[pc][1]:
        return False
    raw = data[pc - BASE:pc - BASE + 4]
    return (raw.hex() == CALLS[pc][0] and
            decode_jal(int.from_bytes(raw, 'little'), pc) == (1, 0x82a8 - pc, 0x82a8, pc + 4))


def check_windows(data):
    return all(data[pc - BASE:pc - BASE + len(raw)] == raw for pc, raw in WINDOWS.items())


def main():
    out = {'passed': False, 'bounded_checks_passed': False, 'target_executed': False}
    try:
        data = BIN.read_bytes()
        pre = hashlib.sha256(data).hexdigest()
        if len(data) != 76800 or pre != SHA or not check_windows(data):
            raise ValueError('reference size, hash, or window mismatch')
        if not all(check_call(data, pc, boundary) for pc, (_, boundary) in CALLS.items()):
            raise ValueError('call or boundary mismatch')
        rows = []
        for pc, (raw, boundary) in CALLS.items():
            rd, displacement, target, ret = decode_jal(int.from_bytes(bytes.fromhex(raw), 'little'), pc)
            rows.append(dict(pc=hex(pc), offset=hex(pc - BASE), bytes=raw, rd=rd,
                             displacement=displacement, target=hex(target), return_pc=hex(ret),
                             boundary=hex(boundary)))
        after = BIN.read_bytes()
        post = hashlib.sha256(after).hexdigest()
        if after != data or post != SHA:
            raise ValueError('reference changed')
        out.update(bounded_checks_passed=True, sha256_pre=pre, sha256_post=post,
                   pre_post_identical=True, calls=rows)
    except (OSError, ValueError) as exc:
        out['error'] = str(exc)
    print(json.dumps(out, sort_keys=True))
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
