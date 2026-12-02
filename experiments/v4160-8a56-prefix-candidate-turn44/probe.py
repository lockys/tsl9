#!/usr/bin/env python3
"""Read-only static window validation; not an execution or equivalence proof."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SRC = 'src/native/receive/transport_frame.c'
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

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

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

def validate(data, source):
    require(len(data) == 76800, 'BIN length')
    window = data[0x8a56 - 0x8000:0x8a5e - 0x8000]
    require(len(window) == 8, 'window bounds')
    first, branch = decode(window[:4], 0x8a56), decode(window[4:], 0x8a5a)
    require(first == ('addi', 15, 0, 1039), 'prefix semantics')
    require(branch == ('bltu', 15, 13, 274, 0x8b6c), 'branch boundary semantics')
    require(window == bytes.fromhex('9307f04063e9d710'), 'window bytes')
    normalized = source.replace(b'\r\n', b'\n')
    require(normalized.count(NODE) == 1, 'formal source entry node')
    return {'base_assumed': '0x8000', 'prefix': {'pc': '0x8a56', 'bytes': window[:4].hex(), 'fields': first},
            'excluded_branch': {'pc': '0x8a5a', 'bytes': window[4:].hex(), 'fields': branch},
            'formal_source': SRC, 'formal_branch': 'bltu a5,a3, relocation to 0x8b6c; BIN decodes as bltu x15,x13; compiler equivalence not established'}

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
        evidence = validate(before[BIN], before[SRC])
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
            'errors': errors, 'evidence': evidence if not errors else None}

if __name__ == '__main__':
    try:
        print(json.dumps(run(sys.argv[1:]), indent=2))
    except Exception as exc:
        print(json.dumps({'passed': False, 'static_checks_passed': False, 'errors': [str(exc)]}))
    sys.exit(1)
