"""Static, bounded byte/field inspection; no target execution."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SOURCE = ROOT / 'src/native/receive/ota_dispatch_1467a.inc'
BIN_PIN = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
SOURCE_PIN = '74263d202b72215b9d8e917b6e5cd5e5d88081beb215300156cc10a7842d8b35'
BASE = 0x8000
WINDOWS = ((0x1467a, 0x14686, '8346610221478547639ae600'),
           (0x14686, 0x14696, '8347d1020347c102a207d98f93f7f73f'),
           (0x14696, 0x146ac, '1647b706fcff9386f60f758fa207d98fbec2ef803fe4'))
FIELDS = ('pc', 'raw', 'length', 'op', 'rd', 'rs1', 'rs2', 'imm', 'target')
EXPECTED = [(0x1467a, 0x02614683, 4, 'lbu', 13, 2, None, 38, None),
            (0x1467e, 0x4721, 2, 'c.li', 14, 0, None, 8, None),
            (0x14680, 0x4785, 2, 'c.li', 15, 0, None, 1, None),
            (0x14682, 0x00e69a63, 4, 'bne', None, 13, 14, 20, 0x14696)]
MARKER = ['lbu a3, 38(sp)', 'c.li a4, 8', 'c.li a5, 1',
          'bne a3, a4, .Ldispatch20+0x1c']

def check(condition, message):
    if not condition:
        raise ValueError(message)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def signed(n, bits):
    return n - (1 << bits) if n & (1 << (bits - 1)) else n

def decode(data, pc):
    check(len(data) >= 2 and pc % 2 == 0, 'truncated or unaligned')
    h = int.from_bytes(data[:2], 'little')
    r = dict(pc=pc, raw=h, length=2, op=None, rd=None, rs1=None, rs2=None, imm=None, target=None)
    if h & 3 != 3:
        rd = (h >> 7) & 31
        check(h & 3 == 1 and h >> 13 == 2 and rd != 0, 'unsupported compressed instruction')
        r.update(op='c.li', rd=rd, rs1=0, imm=signed(((h >> 12) & 1) << 5 | ((h >> 2) & 31), 6))
        return r
    check(h & 31 != 31 and len(data) >= 4, 'truncated or long instruction')
    w = int.from_bytes(data[:4], 'little')
    r.update(raw=w, length=4)
    op, f3, rd, rs1, rs2 = w & 127, (w >> 12) & 7, (w >> 7) & 31, (w >> 15) & 31, (w >> 20) & 31
    if op == 3 and f3 == 4:
        r.update(op='lbu', rd=rd, rs1=rs1, imm=signed(w >> 20, 12))
    elif op == 0x63 and f3 == 1:
        imm = signed(((w >> 31) & 1) << 12 | ((w >> 7) & 1) << 11 | ((w >> 25) & 63) << 5 | ((w >> 8) & 15) << 1, 13)
        r.update(op='bne', rs1=rs1, rs2=rs2, imm=imm, target=pc + imm)
    else:
        raise ValueError('unsupported instruction')
    return r

def survey(data, source):
    windows = []
    for start, end, expected in WINDOWS:
        raw = data[start - BASE:end - BASE]
        check(len(raw) == end - start and raw.hex() == expected, 'window mismatch')
        windows.append(dict(start=start, end=end, bytes=raw.hex()))
    text = source.decode('utf-8')
    lines = [line.strip().removeprefix('"').removesuffix('\\n"') for line in text.splitlines()]
    check(any(lines[i:i+len(MARKER)] == MARKER for i in range(len(lines))), 'source marker mismatch')
    pc, instructions = 0x1467a, []
    while pc < 0x14686:
        ins = decode(data[pc - BASE:0x14686 - BASE], pc)
        instructions.append(ins)
        pc += ins['length']
    check(pc == 0x14686 and [tuple(x[k] for k in FIELDS) for x in instructions] == EXPECTED, 'instruction mismatch')
    b = instructions[-1]
    check(b['pc'] + b['length'] == 0x14686 and b['target'] == 0x14696, 'branch boundaries')
    return dict(windows=windows, instructions=instructions, source_marker=MARKER,
                branch={'fallthrough': 0x14686, 'target': 0x14696,
                        'condition': 'a3 != a4 (loaded unsigned byte != 8)',
                        'outcome': 'unknown'},
                limitations=['static bytes may be data; execution and reachability not established',
                             'preceding external slot may write memory; stack byte and branch outcome unknown',
                             'target windows are raw bytes only, not executed or decoded'])

def main():
    before = after = None
    result = None
    error = None
    try:
        before = (digest(BIN.read_bytes()), digest(SOURCE.read_bytes()))
        check(before == (BIN_PIN, SOURCE_PIN), 'input pre-pin')
        data, source = BIN.read_bytes(), SOURCE.read_bytes()
        check((digest(data), digest(source)) == before, 'input snapshot pin')
        result = survey(data, source)
    except (OSError, ValueError, UnicodeError) as exc:
        error = str(exc)
    try:
        after = (digest(BIN.read_bytes()), digest(SOURCE.read_bytes()))
    except OSError:
        return 1
    if before != after:
        return 1
    output = dict(bounded_passed=error is None, passed=False, input_sha256_before=before,
                  input_sha256_after=after)
    if error is not None:
        output['error'] = error
    else:
        output.update(result)
    print(json.dumps(output, indent=2))
    return 1

if __name__ == '__main__':
    raise SystemExit(main())
