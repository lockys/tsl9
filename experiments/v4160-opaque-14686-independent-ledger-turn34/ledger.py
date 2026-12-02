"""Independent bounded static RV32 decoder; no instruction execution."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SOURCE = ROOT / 'src/native/receive/ota_dispatch_1467a.inc'
PINS = ('0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
        '74263d202b72215b9d8e917b6e5cd5e5d88081beb215300156cc10a7842d8b35')
BASE, START, END = 0x8000, 0x14686, 0x14696
WINDOW = bytes.fromhex('8347d1020347c102a207d98f93f7f73f')
MARKER = ('lbu a5, 45(sp)', 'lbu a4, 44(sp)', 'c.slli a5, 8',
          'c.or a5, a4', 'andi a5, a5, 1023')
# pc, raw, length, op, rd, rs1, rs2, immediate, memory
EXPECTED = [
    (0x14686, 0x02d14783, 4, 'lbu', 15, 2, None, 45, ('load', 8, 'unsigned', 2, 45)),
    (0x1468a, 0x02c14703, 4, 'lbu', 14, 2, None, 44, ('load', 8, 'unsigned', 2, 44)),
    (0x1468e, 0x07a2, 2, 'c.slli', 15, 15, None, 8, None),
    (0x14690, 0x8fd9, 2, 'c.or', 15, 15, 14, None, None),
    (0x14692, 0x3ff7f793, 4, 'andi', 15, 15, None, 1023, None),
]


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def decode(data, pc):
    require(pc >= 0 and pc % 2 == 0 and len(data) >= 2, 'unaligned or truncated')
    h = int.from_bytes(data[:2], 'little')
    rd = rs1 = rs2 = imm = mem = None
    if h & 3 != 3:
        length, raw = 2, h
        if h & 3 == 2 and h >> 13 == 0 and not h & 0x1000:
            rd, imm = (h >> 7) & 31, (h >> 2) & 31
            require(rd != 0 and imm != 0, 'reserved or hint c.slli')
            rs1, op = rd, 'c.slli'
        elif h & 3 == 1 and h >> 13 == 4 and (h >> 10) & 7 == 3 and (h >> 5) & 3 == 2:
            rd = rs1 = 8 + ((h >> 7) & 7)
            rs2, op = 8 + ((h >> 2) & 7), 'c.or'
        else:
            raise ValueError('unsupported compressed instruction')
    else:
        require(h & 31 != 31 and len(data) >= 4, 'unsupported length or truncated')
        length, raw = 4, int.from_bytes(data[:4], 'little')
        opcode, f3 = raw & 127, (raw >> 12) & 7
        rd, rs1 = (raw >> 7) & 31, (raw >> 15) & 31
        imm = (raw >> 20) & 0xfff
        if imm & 0x800:
            imm -= 0x1000
        if opcode == 3 and f3 == 4:
            op, mem = 'lbu', ('load', 8, 'unsigned', rs1, imm)
        elif opcode == 0x13 and f3 == 7:
            op = 'andi'
        else:
            raise ValueError('unsupported standard instruction')
    return (pc, raw, length, op, rd, rs1, rs2, imm, mem)


def survey(binary, source):
    window = binary[START - BASE:END - BASE]
    require(window == WINDOW, 'window mismatch')
    lines = [line.strip().removeprefix('"').removesuffix('\\n"') for line in source.decode('utf-8').splitlines()]
    require(any(tuple(lines[i:i + len(MARKER)]) == MARKER for i in range(len(lines))), 'source marker mismatch')
    records, pc = [], START
    while pc < END:
        record = decode(window[pc - START:], pc)
        records.append(record)
        pc += record[2]
    require(pc == END and records == EXPECTED, 'decoded ledger mismatch')
    return {'window': window.hex(), 'records': records, 'source_marker': MARKER,
            'register_width_bits': 32,
            'memory_address_rule': '(x[base] + signed immediate) modulo 2^32',
            'limitations': 'Static encodings only; no reachability, runtime register values, memory validity or execution assumed.'}


def hashes(blobs):
    return tuple(hashlib.sha256(blob).hexdigest() for blob in blobs)


def read_inputs():
    return BIN.read_bytes(), SOURCE.read_bytes()


def main():
    before = None
    result = None
    error = None
    try:
        before = hashes(read_inputs())
        require(before == PINS, 'pre-pin mismatch')
        snapshot = read_inputs()
        require(hashes(snapshot) == PINS, 'snapshot pin mismatch')
        result = survey(*snapshot)
    except (OSError, ValueError, UnicodeError) as exc:
        error = str(exc)
    try:
        after = hashes(read_inputs())
    except OSError:
        return 1
    if before != PINS or after != PINS or before != after:
        return 1
    output = {'passed': False, 'bounded_passed': error is None, 'input_sha256_before': before, 'input_sha256_after': after}
    if error is None:
        output.update(result)
    else:
        output['error'] = error
    print(json.dumps(output, indent=2))
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
