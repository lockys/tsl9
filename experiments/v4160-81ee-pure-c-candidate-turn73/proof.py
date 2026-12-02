#!/usr/bin/env python3
"""Static evidence checks only; no target execution or compilation."""
import sys
if not sys.flags.isolated:
    sys.stderr.write('Run with Python -I (isolated mode).\n')
    raise SystemExit(2)

import hashlib
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
BIN = HERE.parents[1] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SOURCE = HERE / 'leaf.c'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
PC = 0x81ee
OFFSET = PC - 0x8000


def source_ok(data):
    # A deliberately narrow grammar, not a general C parser. Reject line splicing
    # before token matching so preprocessing cannot change the checked program.
    if b'\\\n' in data or b'\\\r' in data:
        return False
    return re.fullmatch(rb'\s*extern\s+volatile\s+unsigned\s+char\s+tsl9_81ee_byte\s*;\s*unsigned\s+int\s+tsl9_81ee\s*\(\s*void\s*\)\s*\{\s*return\s+tsl9_81ee_byte\s*;\s*\}\s*', data) is not None


def fields(data):
    if len(data) != 10:
        return False
    u = int.from_bytes(data[:4], 'little')
    i = int.from_bytes(data[4:8], 'little')
    ret = int.from_bytes(data[8:], 'little')
    upper = u & 0xfffff000
    upper = upper - (1 << 32) if upper & 0x80000000 else upper
    imm = (i >> 20) & 0xfff
    imm = imm - 0x1000 if imm & 0x800 else imm
    return (u & 0x7f == 0x17 and (u >> 7) & 31 == 10
            and i & 0x7f == 0x03 and (i >> 7) & 31 == 10
            and (i >> 12) & 7 == 4 and (i >> 15) & 31 == 10
            and upper == 0x20004000 and imm == -793
            and PC + upper + imm == 0x2000bed5 and ret == 0x8082)


def snapshot():
    result = {}
    for name, path in [('bin', BIN), ('source', SOURCE)]:
        try:
            data = path.read_bytes()
            result[name] = {'sha256': hashlib.sha256(data).hexdigest(), 'size': len(data)}
        except OSError as exc:
            result[name] = {'error': str(exc)}
    return result


def main():
    pre = snapshot()
    actual = snapshot()
    checks = {'bin_pin': False, 'reference_fields': False, 'c_structure': False, 'stable_snapshots': False}
    errors = []
    try:
        if len(sys.argv) != 1:
            raise ValueError('No arguments are accepted')
        image = BIN.read_bytes()
        source = SOURCE.read_bytes()
        checks['bin_pin'] = hashlib.sha256(image).hexdigest() == SHA
        checks['reference_fields'] = fields(image[OFFSET:OFFSET + 10])
        checks['c_structure'] = source_ok(source)
        # Bind the bytes actually inspected to the middle snapshot.
        checks['actual_matches_reads'] = (actual['bin'].get('sha256') == hashlib.sha256(image).hexdigest()
                                          and actual['source'].get('sha256') == hashlib.sha256(source).hexdigest())
    except (OSError, ValueError) as exc:
        checks['actual_matches_reads'] = False
        errors.append(str(exc))
    finally:
        post = snapshot()
    checks['stable_snapshots'] = pre == actual == post and all('sha256' in v for v in post.values())
    print(json.dumps({'snapshots': {'pre': pre, 'actual': actual, 'post': post},
                      'checks': checks, 'passed': False, 'errors': errors}, indent=2))
    # This is an uncompiled candidate; local evidence cannot establish equivalence.
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
