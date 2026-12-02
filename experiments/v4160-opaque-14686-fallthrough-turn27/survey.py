"""Offline, limited RV32IMAC bit decoder; no target execution."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SOURCE = ROOT / 'src/native/receive/ota_dispatch_1467a.inc'
BIN_PIN = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
SOURCE_PIN = '74263d202b72215b9d8e917b6e5cd5e5d88081beb215300156cc10a7842d8b35'
BASE, START = 0x8000, 0x14686

class Unsupported(ValueError):
    pass

def sx(n, bits):
    return n - (1 << bits) if n & (1 << (bits - 1)) else n

def decode(data, pc, base=BASE):
    off = pc - base
    if pc & 1 or off < 0 or off + 2 > len(data):
        raise Unsupported('unaligned or truncated')
    h = int.from_bytes(data[off:off+2], 'little')
    d = dict(pc=pc, raw=h, length=2, op=None, rd=None, rs1=None, rs2=None, imm=None, target=None, stack=None)
    if h & 3 != 3:
        q, f, rd, rs2 = h & 3, h >> 13, (h >> 7) & 31, (h >> 2) & 31
        if q == 2 and f == 0 and rd and not (h & 0x1000) and rs2:
            d.update(op='c.slli', rd=rd, rs1=rd, imm=rs2)
        elif q == 1 and f == 4 and (h >> 10) & 7 == 3 and not (h & 0x1000) and (h >> 5) & 3 in (2, 3):
            r = 8 + ((h >> 7) & 7)
            d.update(op=('c.or' if (h >> 5) & 3 == 2 else 'c.and'), rd=r, rs1=r, rs2=8+((h >> 2)&7))
        elif q == 2 and f == 2 and rd:
            imm = ((h >> 12)&1)*32 + ((h >> 4)&7)*4 + ((h >> 2)&3)*64
            d.update(op='c.lwsp', rd=rd, rs1=2, imm=imm, stack='load word')
        elif q == 2 and f == 6:
            imm = ((h >> 9)&15)*4 + ((h >> 7)&3)*64
            d.update(op='c.swsp', rs1=2, rs2=rs2, imm=imm, stack='store word')
        else:
            raise Unsupported('compressed opcode')
        return d
    if h & 31 == 31 or off + 4 > len(data):
        raise Unsupported('long or truncated')
    w = int.from_bytes(data[off:off+4], 'little')
    d.update(raw=w, length=4)
    op, rd, f, r1, r2 = w & 127, (w >> 7)&31, (w >> 12)&7, (w >> 15)&31, (w >> 20)&31
    if op == 3 and f == 4:
        d.update(op='lbu', rd=rd, rs1=r1, imm=sx(w >> 20, 12), stack='load byte unsigned' if r1 == 2 else None)
    elif op == 0x13 and f in (0, 7):
        d.update(op='addi' if f == 0 else 'andi', rd=rd, rs1=r1, imm=sx(w >> 20, 12))
    elif op == 0x37:
        d.update(op='lui', rd=rd, imm=sx(w & 0xfffff000, 32))
    elif op == 0x63 and f == 1:
        imm = sx(((w>>31)&1)<<12 | ((w>>7)&1)<<11 | ((w>>25)&63)<<5 | ((w>>8)&15)<<1, 13)
        d.update(op='bne', rs1=r1, rs2=r2, imm=imm, target=pc+imm)
    elif op == 0x6f:
        imm = sx(((w>>31)&1)<<20 | ((w>>12)&255)<<12 | ((w>>20)&1)<<11 | ((w>>21)&1023)<<1, 21)
        d.update(op='jal', rd=rd, imm=imm, target=pc+imm)
    else:
        raise Unsupported('standard opcode')
    return d

def walk(data, pc=START, base=BASE, limit=64):
    out = []
    for _ in range(limit):
        try:
            d = decode(data, pc, base)
        except Unsupported as exc:
            return out, False, str(exc)
        out.append(d)
        if d['op'] in ('bne', 'jal'):
            return out, True, 'first control transfer'
        pc += d['length']
    return out, False, 'instruction limit'

def sha(data):
    return hashlib.sha256(data).hexdigest()

def survey(data):
    prior = decode(data, 0x14682)
    if (prior['raw'], prior['op'], prior['rs1'], prior['rs2'], prior['imm'], prior['target']) != (0x00e69a63, 'bne', 13, 14, 20, 0x14696):
        raise ValueError('prior branch mismatch')
    instructions, bounded, stop = walk(data)
    return dict(prior_branch=prior, instructions=instructions, bounded_passed=bounded, stop=stop,
                assumptions=['conditional fallthrough of prior bne; branch condition unknown', 'prior external slot may mutate memory and caller-saved registers'],
                scope='Static instruction patterns only; no runtime values, reachability, valid memory, or execution established')

def main():
    before = after = sb = sa = None
    result = dict(bounded_passed=False, passed=False)
    try:
        b = BIN.read_bytes(); s = SOURCE.read_bytes()
        before, sb = sha(b), sha(s)
        if before != BIN_PIN or sb != SOURCE_PIN:
            raise ValueError('pre-pin mismatch')
        result.update(survey(b))
    except (OSError, ValueError) as e:
        result['error'] = str(e)
    try:
        after, sa = sha(BIN.read_bytes()), sha(SOURCE.read_bytes())
        if after != BIN_PIN or sa != SOURCE_PIN or after != before or sa != sb:
            result.update(bounded_passed=False, error='post-pin mismatch')
    except OSError as e:
        result.update(bounded_passed=False, error=str(e))
    result.update(sha256_before=before, sha256_after=after, source_sha256_before=sb, source_sha256_after=sa, passed=False)
    print(json.dumps(result, indent=2))
    return 1

if __name__ == '__main__':
    raise SystemExit(main())
