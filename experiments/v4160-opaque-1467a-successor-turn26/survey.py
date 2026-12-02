"""Bounded static RV32 bit decoding; never executes target instructions."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SOURCE = ROOT / 'src/native/receive/ota_dispatch_1467a.inc'
PIN = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
SOURCE_PIN = '74263d202b72215b9d8e917b6e5cd5e5d88081beb215300156cc10a7842d8b35'
BASE, START = 0x8000, 0x1467a

class Unsupported(ValueError):
    pass

def signed(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value

def decode(data, pc, base=BASE):
    off = pc - base
    if pc & 1 or off < 0 or off + 2 > len(data):
        raise Unsupported('unaligned or truncated')
    h = int.from_bytes(data[off:off + 2], 'little')
    ins = dict(pc=pc, raw=h, length=2, op=None, rd=None, rs1=None, rs2=None, imm=None, target=None)
    if h & 3 != 3:
        rd = (h >> 7) & 31
        if h & 3 == 1 and h >> 13 == 2 and rd:
            imm = signed(((h >> 12) & 1) << 5 | ((h >> 2) & 31), 6)
            ins.update(op='c.li', rd=rd, rs1=0, imm=imm)
        else:
            raise Unsupported('compressed opcode')
        return ins
    if h & 31 == 31 or off + 4 > len(data):
        raise Unsupported('long or truncated')
    w = int.from_bytes(data[off:off + 4], 'little')
    ins.update(raw=w, length=4)
    op, rd, f3, rs1, rs2 = w & 127, (w >> 7) & 31, (w >> 12) & 7, (w >> 15) & 31, (w >> 20) & 31
    if op == 3 and f3 == 4:
        ins.update(op='lbu', rd=rd, rs1=rs1, imm=signed(w >> 20, 12))
    elif op == 0x63 and f3 == 1:
        imm = signed(((w >> 31) & 1) << 12 | ((w >> 7) & 1) << 11 | ((w >> 25) & 63) << 5 | ((w >> 8) & 15) << 1, 13)
        ins.update(op='bne', rs1=rs1, rs2=rs2, imm=imm, target=pc + imm)
    elif op == 0x6f:
        imm = signed(((w >> 31) & 1) << 20 | ((w >> 12) & 255) << 12 | ((w >> 20) & 1) << 11 | ((w >> 21) & 1023) << 1, 21)
        ins.update(op='jal', rd=rd, imm=imm, target=pc + imm)
    else:
        raise Unsupported('standard opcode')
    return ins

def walk(data, pc=START, base=BASE, limit=64):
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

def check(value, message):
    if not value:
        raise ValueError(message)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def snapshot(path):
    return digest(path.read_bytes())

FIELDS = ('pc', 'raw', 'length', 'op', 'rd', 'rs1', 'rs2', 'imm', 'target')
EXPECTED = [
    (0x1467a, 0x02614683, 4, 'lbu', 13, 2, None, 38, None),
    (0x1467e, 0x4721, 2, 'c.li', 14, 0, None, 8, None),
    (0x14680, 0x4785, 2, 'c.li', 15, 0, None, 1, None),
    (0x14682, 0x00e69a63, 4, 'bne', None, 13, 14, 20, 0x14696),
]

def survey(data):
    call = decode(data, 0x14676)
    check(tuple(call[k] for k in FIELDS) == (0x14676, 0xc33f30ef, 4, 'jal', 1, None, None, -50126, 0x82a8), 'previous call')
    check(call['pc'] + call['length'] == START, 'return boundary')
    instructions, stop = walk(data)
    check(stop == 'control transfer' and [tuple(i[k] for k in FIELDS) for i in instructions] == EXPECTED, 'window or boundary')
    return dict(previous_call=call, instructions=instructions, stop=stop,
                assumptions=['callee actually returns to 0x1467a', 'callee restores sp'],
                unknowns=['external slot may modify arbitrary memory and caller-saved registers', 'stack byte and branch outcome unknown', 'memory validity unknown'],
                scope={'potential_code': 'bounded static decoding only', 'entry': 'conditional return address, not independently established', 'reachability': 'not proven', 'data': 'bytes may be data; execution not established'})

def main():
    before = source_before = None
    result = None
    error = None
    try:
        before = snapshot(BIN)
        source_before = snapshot(SOURCE)
        check(before == PIN, 'BIN pre-pin')
        check(source_before == SOURCE_PIN, 'source pre-pin')
        data = BIN.read_bytes()
        check(digest(data) == PIN, 'BIN snapshot pin')
        result = survey(data)
    except (OSError, ValueError) as exc:
        error = str(exc)
    try:
        after = snapshot(BIN)
        source_after = snapshot(SOURCE)
    except OSError:
        return 1
    if after != before or source_after != source_before:
        return 1
    if error:
        print(json.dumps(dict(bounded_passed=False, passed=False, error=error)))
    else:
        print(json.dumps(dict(bounded_passed=True, passed=False, sha256_before=before, sha256_after=after, source_sha256_before=source_before, source_sha256_after=source_after, **result), indent=2))
    return 1

if __name__ == '__main__':
    raise SystemExit(main())
