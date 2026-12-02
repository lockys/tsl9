#!/usr/bin/env python3
"""Static evidence only; no compilation, candidate execution or target simulation."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SRC = 'src/native/receive/transport_frame.c'
CANDIDATE = Path(__file__).with_name('candidate.c')
PINS = {BIN: '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
        SRC: '6908f14f0fc37e6491cdcd043a909059117eee04a0e15cf0013fda2950a119e8'}
NODE = b'''REGION void tsl9_filter_external_8a56(void)
{
    register uint32_t limit __asm__("a5") = 1039;
    __asm__ volatile(".Ltransport_large:\\nbltu a5, a3, .Ltransport_large\\n"
                     ".reloc .-4, R_RISCV_BRANCH, tsl9_transport_bare_return_8b6c\\n"
                     : : "r"(limit) : "memory");
    __builtin_unreachable();
}'''
CANDIDATE_FORM = b'''#include <limits.h>
#include <stdint.h>

#if CHAR_BIT != 8
#error "This candidate requires 8-bit bytes"
#endif

enum branch_result { FALLTHROUGH, TAKEN };

struct branch_output {
    uint32_t a5;
    enum branch_result branch;
};

struct branch_output candidate(uint32_t a3)
{
    struct branch_output result;
    result.a5 = UINT32_C(1039);
    result.branch = (uintmax_t)result.a5 < (uintmax_t)a3 ? TAKEN : FALLTHROUGH;
    return result;
}
'''

def require(ok, message):
    if not ok:
        raise ValueError(message)

def signed(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value

def decode(raw, pc):
    require(len(raw) == 4, 'instruction length')
    w = int.from_bytes(raw, 'little')
    op, rd, f, rs1, rs2 = w & 127, (w >> 7) & 31, (w >> 12) & 7, (w >> 15) & 31, (w >> 20) & 31
    if op == 0x13 and f == 0:
        return ('addi', rd, rs1, signed(w >> 20, 12))
    if op == 0x63 and f == 6:
        imm = ((w >> 31) << 12) | (((w >> 7) & 1) << 11) | (((w >> 25) & 63) << 5) | (((w >> 8) & 15) << 1)
        imm = signed(imm, 13)
        return ('bltu', rs1, rs2, imm, pc + imm)
    raise ValueError('unsupported instruction')

def validate(data, source, candidate):
    require(len(data) == 76800, 'BIN length')
    window = data[0x8a56 - 0x8000:0x8a5e - 0x8000]
    require(len(window) == 8, 'window bounds')
    first = decode(window[:4], 0x8a56)
    branch = decode(window[4:], 0x8a5a)
    require(first == ('addi', 15, 0, 1039), 'addi fields')
    require(branch == ('bltu', 15, 13, 274, 0x8b6c), 'bltu fields')
    require(window == bytes.fromhex('9307f04063e9d710'), 'exact bytes')
    require(source.replace(b'\r\n', b'\n').count(NODE) == 1, 'formal source structure')
    require(candidate.replace(b'\r\n', b'\n') == CANDIDATE_FORM, 'candidate structure')
    return {'base_assumed': '0x8000', 'window': window.hex(),
            'instructions': [{'pc': '0x8a56', 'fields': first}, {'pc': '0x8a5a', 'fields': branch}],
            'fallthrough': '0x8a5e', 'target': '0x8b6c',
            'semantic_rule': 'a5=1039; TAKEN iff unsigned a3 > 1039',
            'note': 'formal relocation and semantic C candidate are not a compiled branch-code equivalence proof'}

def run(args=()):
    before, pre, post, errors = {}, {}, {}, []
    for name, pin in PINS.items():
        try:
            before[name] = (ROOT / name).read_bytes()
            pre[name] = hashlib.sha256(before[name]).hexdigest()
            require(pre[name] == pin, 'pre pin: ' + name)
        except Exception as exc:
            errors.append('pre: ' + str(exc))
    evidence = None
    try:
        require(not args, 'arguments unsupported')
        require(not errors, 'pre snapshot failed')
        evidence = validate(before[BIN], before[SRC], CANDIDATE.read_bytes())
    except Exception as exc:
        errors.append(str(exc))
    finally:
        for name, pin in PINS.items():
            try:
                raw = (ROOT / name).read_bytes()
                post[name] = hashlib.sha256(raw).hexdigest()
                require(post[name] == pin and name in before and raw == before[name], 'post pin/drift: ' + name)
            except Exception as exc:
                errors.append('post: ' + str(exc))
    return {'passed': False, 'static_checks_passed': not errors, 'pre': pre, 'post': post,
            'errors': errors, 'evidence': evidence if not errors else None,
            'compiled': False, 'executed': False}

if __name__ == '__main__':
    try:
        print(json.dumps(run(sys.argv[1:]), indent=2))
    except Exception as exc:
        print(json.dumps({'passed': False, 'static_checks_passed': False, 'errors': [str(exc)]}))
    sys.exit(1)
