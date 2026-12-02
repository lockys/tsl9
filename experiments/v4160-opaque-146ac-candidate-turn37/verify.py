#!/usr/bin/env python3
"""Static evidence only: no C compilation, execution, or instruction simulation."""
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SOURCE = ROOT / 'src/native/receive/ota_dispatch_146ac.inc'
CANDIDATE = HERE / 'candidate.c'
SNAPSHOT = HERE / 'source-snapshot.inc'
BIN_SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
SOURCE_SHA = '99e9dda0e4dcbc1717ef6b850dd006c588d3116d967f74ec87a560a3525ff466'
CANDIDATE_SHA = 'af206ed4e3ba10a6a3b247cc284ceed797150671a7c597b53d1940d0c8f80ca1'
RAW = bytes.fromhex('ef 80 3f e4 13 75 f5 3f 93 17 25 01 16 45 37 07 04 f0 7d 17 79 8d 5d 8d aa c2 ef 80 1f db')


def need(condition, message):
    if not condition:
        raise ValueError(message)


def sext(n, bits):
    return n - (1 << bits) if n & (1 << (bits - 1)) else n


def decode(data, pc):
    result = []
    pos = 0
    while pos < len(data):
        need(pos + 2 <= len(data), 'truncated instruction')
        h = int.from_bytes(data[pos:pos + 2], 'little')
        if h & 3 == 3:
            need(pos + 4 <= len(data), 'truncated instruction')
            w = int.from_bytes(data[pos:pos + 4], 'little')
            op, rd, f, rs1 = w & 127, (w >> 7) & 31, (w >> 12) & 7, (w >> 15) & 31
            if op == 0x6f:
                imm = ((w >> 31) << 20) | (((w >> 12) & 255) << 12) | (((w >> 20) & 1) << 11) | (((w >> 21) & 1023) << 1)
                ins = ('jal', rd, pc + pos + sext(imm, 21))
            elif op == 0x13 and f == 7:
                ins = ('andi', rd, rs1, sext(w >> 20, 12))
            elif op == 0x13 and f == 1 and w >> 25 == 0:
                ins = ('slli', rd, rs1, (w >> 20) & 31)
            elif op == 0x37:
                ins = ('lui', rd, w >> 12)
            else:
                raise ValueError('unsupported 32-bit instruction')
            size = 4
        else:
            q, f = h & 3, h >> 13
            rd = (h >> 7) & 31
            if q == 2 and f == 2 and rd:
                imm = (((h >> 12) & 1) << 5) | (((h >> 4) & 7) << 2) | (((h >> 2) & 3) << 6)
                ins = ('lwsp', rd, imm)
            elif q == 2 and f == 6:
                imm = (((h >> 9) & 15) << 2) | (((h >> 7) & 3) << 6)
                ins = ('swsp', (h >> 2) & 31, imm)
            elif q == 1 and f == 0 and rd:
                imm = (((h >> 12) & 1) << 5) | ((h >> 2) & 31)
                ins = ('addi', rd, sext(imm, 6))
            elif q == 1 and f == 4 and ((h >> 10) & 3) == 3 and not (h & 0x1000):
                operation = (h >> 5) & 3
                need(operation in (2, 3), 'unsupported compressed arithmetic')
                ins = (('or', 'and')[operation - 2], 8 + ((h >> 7) & 7), 8 + ((h >> 2) & 7))
            else:
                raise ValueError('unsupported compressed instruction')
            size = 2
        result.append((pc + pos, ins))
        pos += size
    return result


EXPECTED = [
    (0x146a8, ('jal', 1, 0xd4ea)), (0x146ac, ('andi', 10, 10, 1023)),
    (0x146b0, ('slli', 15, 10, 18)), (0x146b4, ('lwsp', 10, 68)),
    (0x146b6, ('lui', 14, 0xf0040)), (0x146ba, ('addi', 14, -1)),
    (0x146bc, ('and', 10, 14)), (0x146be, ('or', 10, 15)),
    (0x146c0, ('swsp', 10, 68)), (0x146c2, ('jal', 1, 0xd472)),
]


def check_raw(data):
    need(data == RAW, 'literal raw mismatch')
    need(decode(data, 0x146a8) == EXPECTED, 'decoded structure mismatch')


def check_candidate(data):
    s = data.decode('ascii')
    lines = [x.strip() for x in s.splitlines()]
    required = ['struct candidate_146ac_result { uint32_t x10, x14, x15; };',
                'struct candidate_146ac_result candidate_146ac(unsigned char stack[static 72], uint32_t d4ea_a0)',
                'uint32_t a0 = (uint32_t)((uintmax_t)d4ea_a0 & UINT32_C(1023));',
                'uint32_t a5 = (uint32_t)((uintmax_t)a0 << 18);',
                'uint32_t word = (uint32_t)stack[68];', 'word |= (uint32_t)((uintmax_t)stack[69] << 8);',
                'word |= (uint32_t)((uintmax_t)stack[70] << 16);', 'word |= (uint32_t)((uintmax_t)stack[71] << 24);',
                'uint32_t a4 = UINT32_C(0xf003ffff);', 'word &= a4;', 'a0 = word | a5;',
                'stack[68] = (unsigned char)a0;', 'stack[69] = (unsigned char)((uintmax_t)a0 >> 8);',
                'stack[70] = (unsigned char)((uintmax_t)a0 >> 16);', 'stack[71] = (unsigned char)((uintmax_t)a0 >> 24);',
                'struct candidate_146ac_result result = { a0, a4, a5 };', 'return result;']
    stripped = [re.sub(r'/\*.*?\*/', '', line).strip() for line in lines]
    positions = [stripped.index(x) for x in required]
    need(positions == sorted(set(positions)), 'candidate order')
    need(not re.search(r'\b(?:asm|__asm__|__attribute__|__builtin_\w+)\b', s), 'non-ISO extension')


def check_source(data):
    s = data.decode('ascii')
    expected = ['andi a0, a0, 1023', 'slli a5, a0, 18', 'c.lwsp a0, 68(sp)',
                'lui a4, 0xf0040', 'c.addi a4, -1', 'c.and a0, a4',
                'c.or a0, a5', 'c.swsp a0, 68(sp)', 'jal ra, tsl9_dispatch21_leaf_d472']
    instructions = re.findall(r'"([^"\n]*)\\n"', s)
    need(instructions.count('.Ldispatch21:') == 1, 'source label')
    start = instructions.index('.Ldispatch21:') + 1
    need(instructions[start:start + len(expected)] == expected, 'source instruction structure')


def rejected(fn):
    try:
        fn()
    except (ValueError, UnicodeError):
        return
    raise ValueError('negative unexpectedly accepted')


def verify_inputs(paths=None, force_false=False):
    paths = paths or (BIN, SOURCE, CANDIDATE, SNAPSHOT)
    before = {}
    errors = []
    try:
        for path in paths:
            try:
                before[path] = path.read_bytes()
            except Exception as exc:
                errors.append(f'pre {path}: {exc}')
        if not errors:
            b, source, candidate, snapshot = (before[p] for p in paths)
            need(len(b) == 76800 and hashlib.sha256(b).hexdigest() == BIN_SHA, 'BIN identity')
            need(hashlib.sha256(source).hexdigest() == SOURCE_SHA, 'source identity')
            need(snapshot == source, 'source snapshot mismatch')
            need(hashlib.sha256(candidate).hexdigest() == CANDIDATE_SHA, 'candidate identity')
            need(not force_false, 'forced global failure')
            check_raw(b[0x146a8 - 0x8000:0x146c6 - 0x8000])
            check_source(source)
            check_candidate(candidate)
            mutated = bytearray(RAW); mutated[6] ^= 1
            rejected(lambda: check_raw(bytes(mutated)))
            rejected(lambda: need(decode(bytes(mutated), 0x146a8) == EXPECTED, 'decoded mutation'))
            for old, new in [(b'andi a0, a0, 1023', b'andi a0, a0, 1022'),
                             (b'c.swsp a0, 68(sp)', b'c.swsp a0, 72(sp)'),
                             (b'jal ra, tsl9_dispatch21_leaf_d472', b'jal ra, wrong_leaf')]:
                need(old in source, 'mutation anchor missing')
                rejected(lambda: check_source(source.replace(old, new, 1)))
            rejected(lambda: check_candidate(candidate.replace(b'0xf003ffff', b'0xf003fffe')))
    except Exception as exc:
        errors.append(str(exc))
    finally:
        for path in paths:
            try:
                after = path.read_bytes()
                if path not in before or after != before[path]:
                    errors.append(f'input changed or unavailable before: {path}')
            except Exception as exc:
                errors.append(f'post {path}: {exc}')
    return errors


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if any(arg not in ('--force', '--force-false') for arg in argv) or len(argv) != len(set(argv)):
        print(json.dumps({'passed': False, 'error': 'unknown or duplicate arguments'}))
        return 1
    errors = verify_inputs(force_false='--force-false' in argv)
    # Static checks cannot establish the full equivalence required by ALL.
    print(json.dumps({'passed': False, 'static_checks_passed': not errors,
                      'errors': errors, 'reason': 'ALL equivalence not established by static evidence'}))
    return 1


if __name__ == '__main__':
    sys.exit(main())
