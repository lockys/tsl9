"""Static evidence only; never executes or simulates target or candidate."""
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PATHS = (ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin', ROOT / 'src/native/receive/ota_dispatch_146ac.inc', HERE / 'candidate.c')
PINS = ((76800, '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'), (999, '99e9dda0e4dcbc1717ef6b850dd006c588d3116d967f74ec87a560a3525ff466'), (1613, 'dbfdc5686f52d25bd8e95e5d0df76d095c915a62ec37603a46906f3c46cfce01'))
RAW = bytes.fromhex('96 47 13 17 e5 01 09 81 8a 07 89 83 d9 8f be c2 a6 47 13 75 f5 07 93 f7 07 f8 5d 8d aa c4')
EXPECTED = [('lwsp',15,2,68), ('slli',14,10,30), ('srli',10,10,2), ('slli',15,15,2), ('srli',15,15,2), ('or',15,15,14), ('swsp',2,15,68), ('lwsp',15,2,72), ('andi',10,10,127), ('andi',15,15,-128), ('or',10,10,15), ('swsp',2,10,72)]
SOURCE_LINES = ['c.lwsp a5, 68(sp)', 'slli a4, a0, 30', 'c.srli a0, 2', 'c.slli a5, 2', 'c.srli a5, 2', 'c.or a5, a4', 'c.swsp a5, 68(sp)', 'c.lwsp a5, 72(sp)', 'andi a0, a0, 127', 'andi a5, a5, -128', 'c.or a0, a5', 'c.swsp a0, 72(sp)', 'jal ra, tsl9_dispatch21_leaf_d322']

def require(ok, msg):
    if not ok: raise ValueError(msg)

def decode(data):
    out = []
    p = 0
    while p < len(data):
        require(p + 2 <= len(data), 'truncated')
        h = int.from_bytes(data[p:p+2], 'little')
        q, f, rd = h & 3, h >> 13, (h >> 7) & 31
        if q == 3:
            require(p + 4 <= len(data), 'truncated')
            w = int.from_bytes(data[p:p+4], 'little')
            op, rd, f, rs = w & 127, (w >> 7) & 31, (w >> 12) & 7, (w >> 15) & 31
            if op == 19 and f == 1 and w >> 25 == 0:
                item = ('slli', rd, rs, (w >> 20) & 31)
            elif op == 19 and f == 7:
                imm = w >> 20
                item = ('andi', rd, rs, imm - 4096 if imm & 2048 else imm)
            else: raise ValueError('unsupported word')
            p += 4
        else:
            if q == 2 and f == 2 and rd:
                item = ('lwsp', rd, 2, ((h >> 12 & 1) << 5) | ((h >> 4 & 7) << 2) | ((h >> 2 & 3) << 6))
            elif q == 2 and f == 6:
                item = ('swsp', 2, (h >> 2) & 31, ((h >> 9 & 15) << 2) | ((h >> 7 & 3) << 6))
            elif q == 2 and f == 0 and rd and not h & 0x1000:
                item = ('slli', rd, rd, (h >> 2) & 31)
            elif q == 1 and f == 4 and (h >> 10 & 3) == 0 and not h & 0x1000:
                r = 8 + (h >> 7 & 7); item = ('srli', r, r, (h >> 2) & 31)
            elif q == 1 and f == 4 and (h >> 10 & 3) == 3 and not h & 0x1000 and (h >> 5 & 3) == 2:
                r = 8 + (h >> 7 & 7); item = ('or', r, r, 8 + (h >> 2 & 7))
            else: raise ValueError('unsupported halfword')
            p += 2
        out.append(item)
    return out

def guard_raw(data):
    require(data == RAW, 'code bytes')
    require(decode(data) == EXPECTED, 'decoded fields')

def guard_source(data):
    text = data.decode('ascii')
    lines = re.findall(r'"([^"\n]*)\\n"', text)
    start = lines.index('jal ra, tsl9_dispatch21_leaf_d472') + 1
    require(lines[start:start+len(SOURCE_LINES)] == SOURCE_LINES, 'source instructions')

def pin(data, index):
    require((len(data), hashlib.sha256(data).hexdigest()) == PINS[index], 'pin ' + str(index))

def verify(paths=PATHS, force_failure=False):
    before = [None] * 3
    errors = []
    for i, path in enumerate(paths):
        try:
            before[i] = path.read_bytes(); pin(before[i], i)
        except Exception as exc: errors.append('pre %d: %s' % (i, exc))
    try:
        if not errors:
            guard_raw(before[0][0x146c6-0x8000:0x146e4-0x8000])
            guard_source(before[1])
            if force_failure: raise ValueError('forced failure')
    except Exception as exc: errors.append('analysis: ' + str(exc))
    finally:
        for i, path in enumerate(paths):
            try:
                after = path.read_bytes(); pin(after, i)
                require(before[i] is not None and after == before[i], 'changed')
            except Exception as exc: errors.append('post %d: %s' % (i, exc))
    return errors

def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if any(x not in ('--force', '--force-false') for x in argv) or len(set(argv)) != len(argv):
        print(json.dumps({'passed': False, 'error': 'unknown or duplicate arguments'})); return 1
    errors = verify(force_failure='--force-false' in argv)
    print(json.dumps({'passed': False, 'static_checks_passed': not errors, 'errors': errors, 'reason': 'static evidence is not full equivalence'}))
    return 1

if __name__ == '__main__': sys.exit(main())
