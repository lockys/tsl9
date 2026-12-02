"""Static, bounded RV32 instruction inspection; this is not an emulator."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PIN = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE = 0x8000
FIELDS = ('pc', 'raw', 'length', 'op', 'rd', 'rs1', 'rs2', 'imm', 'target', 'memory')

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
             imm=None, target=None, memory=None)
    q, f, rd = h & 3, h >> 13, (h >> 7) & 31
    if q != 3:
        if q == 2 and f == 2 and rd:
            r.update(op='c.lwsp', rd=rd, rs1=2, imm=((h >> 12) & 1) << 5 | ((h >> 4) & 7) << 2 | ((h >> 2) & 3) << 6, memory='stack read')
        elif q == 2 and f == 6:
            r.update(op='c.swsp', rs1=2, rs2=(h >> 2) & 31, imm=((h >> 7) & 3) << 6 | ((h >> 9) & 15) << 2, memory='stack write')
        elif q == 1 and f == 0 and rd:
            r.update(op='c.addi', rd=rd, rs1=rd, imm=signed(((h >> 12) & 1) << 5 | ((h >> 2) & 31), 6))
        elif q == 1 and f == 4 and (h >> 10) & 3 == 3 and not (h & 0x1000) and (h >> 5) & 3 in (2, 3):
            reg = 8 + ((h >> 7) & 7)
            r.update(op='c.and' if (h >> 5) & 3 == 3 else 'c.or', rd=reg, rs1=reg, rs2=8 + ((h >> 2) & 7))
        else:
            raise Unsupported('unsupported compressed instruction')
        return r
    if h & 31 == 31 or off + 4 > len(data):
        raise Unsupported('long or truncated instruction')
    w = int.from_bytes(data[off:off + 4], 'little')
    r.update(raw=w, length=4)
    opcode, rd, f3, rs1 = w & 127, (w >> 7) & 31, (w >> 12) & 7, (w >> 15) & 31
    if opcode == 0x37:
        r.update(op='lui', rd=rd, imm=w & 0xfffff000)
    elif opcode == 0x13 and f3 == 7:
        r.update(op='andi', rd=rd, rs1=rs1, imm=signed(w >> 20, 12))
    elif opcode == 0x13 and f3 == 1 and w >> 25 == 0:
        r.update(op='slli', rd=rd, rs1=rs1, imm=(w >> 20) & 31)
    elif opcode == 0x6f:
        imm = signed(((w >> 31) & 1) << 20 | ((w >> 12) & 255) << 12 | ((w >> 20) & 1) << 11 | ((w >> 21) & 1023) << 1, 21)
        r.update(op='jal', rd=rd, imm=imm, target=pc + imm)
    else:
        raise Unsupported('unsupported standard instruction')
    return r

def walk(data, pc=0x146ac, base=BASE, limit=32):
    out = []
    for _ in range(limit):
        try:
            ins = decode(data, pc, base)
        except Unsupported as exc:
            return out, 'unsupported: ' + str(exc)
        out.append(ins)
        if ins['op'] == 'jal':
            return out, 'control transfer'
        pc += ins['length']
    return out, 'unsupported: instruction limit'

def digest(data):
    return hashlib.sha256(data).hexdigest()

def snapshot(path):
    return digest(path.read_bytes())

def check(ok, message):
    if not ok:
        raise ValueError(message)

CALL = (0x146a8, 0xe43f80ef, 4, 'jal', 1, None, None, -29118, 0xd4ea, None)
EXPECTED = [
    (0x146ac, 0x3ff57513, 4, 'andi', 10, 10, None, 1023, None, None),
    (0x146b0, 0x01251793, 4, 'slli', 15, 10, None, 18, None, None),
    (0x146b4, 0x4516, 2, 'c.lwsp', 10, 2, None, 68, None, 'stack read'),
    (0x146b6, 0xf0040737, 4, 'lui', 14, None, None, 0xf0040000, None, None),
    (0x146ba, 0x177d, 2, 'c.addi', 14, 14, None, -1, None, None),
    (0x146bc, 0x8d79, 2, 'c.and', 10, 10, 14, None, None, None),
    (0x146be, 0x8d5d, 2, 'c.or', 10, 10, 15, None, None, None),
    (0x146c0, 0xc2aa, 2, 'c.swsp', None, 2, 10, 68, None, 'stack write'),
    (0x146c2, 0xdb1f80ef, 4, 'jal', 1, None, None, -29264, 0xd472, None),
]

def survey(data):
    call = decode(data, 0x146a8)
    check(tuple(call[k] for k in FIELDS) == CALL, 'call mismatch')
    instructions, stop = walk(data)
    check(stop == 'control transfer' and [tuple(i[k] for k in FIELDS) for i in instructions] == EXPECTED, 'window mismatch')
    return dict(call=call, conditional_return_pc=0x146ac, instructions=instructions, stop=stop,
                scope='Static decoding only; no actual execution or reachability inferred. The callee may not return and may write memory or clobber registers; their values are unknown. Memory is stack-relative only when encoded directly relative to sp; other addresses are unresolved.')

def main():
    before = after = None
    error = False
    try:
        before = snapshot(BIN)
        check(before == PIN, 'pre pin')
        data = BIN.read_bytes()
        check(digest(data) == PIN, 'input pin')
        result = survey(data)
    except (OSError, ValueError):
        error = True
    try:
        after = snapshot(BIN)
        check(after == PIN and after == before, 'post pin')
    except (OSError, ValueError):
        error = True
    if error:
        print('input or analysis failed', file=sys.stderr)
        return 1
    print(json.dumps(dict(bounded_passed=True, passed=False, sha256_before=before, sha256_after=after, **result), indent=2))
    return 1

if __name__ == '__main__':
    raise SystemExit(main())
