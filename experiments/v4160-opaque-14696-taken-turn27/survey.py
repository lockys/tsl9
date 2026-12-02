"""Offline, bounded bit-field inspection of one conditional successor."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SOURCE = ROOT / 'src/native/receive/ota_dispatch_1467a.inc'
PIN = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
SOURCE_PIN = '74263d202b72215b9d8e917b6e5cd5e5d88081beb215300156cc10a7842d8b35'
BASE = 0x8000
FIELDS = ('pc', 'raw', 'length', 'op', 'rd', 'rs1', 'rs2', 'imm', 'target', 'load', 'store')

class Unsupported(ValueError):
    pass

def signed(v, bits):
    return v - (1 << bits) if v & (1 << (bits - 1)) else v

def decode(data, pc, base=BASE):
    off = pc - base
    if pc & 1 or off < 0 or off + 2 > len(data):
        raise Unsupported('unaligned or truncated')
    h = int.from_bytes(data[off:off + 2], 'little')
    r = dict(pc=pc, raw=h, length=2, op=None, rd=None, rs1=None, rs2=None,
             imm=None, target=None, load=False, store=False)
    q, f = h & 3, h >> 13
    if q != 3:
        rd = (h >> 7) & 31
        if q == 1 and f == 4 and (h >> 10) & 3 == 3 and (h >> 12) & 1 == 0 and (h >> 5) & 3 in (3,):
            r.update(op='c.and', rd=8 + ((h >> 7) & 7), rs1=8 + ((h >> 7) & 7), rs2=8 + ((h >> 2) & 7))
        elif q == 1 and f == 4 and (h >> 10) & 3 == 3 and (h >> 12) & 1 == 0 and (h >> 5) & 3 == 2:
            r.update(op='c.or', rd=8 + ((h >> 7) & 7), rs1=8 + ((h >> 7) & 7), rs2=8 + ((h >> 2) & 7))
        elif q == 2 and f == 0 and rd and not (h & 0x1000) and ((h >> 2) & 31):
            r.update(op='c.slli', rd=rd, rs1=rd, imm=(h >> 2) & 31)
        elif q == 2 and f == 2 and rd:
            r.update(op='c.lwsp', rd=rd, rs1=2,
                     imm=((h >> 12) & 1) << 5 | ((h >> 4) & 7) << 2 | ((h >> 2) & 3) << 6, load=True)
        elif q == 2 and f == 6:
            r.update(op='c.swsp', rs1=2, rs2=(h >> 2) & 31,
                     imm=((h >> 7) & 3) << 6 | ((h >> 9) & 15) << 2, store=True)
        else:
            raise Unsupported('unknown or invalid compressed instruction')
        return r
    if h & 31 == 31 or off + 4 > len(data):
        raise Unsupported('long or truncated instruction')
    w = int.from_bytes(data[off:off + 4], 'little')
    r.update(raw=w, length=4)
    opcode, rd, f3, rs1, rs2 = w & 127, (w >> 7) & 31, (w >> 12) & 7, (w >> 15) & 31, (w >> 20) & 31
    if opcode == 0x37:
        r.update(op='lui', rd=rd, imm=w & 0xfffff000)
    elif opcode == 0x13 and f3 == 0:
        r.update(op='addi', rd=rd, rs1=rs1, imm=signed(w >> 20, 12))
    elif opcode == 0x63 and f3 == 1:
        imm = signed(((w >> 31) & 1) << 12 | ((w >> 7) & 1) << 11 | ((w >> 25) & 63) << 5 | ((w >> 8) & 15) << 1, 13)
        r.update(op='bne', rs1=rs1, rs2=rs2, imm=imm, target=pc + imm)
    elif opcode == 0x6f:
        imm = signed(((w >> 31) & 1) << 20 | ((w >> 12) & 255) << 12 | ((w >> 20) & 1) << 11 | ((w >> 21) & 1023) << 1, 21)
        r.update(op='jal', rd=rd, imm=imm, target=pc + imm)
    else:
        raise Unsupported('unknown standard instruction')
    return r

def walk(data, pc=0x14696, base=BASE, limit=32):
    out = []
    for _ in range(limit):
        try:
            ins = decode(data, pc, base)
        except Unsupported as exc:
            return out, 'unsupported: ' + str(exc)
        out.append(ins)
        if ins['op'] in ('bne', 'jal'):
            return out, 'control transfer'
        pc += ins['length']
    return out, 'unsupported: instruction limit'

EXPECTED = [
    (0x14696, 0x4716, 2, 'c.lwsp', 14, 2, None, 68, None, True, False),
    (0x14698, 0xfffc06b7, 4, 'lui', 13, None, None, 0xfffc0000, None, False, False),
    (0x1469c, 0x0ff68693, 4, 'addi', 13, 13, None, 255, None, False, False),
    (0x146a0, 0x8f75, 2, 'c.and', 14, 14, 13, None, None, False, False),
    (0x146a2, 0x07a2, 2, 'c.slli', 15, 15, None, 8, None, False, False),
    (0x146a4, 0x8fd9, 2, 'c.or', 15, 15, 14, None, None, False, False),
    (0x146a6, 0xc2be, 2, 'c.swsp', None, 2, 15, 68, None, False, True),
    (0x146a8, 0xe43f80ef, 4, 'jal', 1, None, None, -29118, 0xd4ea, False, False),
]
BRANCH = (0x14682, 0x00e69a63, 4, 'bne', None, 13, 14, 20, 0x14696, False, False)

def check(ok, message):
    if not ok:
        raise ValueError(message)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def snapshot(path):
    return digest(path.read_bytes())

def survey(data):
    branch = decode(data, 0x14682)
    check(tuple(branch[k] for k in FIELDS) == BRANCH, 'branch mismatch')
    instructions, stop = walk(data)
    check(stop == 'control transfer' and [tuple(i[k] for k in FIELDS) for i in instructions] == EXPECTED, 'window or boundary mismatch')
    return dict(branch=branch, instructions=instructions, stop=stop,
                scope='Conditional static taken edge only; bytes may be data, reachability and branch outcome unproven. No runtime register, memory, ABI or callee behavior inferred.')

def snapshot_status(path, pin, label, previous=None):
    try:
        value = snapshot(path)
    except (OSError, ValueError):
        return None, label + ' snapshot failed'
    if value != pin or (previous is not None and value != previous):
        return value, label + ' pin mismatch'
    return value, None

def main():
    before, bin_pre_error = snapshot_status(BIN, PIN, 'BIN pre')
    source_before, source_pre_error = snapshot_status(SOURCE, SOURCE_PIN, 'source pre')
    result = None
    analysis_error = None
    if not (bin_pre_error or source_pre_error):
        try:
            data = BIN.read_bytes()
            check(digest(data) == PIN, 'BIN snapshot pin')
            result = survey(data)
        except (OSError, ValueError):
            analysis_error = 'analysis failed'
    after, bin_post_error = snapshot_status(BIN, PIN, 'BIN post', before)
    source_after, source_post_error = snapshot_status(SOURCE, SOURCE_PIN, 'source post', source_before)
    errors = (bin_pre_error, source_pre_error, analysis_error, bin_post_error, source_post_error)
    if any(errors):
        for error in errors:
            if error:
                print(error, file=sys.stderr)
        return 1
    output = dict(bounded_passed=True, passed=False, sha256_before=before,
                  sha256_after=after, source_sha256_before=source_before, source_sha256_after=source_after)
    output.update(result)
    print(json.dumps(output, indent=2))
    return 1

if __name__ == '__main__':
    raise SystemExit(main())
