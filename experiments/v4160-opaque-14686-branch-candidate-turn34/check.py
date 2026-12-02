"""Pinned offline instruction check; not a C equivalence test or emulator."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SOURCE = ROOT / 'src/native/receive/ota_dispatch_1467a.inc'
CANDIDATE = Path(__file__).resolve().with_name('candidate.c')
PINS = ('0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
        '74263d202b72215b9d8e917b6e5cd5e5d88081beb215300156cc10a7842d8b35',
        'b426de94e607c761067ed35dfdcf69cc92d8845af281aa1af3661e62c6195114')
GUARD = (b'#include <limits.h>\n#if CHAR_BIT != 8\n'
         b'#error "branch_14686 requires 8-bit bytes"\n#endif\n')
# Address, raw encoding, length, operation, destination, sources, immediate.
EXPECTED = (
    (0x14686, 0x02d14783, 4, 'lbu', 15, 2, None, 45),
    (0x1468a, 0x02c14703, 4, 'lbu', 14, 2, None, 44),
    (0x1468e, 0x07a2, 2, 'c.slli', 15, 15, None, 8),
    (0x14690, 0x8fd9, 2, 'c.or', 15, 15, 14, None),
    (0x14692, 0x3ff7f793, 4, 'andi', 15, 15, None, 1023),
)

def require(condition, message):
    if not condition:
        raise ValueError(message)

def decode(data, pc):
    offset = pc - 0x8000
    require(pc % 2 == 0 and offset >= 0 and offset + 2 <= len(data), 'bad boundary')
    h = int.from_bytes(data[offset:offset + 2], 'little')
    if h & 3 != 3:
        if h & 3 == 2 and h >> 13 == 0 and not h & 0x1000:
            rd, imm = (h >> 7) & 31, (h >> 2) & 31
            require(rd != 0 and imm != 0, 'invalid shift')
            return (pc, h, 2, 'c.slli', rd, rd, None, imm)
        if h & 3 == 1 and h >> 13 == 4 and (h >> 10) & 7 == 3 and not h & 0x1000 and (h >> 5) & 3 == 2:
            rd = 8 + ((h >> 7) & 7)
            return (pc, h, 2, 'c.or', rd, rd, 8 + ((h >> 2) & 7), None)
        raise ValueError('unsupported compressed instruction')
    require(h & 31 != 31 and offset + 4 <= len(data), 'bad length')
    w = int.from_bytes(data[offset:offset + 4], 'little')
    op, funct = w & 127, (w >> 12) & 7
    rd, rs1 = (w >> 7) & 31, (w >> 15) & 31
    imm = (w >> 20) - (4096 if w & 0x80000000 else 0)
    if op == 3 and funct == 4:
        return (pc, w, 4, 'lbu', rd, rs1, None, imm)
    if op == 0x13 and funct == 7:
        return (pc, w, 4, 'andi', rd, rs1, None, imm)
    raise ValueError('unsupported instruction')

def verify_instructions(data):
    pc = 0x14686
    actual = []
    while pc < 0x14696:
        instruction = decode(data, pc)
        actual.append(instruction)
        pc += instruction[2]
    require(pc == 0x14696 and tuple(actual) == EXPECTED, 'instruction mismatch')
    return actual

def hashes(bin_path, source_path, candidate_path):
    return tuple(hashlib.sha256(p.read_bytes()).hexdigest() for p in (bin_path, source_path, candidate_path))

def check(bin_path=BIN, source_path=SOURCE, candidate_path=CANDIDATE):
    before = after = None
    error = None
    instructions = None
    try:
        data = bin_path.read_bytes()
        source = source_path.read_bytes()
        candidate = candidate_path.read_bytes()
        before = tuple(hashlib.sha256(x).hexdigest() for x in (data, source, candidate))
        require(before == PINS, 'pre-pin mismatch')
        require(candidate.startswith(GUARD), 'candidate CHAR_BIT guard mismatch')
        instructions = verify_instructions(data)
    except (OSError, ValueError) as exc:
        error = str(exc)
    try:
        after = hashes(bin_path, source_path, candidate_path)
        require(after == PINS and after == before, 'post-pin mismatch')
    except (OSError, ValueError) as exc:
        error = str(exc)
    result = {'bounded_passed': error is None, 'passed': False, 'before': before, 'after': after}
    if error is None:
        result['instructions'] = instructions
    else:
        result['error'] = error
    return result

def main():
    print(json.dumps(check(), indent=2))
    return 1

if __name__ == '__main__':
    raise SystemExit(main())
