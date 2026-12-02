"""Independent bounded static decoder, not an instruction interpreter."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SOURCE = ROOT / 'src/native/receive/ota_dispatch_1467a.inc'
PINS = ('0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667', '74263d202b72215b9d8e917b6e5cd5e5d88081beb215300156cc10a7842d8b35')
START, END, BASE = 0x14696, 0x146ac, 0x8000
WINDOW = bytes.fromhex('1647b706fcff9386f60f758fa207d98fbec2ef803fe4')
MARKER = ('c.lwsp a4, 68(sp)', 'lui a3, 0xfffc0', 'addi a3, a3, 255', 'c.and a4, a3', 'c.slli a5, 8', 'c.or a5, a4', 'c.swsp a5, 68(sp)', 'jal ra, tsl9_dispatch20_leaf_d4ea')
# pc, raw, byte length, op, rd, rs1, rs2, immediate, memory
EXPECTED = [
 (0x14696,0x4716,2,'c.lwsp',14,2,None,68,('load',32,'word',2,68)),
 (0x14698,0xfffc06b7,4,'lui',13,None,None,0xfffc0000,None),
 (0x1469c,0x0ff68693,4,'addi',13,13,None,255,None),
 (0x146a0,0x8f75,2,'c.and',14,14,13,None,None),
 (0x146a2,0x07a2,2,'c.slli',15,15,None,8,None),
 (0x146a4,0x8fd9,2,'c.or',15,15,14,None,None),
 (0x146a6,0xc2be,2,'c.swsp',None,2,15,68,('store',32,'word',2,68)),
 (0x146a8,0xe43f80ef,4,'jal',1,None,None,-29118,None),
]


def require(ok, why):
    if not ok:
        raise ValueError(why)


def signed(value, bits):
    return value - (1 << bits) if value & (1 << (bits-1)) else value


def decode(data, pc):
    require(pc >= 0 and pc % 2 == 0 and len(data) >= 2, 'unaligned or truncated')
    h = int.from_bytes(data[:2], 'little')
    rd = rs1 = rs2 = imm = mem = None
    if h & 3 != 3:
        raw, length = h, 2
        if h & 3 == 2 and h >> 13 == 2:
            rd = (h >> 7) & 31
            require(rd != 0, 'reserved c.lwsp')
            rs1, imm, op = 2, ((h >> 12 & 1) << 5) | ((h >> 4 & 7) << 2) | ((h >> 2 & 3) << 6), 'c.lwsp'
            mem = ('load',32,'word',rs1,imm)
        elif h & 3 == 2 and h >> 13 == 6:
            rs1, rs2, imm, op = 2, (h >> 2) & 31, ((h >> 9 & 15) << 2) | ((h >> 7 & 3) << 6), 'c.swsp'
            mem = ('store',32,'word',rs1,imm)
        elif h & 3 == 2 and h >> 13 == 0 and not h & 0x1000:
            rd, imm = (h >> 7) & 31, (h >> 2) & 31
            require(rd != 0 and imm != 0, 'reserved c.slli')
            rs1, op = rd, 'c.slli'
        elif h & 3 == 1 and h >> 13 == 4 and (h >> 10) & 7 == 3 and (h >> 5) & 3 in (2,3):
            rd = rs1 = 8 + ((h >> 7) & 7)
            rs2 = 8 + ((h >> 2) & 7)
            op = 'c.or' if (h >> 5) & 3 == 2 else 'c.and'
        else:
            raise ValueError('unsupported compressed instruction')
    else:
        require(h & 31 != 31 and len(data) >= 4, 'unsupported length or truncated')
        raw, length = int.from_bytes(data[:4], 'little'), 4
        opcode = raw & 127
        rd = (raw >> 7) & 31
        if opcode == 0x37:
            op, imm = 'lui', raw & 0xfffff000
        elif opcode == 0x13 and (raw >> 12) & 7 == 0:
            op, rs1, imm = 'addi', (raw >> 15) & 31, signed(raw >> 20,12)
        elif opcode == 0x6f:
            op = 'jal'
            imm = signed(((raw >> 31) << 20) | (((raw >> 12) & 255) << 12) | (((raw >> 20) & 1) << 11) | (((raw >> 21) & 1023) << 1), 21)
        else:
            raise ValueError('unsupported standard instruction')
    return (pc,raw,length,op,rd,rs1,rs2,imm,mem)


def survey(binary, source):
    window = binary[START-BASE:END-BASE]
    require(window == WINDOW, 'window mismatch')
    lines = [line.strip().removeprefix('"').removesuffix('\\n"') for line in source.decode('utf-8').splitlines()]
    require(sum(tuple(lines[i:i+len(MARKER)]) == MARKER for i in range(len(lines))) == 1, 'source marker mismatch')
    records, pc = [], START
    while pc < END:
        record = decode(window[pc-START:], pc)
        records.append(record)
        pc += record[2]
    require(pc == END and records == EXPECTED, 'ledger mismatch')
    return {'window':window.hex(), 'records':records, 'source_marker':MARKER, 'register_width_bits':32, 'memory_address_rule':'(base + offset) modulo 2^32', 'bounded_passed':True}


def read_inputs():
    return BIN.read_bytes(), SOURCE.read_bytes()


def hashes(blobs):
    return tuple(hashlib.sha256(blob).hexdigest() for blob in blobs)


def main():
    result = None
    error = None
    try:
        require(hashes(read_inputs()) == PINS, 'pre-pin mismatch')
        snapshot = read_inputs()
        require(hashes(snapshot) == PINS, 'snapshot pin mismatch')
        result = survey(*snapshot)
    except (OSError, ValueError, UnicodeError) as exc:
        error = str(exc)
    try:
        require(hashes(read_inputs()) == PINS, 'post-pin mismatch')
    except (OSError, ValueError) as exc:
        error = str(exc)
    if error:
        print(json.dumps({'passed':False, 'bounded_passed':False, 'error':error}))
    else:
        result['passed'] = False
        print(json.dumps(result))
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
