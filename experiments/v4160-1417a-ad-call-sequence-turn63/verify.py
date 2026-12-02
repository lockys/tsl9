#!/usr/bin/env python3
"""Static field verification; no execution of candidate or target."""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
C = HERE / 'candidate.c'
INPUTS = (BIN, C, Path(__file__).resolve(), HERE / 'test_verify.py', HERE / 'README.md')
PIN = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
C_PIN = '55b05b3f37fd54517b78e1b205d5ae4cede812f0c8bf9e318dff82540a4024a9'

def need(ok, message):
    if not ok:
        raise ValueError(message)

def digest(b):
    return hashlib.sha256(b).hexdigest()

def snapshot():
    result = {}
    for p in INPUTS:
        try:
            b = p.read_bytes()
            result[str(p.relative_to(ROOT))] = {'size': len(b), 'sha256': digest(b)}
        except Exception as exc:
            result[str(p)] = {'error': str(exc)}
    return result

def sx(x, n):
    return x - (1 << n) if x & (1 << (n - 1)) else x

def decode(data, pc):
    i = pc - 0x8000
    need(i >= 0 and i + 2 <= len(data), 'bounds')
    h = int.from_bytes(data[i:i+2], 'little')
    if h & 3 != 3:
        if h & 0xe003 == 0xc001:
            imm = ((h >> 12 & 1) << 8) | ((h >> 10 & 3) << 3) | ((h >> 5 & 3) << 6) | ((h >> 3 & 3) << 1) | ((h >> 2 & 1) << 5)
            return ('beqz', 8 + (h >> 7 & 7), pc + sx(imm, 9), 2)
        if h & 0xe003 == 0xa001:
            imm = ((h >> 12 & 1) << 11) | ((h >> 11 & 1) << 4) | ((h >> 9 & 3) << 8) | ((h >> 8 & 1) << 10) | ((h >> 7 & 1) << 6) | ((h >> 6 & 1) << 7) | ((h >> 3 & 7) << 1) | ((h >> 2 & 1) << 5)
            return ('j', pc + sx(imm, 12), 2)
        if h & 0xe003 == 0x4001:
            return ('li', h >> 7 & 31, sx(((h >> 12 & 1) << 5) | (h >> 2 & 31), 6), 2)
        if h & 0xf003 == 0x8002 and not (h >> 12 & 1):
            return ('mv', h >> 7 & 31, h >> 2 & 31, 2)
        raise ValueError('unsupported compressed')
    need(i + 4 <= len(data), 'truncated')
    w = int.from_bytes(data[i:i+4], 'little')
    op, rd, f, rs1 = w & 127, w >> 7 & 31, w >> 12 & 7, w >> 15 & 31
    if op == 0x17:
        return ('auipc', rd, sx(w & 0xfffff000, 32), 4)
    if op == 0x13 and f in (0, 7):
        return ('addi' if f == 0 else 'andi', rd, rs1, sx(w >> 20, 12), 4)
    if op == 0x63 and f == 1:
        imm = ((w >> 31) << 12) | ((w >> 7 & 1) << 11) | ((w >> 25 & 63) << 5) | ((w >> 8 & 15) << 1)
        return ('bne', rs1, w >> 20 & 31, pc + sx(imm, 13), 4)
    if op == 0x6f:
        imm = ((w >> 31) << 20) | ((w >> 12 & 255) << 12) | ((w >> 20 & 1) << 11) | ((w >> 21 & 1023) << 1)
        return ('jal', rd, pc + sx(imm, 21), 4)
    raise ValueError('unsupported word')

EXPECTED = [(0x1417a, ('andi',11,13,255,4)), (0x1417e, ('mv',10,12,2)),
 (0x14180, ('jal',1,0x92f2,4)), (0x14184, ('bne',10,0,0x14098,4)),
 (0x14188, ('auipc',10,0,4)), (0x1418c, ('addi',10,10,-512,4)),
 (0x14190, ('jal',1,0x90b0,4)), (0x14194, ('jal',1,0x81aa,4)),
 (0x14198, ('beqz',10,0x141a0,2)), (0x1419a, ('li',10,0,2)),
 (0x1419c, ('jal',1,0x9ef0,4)), (0x141a0, ('addi',11,0,173,4)),
 (0x141a4, ('mv',10,9,2)), (0x141a6, ('jal',1,0x1400c,4)),
 (0x141aa, ('j',0x14098,2))]

def instructions(data):
    for pc, expected in EXPECTED:
        actual = decode(data, pc)
        need(actual == expected, 'decode %x: %r != %r' % (pc, actual, expected))

# Closed token contract, independent of the candidate file and its byte pin.
STRUCTURE = b'''#include <stdint.h>
typedef struct { uint32_t known, value; } word;
typedef struct { uint32_t phase, s1, a2, a3; } state;
typedef struct { uint32_t target, resume; word a0, a1; } event;
event next(state *s, uint32_t returned_a0) {
 event e = { 0u, 0u, { 0u, 0u }, { 0u, 0u } };
 if (s->phase == 0u) {
  e.target = UINT32_C(0x92f2); e.resume = UINT32_C(0x14184);
  e.a0.known = 1u; e.a0.value = s->a2;
  e.a1.known = 1u; e.a1.value = s->a3 & UINT32_C(0xff);
  s->phase = 1u;
 } else if (s->phase == 1u && returned_a0 == 0u) {
  e.target = UINT32_C(0x90b0); e.resume = UINT32_C(0x14194);
  e.a0.known = 1u; e.a0.value = UINT32_C(0x13f88);
  s->phase = 2u;
 } else if (s->phase == 2u) {
  e.target = UINT32_C(0x81aa); e.resume = UINT32_C(0x14198);
  s->phase = 3u;
 } else if (s->phase == 3u && returned_a0 != 0u) {
  e.target = UINT32_C(0x9ef0); e.resume = UINT32_C(0x141a0);
  e.a0.known = 1u; e.a0.value = 0u;
  s->phase = 4u;
 } else if (s->phase == 4u || (s->phase == 3u && returned_a0 == 0u)) {
  e.target = UINT32_C(0x1400c); e.resume = UINT32_C(0x141aa);
  e.a0.known = 1u; e.a0.value = s->s1;
  e.a1.known = 1u; e.a1.value = UINT32_C(0xad);
  s->phase = 5u;
 } else if (s->phase == 1u) { s->phase = 5u; }
 return e;
}'''
TOKEN = re.compile(rb'(?P<skip>\s+|/\*.*?\*/|//[^\r\n]*)|(?P<token>[A-Za-z_][A-Za-z_0-9]*|0[xX][0-9A-Fa-f]+[uU]?|[0-9]+[uU]?|->|==|!=|&&|\|\||[{}();,.=*&#<>])', re.DOTALL)

def tokens(data):
    need(not re.search(rb'\\\r?\n', data), 'C line splice')
    result = []
    pos = 0
    while pos < len(data):
        match = TOKEN.match(data, pos)
        need(match is not None, 'unsupported C token')
        if match.group('token') is not None:
            result.append(match.group('token'))
        pos = match.end()
    return result

def structural_guard(data):
    need(tokens(data) == tokens(STRUCTURE), 'candidate structural mismatch')

def candidate_pin(data):
    need(digest(data) == C_PIN, 'candidate content mismatch')

def guard(data):
    structural_guard(data)
    candidate_pin(data)

MUTATIONS = (
    (b's->phase == 1u && returned_a0 == 0u', b's->phase == 1u && returned_a0 != 0u'),
    (b's->phase == 3u && returned_a0 != 0u', b's->phase == 3u && returned_a0 == 0u'),
    (b's->phase == 3u && returned_a0 == 0u', b's->phase == 3u && returned_a0 != 0u'),
    (b'e.a0.value = s->a2', b'e.a0.value = s->a3'),
    (b'e.a1.value = s->a3', b'e.a1.value = s->a2'),
    (b'e.a0.value = s->s1', b'e.a0.value = s->a2'),
    (b'UINT32_C(0x13f88)', b'UINT32_C(0x13f89)'),
    (b'UINT32_C(0xad)', b'UINT32_C(0xae)'),
    (b's->phase = 2u', b's->phase = 3u'),
    (b's->phase == 4u ||', b's->phase == 2u ||'),
)

def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    before = snapshot()
    errors, checks = [], []
    try:
        need(not argv, 'unknown arguments')
        data = BIN.read_bytes()
        need(len(data) == 76800 and digest(data) == PIN, 'BIN identity')
        instructions(data)
        checks.append('pinned BIN and decoded fields/targets')
        for pc, expected in EXPECTED:
            mutated = bytearray(data)
            mutated[pc - 0x8000] ^= 4
            try:
                instructions(mutated)
            except ValueError:
                continue
            raise ValueError('decoder accepted mutation at %x' % pc)
        checks.append('direct decoder mutations')
        c = C.read_bytes()
        guard(c)
        for old, new in MUTATIONS:
            need(c.count(old) == 1, 'control anchor')
            try:
                structural_guard(c.replace(old, new, 1))
            except ValueError:
                continue
            raise ValueError('candidate mutation accepted')
        for splice in (b'/* *\\\n/ int injected; /* */\n', b'/* *\\\r\n/ int injected; /* */\r\n'):
            try:
                structural_guard(splice + c)
            except ValueError as exc:
                need(str(exc) == 'C line splice', 'splice not rejected in phase 2')
                continue
            raise ValueError('splice accepted')
        checks.append('candidate independent exact pin, closed tokens, mutations and phase-2 splice controls')
    except Exception as exc:
        errors.append('%s: %s' % (type(exc).__name__, exc))
    finally:
        after = snapshot()
        if before != after:
            errors.append('inputs changed')
        if any('error' in v for v in list(before.values()) + list(after.values())):
            errors.append('snapshot failure')
        print(json.dumps({'passed': False, 'local_checks_passed': not errors, 'checks': checks, 'errors': errors, 'snapshots': {'before': before, 'after': after}, 'python_optimized': bool(sys.flags.optimize)}, indent=2))
    return 1

if __name__ == '__main__':
    sys.exit(main())
