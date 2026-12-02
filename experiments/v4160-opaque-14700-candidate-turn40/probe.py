"""Pinned, bounded static decoding only; never executes the candidate or target."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
PINS = {
    ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin': '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
    ROOT / 'src/native/receive/ota_dispatch_146e8.inc': '81eaea395f412307b33ea35cd49e0c290ce129c9fd3405c17e29b2ddf6d928b3',
    HERE / 'candidate.c': '21cf0a2c56c0ba269ef569c43fd6fe393d687264952049a092bb79e93773c658',
}
EXPECTED = [
 (0x146fc, 'ef805fde', 'jal', 1, None, None, -29212, 0xd4e0),
 (0x14700, '1375f507', 'andi', 10, 10, None, 127, None),
 (0x14704, '93177500', 'slli', 15, 10, None, 7, None),
 (0x14708, '2645', 'lwsp', 10, 2, None, 72, None),
 (0x1470a, '7177', 'lui', 14, None, None, 0xffffc000, None),
 (0x1470c, '1307f707', 'addi', 14, 14, None, 127, None),
 (0x14710, '798d', 'and', 10, 10, 14, None, None),
 (0x14712, '5d8d', 'or', 10, 10, 15, None, None),
 (0x14714, 'aac4', 'swsp', None, 2, 10, 72, None),
 (0x14716, 'efb05f97', 'jal', 1, None, None, -18060, 0x1008a),
]

def signed(v, bits):
    return v - (1 << bits) if v & (1 << (bits-1)) else v

def decode(data, pc):
    if len(data) < 2: raise ValueError('truncated')
    h = int.from_bytes(data[:2], 'little')
    n = 4 if h & 3 == 3 else 2
    if len(data) < n or (n == 4 and h & 31 == 31): raise ValueError('truncated or long')
    w = int.from_bytes(data[:n], 'little')
    rd, rs1 = (w >> 7) & 31, (w >> 15) & 31
    op = w & 127
    if n == 4 and op == 0x6f:
        imm = signed(((w>>31)&1)<<20 | ((w>>12)&255)<<12 | ((w>>20)&1)<<11 | ((w>>21)&1023)<<1, 21)
        f = ('jal', rd, None, None, imm, (pc+imm)&0xffffffff)
    elif n == 4 and op == 0x13 and (w>>12)&7 in (0, 7):
        f = ('addi' if (w>>12)&7 == 0 else 'andi', rd, rs1, None, signed(w>>20, 12), None)
    elif n == 4 and op == 0x13 and (w>>12)&7 == 1 and w>>25 == 0:
        f = ('slli', rd, rs1, None, (w>>20)&31, None)
    elif n == 2 and h & 0xe003 == 0x4002 and rd:
        f = ('lwsp', rd, 2, None, ((h>>12)&1)<<5 | ((h>>4)&7)<<2 | ((h>>2)&3)<<6, None)
    elif n == 2 and h & 0xe003 == 0x6001 and rd not in (0, 2):
        imm = signed(((h>>12)&1)<<5 | ((h>>2)&31), 6)
        if not imm: raise ValueError('reserved lui')
        f = ('lui', rd, None, None, (imm<<12)&0xffffffff, None)
    elif n == 2 and h & 0xfc63 in (0x8c61, 0x8c41):
        r = 8 + ((h>>7)&7)
        f = ('and' if h & 0x60 == 0x60 else 'or', r, r, 8+((h>>2)&7), None, None)
    elif n == 2 and h & 0xe003 == 0xc002:
        f = ('swsp', None, 2, (h>>2)&31, ((h>>9)&15)<<2 | ((h>>7)&3)<<6, None)
    else: raise ValueError('unsupported at '+hex(pc))
    return (pc, data[:n].hex(), *f)

def validate(data):
    pc = 0x146fc
    rows = []
    while pc <= 0x14716:
        row = decode(data[pc-0x146fc:], pc)
        rows.append(row)
        pc += len(row[1])//2
    if rows != EXPECTED or pc != 0x1471a: raise ValueError('unexpected decoded window')
    return rows

def hashes():
    # Each read is attempted independently, even if another input is missing.
    out = {}
    for path in PINS:
        try: out[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
        except OSError as exc: out[str(path)] = 'ERROR: '+str(exc)
    return out

def check_hashes(values):
    if any(values[str(p)] != digest for p, digest in PINS.items()): raise ValueError('pin mismatch')

def run():
    data = next(iter(PINS)).read_bytes()[0x146fc-0x8000:0x1471a-0x8000]
    rows = validate(data)
    for i in range(len(data)*8):
        changed = bytearray(data); changed[i//8] ^= 1 << (i%8)
        try: validate(changed)
        except ValueError: continue
        raise ValueError('undetected bit '+str(i))
    return rows

def main(args=None):
    result = {'passed': False, 'local_checks_passed': False}
    before = hashes(); result['sha256_before'] = before
    try:
        check_hashes(before)
        if (sys.argv[1:] if args is None else args): raise ValueError('no arguments accepted')
        result['instructions'] = run()
        result['local_checks_passed'] = True
    except Exception as exc:
        result['error'] = str(exc)
    finally:
        after = hashes(); result['sha256_after'] = after
        try:
            check_hashes(after)
            if before != after: raise ValueError('inputs changed')
        except Exception as exc:
            result['local_checks_passed'] = False
            result['error'] = str(exc)
    print(json.dumps(result, sort_keys=True))
    return 1

if __name__ == '__main__': sys.exit(main())
