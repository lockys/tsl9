"""Bounded static instruction ledger; no target execution or ISA simulation."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SOURCE = ROOT / 'src/native/receive/ota_dispatch_146e8.inc'
PINS = ('0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667', '81eaea395f412307b33ea35cd49e0c290ce129c9fd3405c17e29b2ddf6d928b3')
START, END, BASE = 0x14700, 0x1471a, 0x8000
WINDOW = bytes.fromhex('1375f50793177500264571771307f707798d5d8daac4efb05f97')
MARKER = ('c.andi a0, 3', 'slli a5, a0, 28', 'c.lwsp a0, 68(sp)', 'lui a4, 0xd0000', 'c.addi a4, -1', 'c.and a0, a4', 'c.or a0, a5', 'c.swsp a0, 68(sp)', 'jal ra, tsl9_dispatch22_leaf_d4e0')
TARGET = ('andi a0, a0, 127', 'slli a5, a0, 7', 'c.lwsp a0, 72(sp)', 'c.lui a4, 0xffffc', 'addi a4, a4, 127', 'c.and a0, a4', 'c.or a0, a5', 'c.swsp a0, 72(sp)', 'jal ra, tsl9_dispatch22_get_1008a')
# pc, raw, length, opcode, rd, rs1, rs2, immediate, memory, target
EXPECTED = [
 (0x14700,0x07f57513,4,'andi',10,10,None,127,None,None),
 (0x14704,0x00751793,4,'slli',15,10,None,7,None,None),
 (0x14708,0x4526,2,'c.lwsp',10,2,None,72,('load',32,2,72),None),
 (0x1470a,0x7771,2,'c.lui',14,None,None,-16384,None,None),
 (0x1470c,0x07f70713,4,'addi',14,14,None,127,None,None),
 (0x14710,0x8d79,2,'c.and',10,10,14,None,None,None),
 (0x14712,0x8d5d,2,'c.or',10,10,15,None,None,None),
 (0x14714,0xc4aa,2,'c.swsp',None,2,10,72,('store',32,2,72),None),
 (0x14716,0x975fb0ef,4,'jal',1,None,None,-18060,None,0x1008a),
]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def signed(v, bits):
    return v - (1 << bits) if v & (1 << (bits - 1)) else v


def decode(data, pc):
    require(pc >= 0 and pc % 2 == 0 and len(data) >= 2, 'unaligned or truncated')
    h = int.from_bytes(data[:2], 'little')
    rd = rs1 = rs2 = imm = mem = target = None
    if h & 3 != 3:
        raw, length = h, 2
        if h & 3 == 1 and h >> 13 == 3:
            rd = (h >> 7) & 31
            imm = signed(((h >> 12 & 1) << 5) | ((h >> 2) & 31), 6) << 12
            require(rd not in (0, 2) and imm != 0, 'reserved c.lui')
            op = 'c.lui'
        elif h & 3 == 2 and h >> 13 == 2:
            rd, rs1 = (h >> 7) & 31, 2
            require(rd != 0, 'reserved c.lwsp')
            imm = ((h >> 12 & 1) << 5) | ((h >> 4 & 7) << 2) | ((h >> 2 & 3) << 6)
            op, mem = 'c.lwsp', ('load',32,2,imm)
        elif h & 3 == 2 and h >> 13 == 6:
            rs1, rs2 = 2, (h >> 2) & 31
            imm = ((h >> 9 & 15) << 2) | ((h >> 7 & 3) << 6)
            op, mem = 'c.swsp', ('store',32,2,imm)
        elif h & 3 == 1 and h >> 13 == 0:
            rd = rs1 = (h >> 7) & 31
            imm = signed(((h >> 12 & 1) << 5) | ((h >> 2) & 31), 6)
            require(rd != 0 and imm != 0, 'reserved or hint c.addi')
            op = 'c.addi'
        elif h & 3 == 1 and h >> 13 == 4 and (h >> 10 & 3) == 2:
            rd = rs1 = 8 + (h >> 7 & 7)
            imm = signed(((h >> 12 & 1) << 5) | ((h >> 2) & 31), 6)
            op = 'c.andi'
        elif h & 3 == 1 and h >> 13 == 4 and (h >> 10 & 7) == 3 and (h >> 5 & 3) in (2, 3):
            rd = rs1 = 8 + (h >> 7 & 7)
            rs2 = 8 + (h >> 2 & 7)
            op = 'c.or' if (h >> 5 & 3) == 2 else 'c.and'
        else:
            raise ValueError('unsupported compressed instruction')
    else:
        require(h & 31 != 31 and len(data) >= 4, 'unsupported length or truncated')
        raw, length = int.from_bytes(data[:4], 'little'), 4
        opcode, rd = raw & 127, raw >> 7 & 31
        if opcode == 0x37:
            op, imm = 'lui', raw & 0xfffff000
        elif opcode == 0x13 and (raw >> 12 & 7) in (0, 7):
            op = 'addi' if (raw >> 12 & 7) == 0 else 'andi'
            rs1, imm = raw >> 15 & 31, signed(raw >> 20, 12)
        elif opcode == 0x13 and (raw >> 12 & 7) == 1 and raw >> 25 == 0:
            op, rs1, imm = 'slli', raw >> 15 & 31, raw >> 20 & 31
        elif opcode == 0x6f:
            op = 'jal'
            imm = signed(((raw >> 31) << 20) | ((raw >> 12 & 255) << 12) | ((raw >> 20 & 1) << 11) | ((raw >> 21 & 1023) << 1), 21)
            target = (pc + imm) & 0xffffffff
        else:
            raise ValueError('unsupported standard instruction')
    return (pc, raw, length, op, rd, rs1, rs2, imm, mem, target)


def survey(binary, source):
    window = binary[START-BASE:END-BASE]
    require(window == WINDOW, 'window mismatch')
    lines = [line.strip() for line in source.decode('utf-8').splitlines()]
    block = tuple('"' + instruction + r'\n"' for instruction in MARKER + TARGET)
    require(sum(tuple(lines[i:i+len(block)]) == block for i in range(len(lines))) == 1, 'source instruction block mismatch')
    previous = decode(binary[0x146fc-BASE:0x14700-BASE], 0x146fc)
    require(previous == (0x146fc,0xde5f80ef,4,'jal',1,None,None,-29212,None,0xd4e0), 'preceding JAL mismatch')
    records, pc = [], START
    while pc < END:
        r = decode(window[pc-START:], pc)
        records.append(r)
        pc += r[2]
    require(pc == END and records == EXPECTED, 'ledger mismatch')
    return {'window': window.hex(), 'preceding_jal': previous, 'records': records, 'memory_order': [{'pc':0x14708,'access':'load','width_bits':32,'address':'sp+72'}, {'pc':0x14714,'access':'store','width_bits':32,'address':'sp+72'}], 'assumptions':'conditional on control returning to 0x14700 and correct instruction alignment; no reachability or callee effects inferred', 'boundary':'first control transfer inclusive', 'bounded_passed':True}


def read_inputs():
    return BIN.read_bytes(), SOURCE.read_bytes()


def pin_status():
    data, statuses = [], {}
    for name, path, pin in zip(('binary', 'source'), (BIN, SOURCE), PINS):
        try:
            content = path.read_bytes()
            status = 'ok' if hashlib.sha256(content).hexdigest() == pin else 'drift'
        except OSError as exc:
            content, status = None, 'unreadable: ' + str(exc)
        data.append(content)
        statuses[name] = status
    return data, statuses


def main():
    result, errors, statuses = None, [], {}
    try:
        snapshot, statuses['pre'] = pin_status()
        require(all(s == 'ok' for s in statuses['pre'].values()), 'pre-pin failure')
        require(len(sys.argv) == 1, 'unsupported arguments')
        result = survey(*snapshot)
    except Exception as exc:
        errors.append(str(exc))
    finally:
        _, statuses['post'] = pin_status()
        if any(s != 'ok' for s in statuses['post'].values()):
            errors.append('post-pin failure')
    if errors:
        result = {'bounded_passed':False, 'errors':errors}
    result['pin_status'] = statuses
    result['passed'] = False
    print(json.dumps(result))
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
