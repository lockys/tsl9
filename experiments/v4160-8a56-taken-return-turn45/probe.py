#!/usr/bin/env python3
"""Bounded read-only static evidence, not target execution."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SOURCE = ROOT / 'src/native/receive/transport_frame.c'
PINS = {BIN: '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
        SOURCE: '6908f14f0fc37e6491cdcd043a909059117eee04a0e15cf0013fda2950a119e8'}
ENTRY = b'''REGION void tsl9_filter_external_8a56(void)
{
    register uint32_t limit __asm__("a5") = 1039;
    __asm__ volatile(".Ltransport_large:\\nbltu a5, a3, .Ltransport_large\\n"
                     ".reloc .-4, R_RISCV_BRANCH, tsl9_transport_bare_return_8b6c\\n"
                     : : "r"(limit) : "memory");
    __builtin_unreachable();
}'''
LEAF = b'''FRAME void tsl9_transport_bare_return_8b6c(void)
{
    __asm__ volatile("ret\\n");
}'''


def need(condition, message):
    if not condition:
        raise ValueError(message)


def sign(n, bits):
    return n - (1 << bits) if n & (1 << (bits - 1)) else n


def decode(raw, pc):
    need(len(raw) >= 2, 'truncated instruction')
    h = int.from_bytes(raw[:2], 'little')
    if h & 3 != 3:
        if h & 0xf07f == 0x8002:
            rs = (h >> 7) & 31
            need(rs != 0, 'reserved c.jr')
            return ('c.jr', rs, 2)
        raise ValueError('unsupported compressed instruction')
    need(h & 31 != 31, 'unsupported instruction length')
    need(len(raw) >= 4, 'truncated 32-bit instruction')
    w = int.from_bytes(raw[:4], 'little')
    op, f = w & 127, (w >> 12) & 7
    rs1, rs2 = (w >> 15) & 31, (w >> 20) & 31
    if op == 0x13 and f == 0:
        return ('addi', (w >> 7) & 31, rs1, sign(w >> 20, 12), 4)
    if op == 0x63 and f == 6:
        imm = ((w >> 31) << 12 | ((w >> 7) & 1) << 11 |
               ((w >> 25) & 63) << 5 | ((w >> 8) & 15) << 1)
        offset = sign(imm, 13)
        return ('bltu', rs1, rs2, offset, (pc + offset) & 0xffffffff, 4)
    raise ValueError('unsupported 32-bit instruction')


def return_address(x1):
    need(type(x1) is int and 0 <= x1 <= 0xffffffff, 'unsupported x1')
    return x1 & 0xfffffffe


def validate(data, source):
    need(len(data) == 76800, 'BIN length')
    source = source.replace(b'\r\n', b'\n')
    need(source.count(ENTRY) == 1, 'formal source entry')
    need(source.count(LEAF) == 1, 'formal source return function')
    rows = []
    for pc, expected in [(0x8a56, ('addi', 15, 0, 1039, 4)),
                         (0x8a5a, ('bltu', 15, 13, 274, 0x8b6c, 4)),
                         (0x8b6c, ('c.jr', 1, 2))]:
        offset = pc - 0x8000
        need(0 <= offset and offset + expected[-1] <= len(data), 'address bounds')
        raw = data[offset:offset + expected[-1]]
        actual = decode(raw, pc)
        need(actual == expected, 'instruction fields at %#x' % pc)
        rows.append({'pc': hex(pc), 'bytes': raw.hex(), 'fields': actual})
    return {'instructions': rows, 'condition': 'unsigned x13 > 1039',
            'taken_target_boundary': 'conditional on the branch being taken, 0x8b6c is the next instruction boundary; not an independently established original function boundary',
            'formal_source': {'entry': ENTRY.decode(), 'relocation_symbol': 'tsl9_transport_bare_return_8b6c', 'symbol_definition': LEAF.decode(),
                              'mapping': 'source relocation names this function; its linked address and generated code are not established here'},
            'x1_address_bits': {hex(x): hex(return_address(x)) for x in (0, 1, 0xffffffff)}}


def run(args=()):
    before, pre, post, errors = {}, {}, {}, []
    result = None
    for path, pin in PINS.items():
        try:
            raw = path.read_bytes()
            before[path] = raw
            pre[str(path)] = hashlib.sha256(raw).hexdigest()
            need(pre[str(path)] == pin, 'pre pin: ' + str(path))
        except Exception as exc:
            errors.append('pre: ' + str(exc))
    try:
        need(not args, 'arguments unsupported')
        if not errors:
            result = validate(before[BIN], before[SOURCE])
    except Exception as exc:
        errors.append('validation: ' + str(exc))
    finally:
        for path, pin in PINS.items():
            try:
                raw = path.read_bytes()
                post[str(path)] = hashlib.sha256(raw).hexdigest()
                if post[str(path)] != pin:
                    errors.append('post pin: ' + str(path))
                if path not in before:
                    errors.append('missing pre: ' + str(path))
                elif raw != before[path]:
                    errors.append('post drift: ' + str(path))
            except Exception as exc:
                errors.append('post: ' + str(exc))
    return {'passed': False, 'static_checks_passed': not errors, 'errors': errors,
            'pre': pre, 'post': post, 'evidence': result if not errors else None,
            'execution': False, 'hardware': False}


if __name__ == '__main__':
    try:
        print(json.dumps(run(sys.argv[1:]), indent=2))
    except Exception as exc:
        print(json.dumps({'passed': False, 'static_checks_passed': False, 'errors': [str(exc)]}))
    sys.exit(1)
