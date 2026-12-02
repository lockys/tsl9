#!/usr/bin/env python3
"""Static raw-field checks only: no target execution, C compilation or simulation."""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SRC = ROOT / 'src/native/receive/ota_ae_140dc.inc'
C = HERE / 'candidate.c'
PIN = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'

def need(ok, why):
    if not ok:
        raise ValueError(why)

def snapshot():
    result = {}
    for p in (BIN, SRC, C, Path(__file__).resolve()):
        try:
            b = p.read_bytes()
            result[str(p.relative_to(ROOT))] = {'size': len(b), 'sha256': hashlib.sha256(b).hexdigest()}
        except Exception as e:
            result[str(p)] = {'error': str(e)}
    return result

def sx(x, n):
    return x - (1 << n) if x & (1 << (n - 1)) else x

def decode(data, pc):
    i = pc - 0x8000
    need(i >= 0 and i + 2 <= len(data), 'bounds')
    h = int.from_bytes(data[i:i+2], 'little')
    if h & 3 != 3:
        if h & 0xe003 == 0xe001:  # c.bnez
            imm = ((h >> 12 & 1) << 8) | ((h >> 10 & 3) << 3) | ((h >> 5 & 3) << 6) | ((h >> 3 & 3) << 1) | ((h >> 2 & 1) << 5)
            return ('bnez', 8 + (h >> 7 & 7), pc + sx(imm, 9), 2)
        if h & 0xf003 == 0x8002 and h >> 12 & 1 == 0:
            return ('mv', h >> 7 & 31, h >> 2 & 31, 2)
        raise ValueError('unsupported compressed')
    need(i + 4 <= len(data), 'truncated')
    w = int.from_bytes(data[i:i+4], 'little')
    op, rd, f, rs1, rs2 = w & 127, w >> 7 & 31, w >> 12 & 7, w >> 15 & 31, w >> 20 & 31
    if op == 0x13 and f in (0, 7):
        return ('addi' if f == 0 else 'andi', rd, rs1, sx(w >> 20, 12), 4)
    if op == 0x63 and f in (0, 1):
        imm = ((w >> 31) << 12) | ((w >> 7 & 1) << 11) | ((w >> 25 & 63) << 5) | ((w >> 8 & 15) << 1)
        return ('beq' if f == 0 else 'bne', rs1, rs2, pc + sx(imm, 13), 4)
    if op == 0x6f:
        imm = ((w >> 31) << 20) | ((w >> 12 & 255) << 12) | ((w >> 20 & 1) << 11) | ((w >> 21 & 1023) << 1)
        return ('jal', rd, pc + sx(imm, 21), 4)
    raise ValueError('unsupported word')

EXPECTED = [(0x140dc, ('addi',15,0,0xad,4)), (0x140e0, ('beq',11,15,0x1417a,4)),
 (0x140e4, ('addi',15,0,0xae,4)), (0x140e8, ('bne',11,15,0x140ba,4)),
 (0x140ec, ('andi',11,13,255,4)), (0x140f0, ('mv',10,12,2)),
 (0x140f2, ('jal',1,0x92f2,4)), (0x140f6, ('bnez',10,0x14098,2))]

def instructions(data):
    for pc, expected in EXPECTED:
        actual = decode(data, pc)
        need(actual == expected, 'decode at %x: %r != %r' % (pc, actual, expected))

def guard(text):
    # C translation phase 2 precedes comment removal; reject splices everywhere.
    need(not re.search(r'\\\r?\n', text), 'C line splice')
    # Closed structural grammar: only the declared pure function is accepted.
    text = re.sub(r'/\*.*?\*/', '', text, flags=re.S)
    tokens = re.findall(r'UINT32_C|[A-Za-z_][A-Za-z_0-9]*|0x[0-9a-fA-F]+|[0-9]+u?|==|!=|[^\s]', text)
    expected = '''# include < stdint . h > typedef enum { PATH_AD , PATH_OTHER , PATH_AE_CALL , PATH_AE_NONZERO , PATH_AE_ZERO } path_t ; typedef struct { path_t path ; uint32_t pc , a0 , a1 ; } result_t ; result_t prefix ( uint32_t a1 , uint32_t a2 , uint32_t a3 , uint32_t phase2 , uint32_t call_return ) { result_t r = { PATH_OTHER , UINT32_C ( 0x140ba ) , 0u , 0u } ; if ( a1 == UINT32_C ( 0xad ) ) { r . path = PATH_AD ; r . pc = UINT32_C ( 0x1417a ) ; } else if ( a1 == UINT32_C ( 0xae ) ) { r . path = PATH_AE_CALL ; r . pc = UINT32_C ( 0x92f2 ) ; r . a0 = a2 ; r . a1 = a3 & UINT32_C ( 0xff ) ; if ( phase2 == 1u ) { r . path = call_return != 0u ? PATH_AE_NONZERO : PATH_AE_ZERO ; r . pc = call_return != 0u ? UINT32_C ( 0x14098 ) : UINT32_C ( 0x140f8 ) ; } } return r ; }'''
    need(tokens == expected.split(), 'C structural/unsigned/phase2 guard')

def reject(fn, label):
    try:
        fn()
    except ValueError:
        return
    raise ValueError('negative control accepted: ' + label)

def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    before = snapshot()
    errors = []
    checks = []
    try:
        need(not argv, 'unknown arguments: ' + ' '.join(argv))
        data = BIN.read_bytes()
        need(hashlib.sha256(data).hexdigest() == PIN and len(data) == 76800, 'identity')
        source = SRC.read_text(encoding='utf-8')
        for s in ('li a5, 0xad', 'beq a1, a5, .Lae+0x9e', 'li a5, 0xae', 'bne a1, a5, .Lae-0x22', 'andi a1, a3, 0xff', 'mv a0, a2', 'jal ra, tsl9_ota_entry_92f2', 'c.bnez a0, .Lae-0x44'):
            need(s in source, 'source marker: ' + s)
        instructions(data)
        checks.append('identity, source markers, raw decoded fields and targets')
        # Mutations act on decoder bits after the independent identity check.
        for pc, bit in ((0x140dc,20), (0x140e0,8), (0x140e4,20), (0x140e8,8), (0x140ec,20), (0x140f0,2), (0x140f2,21), (0x140f6,3)):
            altered = bytearray(data); offset = pc - 0x8000 + bit // 8
            altered[offset] ^= 1 << (bit % 8)
            reject(lambda: instructions(altered), hex(pc))
        checks.append('eight instruction-bit negative controls')
        c = C.read_text(encoding='utf-8'); guard(c)
        for old, new in (('uint32_t a1', 'int32_t a1'), ('phase2 == 1u', 'phase2 != 1u'), ('call_return != 0u', 'call_return == 0u'), ('0xff', '0x7f')):
            need(old in c, 'control anchor'); reject(lambda: guard(c.replace(old, new, 1)), old)
        checks.append('closed C structure and four negative controls')
    except Exception as e:
        errors.append('%s: %s' % (type(e).__name__, e))
    finally:
        after = snapshot()
        if before != after:
            errors.append('input snapshots changed')
        if any('error' in v for v in before.values()) or any('error' in v for v in after.values()):
            errors.append('snapshot read failure')
        result = {'passed': False, 'local_checks_passed': not errors, 'checks': checks, 'errors': errors, 'snapshots': {'before': before, 'after': after}, 'python_optimized': bool(sys.flags.optimize)}
        print(json.dumps(result, indent=2))
    return 1

if __name__ == '__main__':
    sys.exit(main())
