#!/usr/bin/env python3
"""Static field checks only; no target execution or project imports."""
import sys

if not sys.flags.isolated or not sys.dont_write_bytecode:
    sys.exit('Run with Python -I -B (or -I -OB)')

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'experiments/v4160-six-leaf-aggregate/run-01/reference.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE = 0x8000
START, END = 0x12020, 0x120aa

def signed(x, bits):
    return x - (1 << bits) if x & (1 << (bits - 1)) else x

def decode(kind, raw, pc):
    n = int.from_bytes(raw, 'little')
    if kind == 'u':
        return (n & 127, (n >> 7) & 31, signed(n & 0xfffff000, 32))
    if kind == 'i':
        return (n & 127, (n >> 7) & 31, (n >> 12) & 7, (n >> 15) & 31, signed(n >> 20, 12))
    if kind == 'r':
        return (n & 127, (n >> 7) & 31, (n >> 12) & 7, (n >> 15) & 31, (n >> 20) & 31, n >> 25)
    if kind == 'b':
        imm = ((n >> 31) << 12) | (((n >> 7) & 1) << 11) | (((n >> 25) & 63) << 5) | (((n >> 8) & 15) << 1)
        return (n & 127, (n >> 12) & 7, (n >> 15) & 31, (n >> 20) & 31, pc + signed(imm, 13))
    if kind == 's':
        imm = ((n >> 25) << 5) | ((n >> 7) & 31)
        return (n & 127, (n >> 12) & 7, (n >> 15) & 31, (n >> 20) & 31, signed(imm, 12))
    if kind == 'ci':
        return (n & 3, n >> 13, (n >> 7) & 31, signed(((n >> 12) & 1) << 5 | ((n >> 2) & 31), 6))
    if kind == 'cr':
        return (n & 3, (n >> 13) & 7, (n >> 12) & 1,
                (n >> 7) & 31, (n >> 2) & 31, pc, 2, 1)
    if kind == 'cb':
        imm = ((n >> 12) & 1) << 8 | ((n >> 10) & 3) << 3 | ((n >> 5) & 3) << 6 | ((n >> 3) & 3) << 1 | ((n >> 2) & 1) << 5
        return (n & 3, n >> 13, 8 + ((n >> 7) & 7), pc + signed(imm, 9))
    raise ValueError('unknown decoder')

# Expected architectural fields, not an execution model.
CHECKS = [
 (0x12022,'b',(99,1,20,15,0x1240c)),
 (0x1202a,'b',(99,1,15,0,0x1240c)),
 (0x1202e,'i',(19,21,0,3,332)),
 (0x12032,'ci',(1,2,20,0)),
 (0x12036,'u',(23,24,0x8000)),
 (0x1203a,'i',(19,24,0,24,1538)),
 (0x1203e,'ci',(1,2,25,6)),
 (0x12044,'ci',(1,2,23,4)),
 (0x12046,'i',(3,15,4,21,0)),
 (0x1204a,'i',(19,11,1,20,1)),
 (0x1204e,'ci',(1,2,12,6)),
 (0x12052,'r',(51,11,0,11,25,1)),
 (0x12056,'i',(3,15,2,26,60)),
 (0x1205e,'cr',(2,4,1,15,0,0x1205e,2,1)),
 (0x12060,'cb',(1,6,10,0x1209c)),
 (0x12062,'r',(51,14,0,22,20,0)),
 (0x12066,'i',(3,15,4,14,0)),
 (0x1206a,'ci',(1,2,13,1)),
 (0x1206c,'ci',(1,0,15,1)),
 (0x1206e,'i',(19,15,7,15,255)),
 (0x12072,'s',(35,0,14,15,0)),
 (0x12076,'b',(99,7,13,15,0x1240c)),
 (0x12090,'s',(35,0,14,0,0)),
 (0x1209c,'s',(35,0,21,0,0)),
 (0x120a0,'ci',(1,0,20,1)),
 (0x120a2,'ci',(1,0,21,1)),
 (0x120a4,'b',(99,1,20,23,0x12046)),
]
LENS = {'u':4, 'i':4, 'r':4, 'b':4, 's':4, 'ci':2, 'cb':2, 'cr':2}
# Non-decoded connective instructions are byte-pinned as part of the complete window.
WINDOW_SHA = '1225b6a684484e6c5a3fc6b38f57214729a7e3d6029095e66784c9bb31841e82'

def verify_window(window):
    failures = []
    for pc, kind, expected in CHECKS:
        pos = pc - START
        actual = decode(kind, window[pos:pos + LENS[kind]], pc)
        if actual != expected:
            failures.append(hex(pc))
    if hashlib.sha256(window).hexdigest() != WINDOW_SHA:
        failures.append('window_digest')
    return failures

def snapshot():
    data = BIN.read_bytes()
    return {'sha256': hashlib.sha256(data).hexdigest(), 'size': len(data),
            'read_range': [hex(START), hex(END)],
            'actual_read_bytes': data[START-BASE:END-BASE].hex()}

def main():
    result = {'passed': False, 'global_passed': False, 'local_checks_passed': False,
              'scope': 'local static instruction fields only'}
    before = None
    try:
        before = snapshot()
        result['pre'] = before
        if before['sha256'] != SHA:
            raise ValueError('reference digest mismatch')
        window = bytes.fromhex(before['actual_read_bytes'])
        if len(window) != END - START:
            raise ValueError('short instruction window')
        failures = verify_window(window)
        if failures:
            raise ValueError('instruction mismatch: ' + ', '.join(failures))
        # Flip an actual decoded field bit at each site and call the same decoder,
        # independent of the full-window digest guard.
        negatives = []
        for pc, kind, expected in CHECKS:
            pos = pc - START
            raw = bytearray(window[pos:pos + LENS[kind]])
            bit = 2 if kind in ('ci', 'cb', 'cr') else 7
            raw[bit // 8] ^= 1 << (bit % 8)
            changed = decode(kind, raw, pc)
            if changed == expected:
                raise ValueError('decoder mutation survived at ' + hex(pc))
            negatives.append(hex(pc))
        result.update(local_checks_passed=True, decoded_sites=len(CHECKS),
                      direct_mutations_rejected=negatives,
                      conditional_window='[0x1a638,0x1a668) only if each state is 0 or 1')
    except Exception as exc:
        result['error'] = str(exc)
    finally:
        try:
            result['post'] = snapshot()
            if before is None or before != result['post']:
                raise ValueError('reference changed during proof or pre-snapshot unavailable')
        except Exception as exc:
            result['local_checks_passed'] = False
            result['post_error'] = str(exc)
    print(json.dumps(result, indent=2))
    return 1

if __name__ == '__main__':
    sys.exit(main())
