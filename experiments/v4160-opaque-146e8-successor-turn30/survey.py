"""Bounded, static RV32 decoding; no target execution."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SOURCE = ROOT / 'src/native/receive/ota_dispatch_146ac.inc'
PINS = ('0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
        '99e9dda0e4dcbc1717ef6b850dd006c588d3116d967f74ec87a560a3525ff466')
BASE = 0x8000

class Unsupported(ValueError):
    pass

def sha(data):
    return hashlib.sha256(data).hexdigest()

def signed(v, bits):
    return v - (1 << bits) if v & (1 << (bits - 1)) else v

def decode(data, pc, base=BASE):
    off = pc - base
    if pc & 1 or off < 0 or off + 2 > len(data):
        raise Unsupported('unaligned or truncated')
    h = int.from_bytes(data[off:off+2], 'little')
    r = dict(pc=pc, raw=h, bytes=data[off:off+2].hex(), length=2, op=None,
             rd=None, rs1=None, rs2=None, imm=None, target=None)
    q, f, rd = h & 3, h >> 13, (h >> 7) & 31
    if q != 3:
        if q == 1 and f == 4 and (h >> 10) & 3 == 2:
            reg = 8 + ((h >> 7) & 7)
            imm = signed(((h >> 12) & 1) << 5 | ((h >> 2) & 31), 6)
            r.update(op='c.andi', rd=reg, rs1=reg, imm=imm)
        elif q == 1 and f == 0 and rd and (h & 0x107c):
            imm = signed(((h >> 12) & 1) << 5 | ((h >> 2) & 31), 6)
            r.update(op='c.addi', rd=rd, rs1=rd, imm=imm)
        elif q == 2 and f == 2 and rd:
            imm = ((h >> 12) & 1) << 5 | ((h >> 4) & 7) << 2 | ((h >> 2) & 3) << 6
            r.update(op='c.lwsp', rd=rd, rs1=2, imm=imm)
        elif q == 2 and f == 6:
            imm = ((h >> 7) & 3) << 6 | ((h >> 9) & 15) << 2
            r.update(op='c.swsp', rs1=2, rs2=(h >> 2) & 31, imm=imm)
        elif q == 1 and f == 4 and (h >> 10) & 3 == 3 and not (h & 0x1000) and (h >> 5) & 3 in (2, 3):
            reg = 8 + ((h >> 7) & 7)
            r.update(op=('c.or' if (h >> 5) & 3 == 2 else 'c.and'), rd=reg, rs1=reg, rs2=8 + ((h >> 2) & 7))
        else:
            raise Unsupported('compressed encoding')
        return r
    if h & 31 == 31 or off + 4 > len(data):
        raise Unsupported('long or truncated')
    w = int.from_bytes(data[off:off+4], 'little')
    r.update(raw=w, bytes=data[off:off+4].hex(), length=4)
    op, rd, f3, rs1 = w & 127, (w >> 7) & 31, (w >> 12) & 7, (w >> 15) & 31
    if op == 0x6f:
        imm = signed(((w >> 31) & 1) << 20 | ((w >> 12) & 255) << 12 | ((w >> 20) & 1) << 11 | ((w >> 21) & 1023) << 1, 21)
        r.update(op='jal', rd=rd, imm=imm, target=(pc + imm) & 0xffffffff)
    elif op == 0x13 and f3 == 1 and w >> 25 == 0:
        r.update(op='slli', rd=rd, rs1=rs1, imm=(w >> 20) & 31)
    elif op == 0x37:
        r.update(op='lui', rd=rd, imm=w & 0xfffff000)
    else:
        raise Unsupported('standard encoding')
    return r

def walk(data, pc=0x146e8, base=BASE, limit=64):
    out = []
    for _ in range(limit):
        try:
            ins = decode(data, pc, base)
        except Unsupported as exc:
            return out, dict(reason='unsupported', pc=pc, detail=str(exc))
        out.append(ins)
        if ins['op'] == 'jal':
            return out, dict(reason='control transfer', pc=pc)
        pc += ins['length']
    return out, dict(reason='unsupported', pc=pc, detail='instruction limit')

def survey(data):
    call = decode(data, 0x146e4)
    if (call['op'], call['rd'], call['raw'], call['imm'], call['target']) != ('jal', 1, 0xc3ff80ef, -29634, 0xd322):
        raise ValueError('unexpected call')
    instructions, stop = walk(data)
    return dict(call=call, conditional_return_pc=call['pc'] + call['length'], instructions=instructions, stop=stop,
                scope='Static conditional successor only; callee return, ABI preservation and memory effects are not established. No execution or runtime values inferred.')

def main():
    before = None
    failed = False
    try:
        before = tuple(sha(p.read_bytes()) for p in (BIN, SOURCE))
        if before != PINS: raise ValueError('pre pin')
        data = BIN.read_bytes()
        if sha(data) != PINS[0]: raise ValueError('input pin')
        result = survey(data)
        rows, stop = result['instructions'], result['stop']
        if (stop != dict(reason='control transfer', pc=0x146fc) or not rows
                or any(rows[-1].get(k) != v for k, v in dict(pc=0x146fc, raw=0xde5f80ef, length=4, op='jal', rd=1, imm=-29212, target=0xd4e0).items())):
            raise ValueError('unexpected walk end')
    except (OSError, ValueError):
        failed = True
    try:
        after = tuple(sha(p.read_bytes()) for p in (BIN, SOURCE))
        if after != PINS or after != before: raise ValueError('post pin')
    except (OSError, ValueError):
        failed = True
    if failed:
        print('input or analysis failed', file=sys.stderr)
        return 1
    print(json.dumps(dict(bounded_passed=True, passed=False, sha256_before=before, sha256_after=after, **result), indent=2))
    return 1

if __name__ == '__main__':
    raise SystemExit(main())
