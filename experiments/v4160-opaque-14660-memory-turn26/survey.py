"""Bounded offline RV32 bit decoding; never execute the input."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PIN = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
SOURCE = ROOT / 'src/native/receive/ota_dispatch_14636.inc'
SOURCE_PIN = 'a2409d505e920de9ebd7606e9f2461e27039f0f8720aaf40c7587d6c151d0d7e'
BASE, START, END = 0x8000, 0x14660, 0x1467a
# Local reference transcription, not an independent oracle: pc, raw, length, operation, rd, rs1, rs2, immediate.
EXPECTED = (
 (0x14660,0x02a14783,4,'lbu',15,2,None,42),
 (0x14664,0x02914703,4,'lbu',14,2,None,41),
 (0x14668,0x1050,2,'addi',12,2,None,36),
 (0x1466a,0x07a2,2,'slli',15,15,None,8),
 (0x1466c,0x8fd9,2,'or',15,15,14,None),
 (0x1466e,0x458d,2,'addi',11,0,None,3),
 (0x14670,0x4505,2,'addi',10,0,None,1),
 (0x14672,0x04f11023,4,'sh',None,2,15,64),
 (0x14676,0xc33f30ef,4,'jal',1,None,None,-50126),
)
# pc, direction, width in bytes, base, register, displacement
EXPECTED_MEMORY = ((0x14660,'read',1,2,15,42), (0x14664,'read',1,2,14,41),
                   (0x14672,'write',2,2,15,64))

class Unsupported(ValueError):
    pass

def require(condition, message):
    if not condition:
        raise ValueError(message)

def sign(n, bits):
    return n - (1 << bits) if n & (1 << (bits - 1)) else n

def decode(data, pc, base):
    off = pc - base
    if pc & 1 or off < 0 or off + 2 > len(data):
        raise Unsupported('unaligned or truncated')
    h = int.from_bytes(data[off:off+2], 'little')
    size, raw, op, rd, a, b, imm = 2, h, None, None, None, None, None
    q, f = h & 3, h >> 13
    if q != 3:
        r, s = (h >> 7) & 31, (h >> 2) & 31
        if q == 0 and f == 0:
            imm = ((h >> 7 & 15) << 6) | ((h >> 11 & 3) << 4) | ((h >> 5 & 1) << 3) | ((h >> 6 & 1) << 2)
            if not imm:
                raise Unsupported('reserved addi4spn')
            op, rd, a = 'addi', 8 + (h >> 2 & 7), 2
        elif q == 2 and f == 0 and r and not h & 0x1000:
            op, rd, a, imm = 'slli', r, r, s
        elif q == 1 and f == 2 and r:
            op, rd, a, imm = 'addi', r, 0, sign(((h >> 12 & 1) << 5) | s, 6)
        elif q == 1 and f == 4 and (h >> 10 & 3) == 3 and not h & 0x1000 and (h >> 5 & 3) == 2:
            op, rd, a, b = 'or', 8 + (h >> 7 & 7), 8 + (h >> 7 & 7), 8 + (h >> 2 & 7)
        else:
            raise Unsupported('compressed opcode')
    else:
        if h & 31 == 31 or off + 4 > len(data):
            raise Unsupported('long or truncated')
        size = 4
        raw = int.from_bytes(data[off:off+4], 'little')
        opcode, f3 = raw & 127, raw >> 12 & 7
        if opcode == 3 and f3 == 4:
            op, rd, a, imm = 'lbu', raw >> 7 & 31, raw >> 15 & 31, sign(raw >> 20, 12)
        elif opcode == 0x23 and f3 == 1:
            op, a, b = 'sh', raw >> 15 & 31, raw >> 20 & 31
            imm = sign((raw >> 25 << 5) | (raw >> 7 & 31), 12)
        elif opcode == 0x6f:
            op, rd = 'jal', raw >> 7 & 31
            imm = sign((raw >> 31 << 20) | ((raw >> 12 & 255) << 12) | ((raw >> 20 & 1) << 11) | ((raw >> 21 & 1023) << 1), 21)
        elif opcode == 0x63 and f3 == 0:
            op, a, b = 'beq', raw >> 15 & 31, raw >> 20 & 31
            imm = sign((raw >> 31 << 12) | ((raw >> 7 & 1) << 11) | ((raw >> 25 & 63) << 5) | ((raw >> 8 & 15) << 1), 13)
        else:
            raise Unsupported('standard opcode')
    return (pc, raw, size, op, rd, a, b, imm)

def walk(data, start, end, base):
    listing = []
    pc = start
    while pc < end:
        i = decode(data[:end-base], pc, base)
        listing.append(i)
        pc += i[2]
        if i[3] in ('jal', 'beq'):
            require(pc == end, 'early control transfer')
            break
    require(pc == end, 'window boundary')
    return tuple(listing)

def memory(listing):
    result = []
    for pc, raw, size, op, rd, a, b, imm in listing:
        if op == 'lbu':
            result.append((pc, 'read', 1, a, rd, imm))
        elif op == 'sh':
            result.append((pc, 'write', 2, a, b, imm))
    return tuple(result)

def survey(data):
    listing = walk(data, START, END, BASE)
    require(listing == EXPECTED, 'instruction ledger mismatch')
    accesses = memory(listing)
    require(accesses == EXPECTED_MEMORY, 'memory ledger mismatch')
    require(all(i[4] != 2 for i in listing), 'sp modified')
    return {'instructions': [dict(zip(('pc','raw','length','op','rd','rs1','rs2','imm'), i),
                                 memory=('read' if i[3]=='lbu' else 'write' if i[3]=='sh' else 'none')) for i in listing],
            'memory': [dict(pc=pc, access=direction, width_bytes=width, base=base, register=reg,
                            immediate=imm, stack_address='entry_sp + %d' % imm if base == 2 else 'unknown')
                       for pc, direction, width, base, reg, imm in accesses],
            'assumptions': ['prior unknown callee returns to 0x14660 and preserves sp'],
            'unknowns': ['call target effects, arbitrary memory modifications and caller-saved registers',
                         'all values, address validity, reachability and return behavior'],
            'boundary': 'call at 0x14676; target not analyzed'}

def hash_bytes(data):
    return hashlib.sha256(data).hexdigest()

def main():
    result, error, before, source_before = None, None, None, None
    try:
        before = hash_bytes(BIN.read_bytes())
        source_before = hash_bytes(SOURCE.read_bytes())
        require(before == PIN, 'BIN pre-pin')
        require(source_before == SOURCE_PIN, 'source pre-pin')
        data = BIN.read_bytes()
        require(hash_bytes(data) == PIN, 'BIN snapshot pin')
        result = survey(data)
    except (OSError, ValueError):
        error = 'input or verification failure'
    finally:
        after, source_after = None, None
        for path, pin, initial in ((BIN, PIN, before), (SOURCE, SOURCE_PIN, source_before)):
            try:
                final = hash_bytes(path.read_bytes())
                if path == BIN:
                    after = final
                else:
                    source_after = final
                if initial != pin or final != pin:
                    error = 'input or verification failure'
            except OSError:
                error = 'input or verification failure'
    if error:
        print(json.dumps({'bounded_passed': False, 'passed': False, 'error': error}))
    else:
        print(json.dumps({'bounded_passed': True, 'passed': False, 'bin_sha256_before': before,
                          'bin_sha256_after': after, 'source_sha256_before': source_before,
                          'source_sha256_after': source_after, **result}, indent=2))
    return 1

if __name__ == '__main__':
    raise SystemExit(main())
