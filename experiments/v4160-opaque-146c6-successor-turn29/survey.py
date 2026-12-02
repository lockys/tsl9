"""Bounded static decoding of a reference image, not execution."""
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
    r = dict(pc=pc, raw=h, length=2, op=None, rd=None, rs1=None, rs2=None, imm=None, target=None, memory=None)
    q, f, rd = h & 3, h >> 13, (h >> 7) & 31
    if q != 3:
        if q == 2 and f == 2 and rd:
            imm = ((h >> 12) & 1) << 5 | ((h >> 4) & 7) << 2 | ((h >> 2) & 3) << 6
            r.update(op='c.lwsp', rd=rd, rs1=2, imm=imm, memory='stack read word')
        elif q == 2 and f == 6:
            imm = ((h >> 7) & 3) << 6 | ((h >> 9) & 15) << 2
            r.update(op='c.swsp', rs1=2, rs2=(h >> 2) & 31, imm=imm, memory='stack write word')
        elif q == 2 and f == 0 and rd and not (h & 0x1000) and (h >> 2) & 31:
            r.update(op='c.slli', rd=rd, rs1=rd, imm=(h >> 2) & 31)
        elif q == 1 and f == 4 and (h >> 10) & 3 in (0, 1) and not (h & 0x1000) and (h >> 2) & 31:
            reg = 8 + ((h >> 7) & 7)
            r.update(op=('c.srli' if (h >> 10) & 3 == 0 else 'c.srai'), rd=reg, rs1=reg, imm=(h >> 2) & 31)
        elif q == 1 and f == 4 and (h >> 10) & 3 == 3 and not (h & 0x1000) and (h >> 5) & 3 in (2, 3):
            reg = 8 + ((h >> 7) & 7)
            r.update(op=('c.or' if (h >> 5) & 3 == 2 else 'c.and'), rd=reg, rs1=reg, rs2=8 + ((h >> 2) & 7))
        else:
            raise Unsupported('compressed encoding')
        return r
    if h & 31 == 31 or off + 4 > len(data):
        raise Unsupported('long or truncated')
    w = int.from_bytes(data[off:off+4], 'little')
    r.update(raw=w, length=4)
    op, rd, f3, rs1 = w & 127, (w >> 7) & 31, (w >> 12) & 7, (w >> 15) & 31
    if op == 0x6f:
        imm = signed(((w >> 31) & 1) << 20 | ((w >> 12) & 255) << 12 | ((w >> 20) & 1) << 11 | ((w >> 21) & 1023) << 1, 21)
        r.update(op='jal', rd=rd, imm=imm, target=(pc + imm) & 0xffffffff)
    elif op == 0x13 and f3 == 7:
        r.update(op='andi', rd=rd, rs1=rs1, imm=signed(w >> 20, 12))
    elif op == 0x13 and f3 == 1 and w >> 25 == 0:
        r.update(op='slli', rd=rd, rs1=rs1, imm=(w >> 20) & 31)
    else:
        raise Unsupported('standard encoding')
    return r

def walk(data, pc=0x146c6, base=BASE, limit=64):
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
    call = decode(data, 0x146c2)
    if call['op'] != 'jal' or call['rd'] != 1:
        raise ValueError('not call')
    ins, stop = walk(data)
    return dict(call=call, conditional_return_pc=call['pc'] + call['length'], instructions=ins, stop=stop,
                scope='Static only. Callee may not return, need not preserve stack ABI or registers, and may have unknown memory effects. No register, address or memory values are inferred; stack accesses are encoded relative to x2 only.')

def main():
    paths = (BIN, SOURCE)
    before = after = None
    failed = False
    try:
        before = tuple(sha(p.read_bytes()) for p in paths)
        if before != PINS: raise ValueError('pre pin')
        data = BIN.read_bytes()
        if sha(data) != PINS[0]: raise ValueError('input pin')
        result = survey(data)
        instructions, stop = result['instructions'], result['stop']
        if (stop != dict(reason='control transfer', pc=0x146e4) or not instructions
                or any(instructions[-1].get(k) != v for k, v in
                       dict(pc=0x146e4, raw=0xc3ff80ef, length=4, op='jal', rd=1, target=0xd322).items())
                or instructions[-1]['pc'] + instructions[-1]['length'] != 0x146e8):
            raise ValueError('unexpected walk end')
    except (OSError, ValueError):
        failed = True
    try:
        after = tuple(sha(p.read_bytes()) for p in paths)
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
