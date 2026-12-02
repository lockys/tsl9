"""Static, bounded RV32 instruction ledger. No target execution."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SOURCE = ROOT / 'src/native/receive/ota_dispatch_1471a.inc'
PINS = ('0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667', '3f367119f2238f224615b9a5634e68a8e20eb7c1f16aac47b65c41f809d48bd1')
BASE, START, END = 0x8000, 0x1471a, 0x1473c
WINDOW = bytes.fromhex('a6471317e5004981ca07c983d98fbec42306a104f54610189305000d2685ef40efb1')
SOURCE_LINES = ('c.lwsp a5, 72(sp)', 'slli a4, a0, 14', 'c.srli a0, 18', 'c.slli a5, 18', 'c.srli a5, 18', 'c.or a5, a4', 'c.swsp a5, 72(sp)', 'sb a0, 76(sp)', 'c.li a3, 29', 'addi a2, sp, 48', 'li a1, 208', 'c.mv a0, s1', 'jal ra, tsl9_dispatch23_filter_8a56')
# pc, raw, size, opcode, rd, rs1, rs2, immediate, memory, target
EXPECTED = [
 (0x1471a,0x47a6,2,'c.lwsp',15,2,None,72,('load',32,2,72),None),
 (0x1471c,0x00e51713,4,'slli',14,10,None,14,None,None),
 (0x14720,0x8149,2,'c.srli',10,10,None,18,None,None),
 (0x14722,0x07ca,2,'c.slli',15,15,None,18,None,None),
 (0x14724,0x83c9,2,'c.srli',15,15,None,18,None,None),
 (0x14726,0x8fd9,2,'c.or',15,15,14,None,None,None),
 (0x14728,0xc4be,2,'c.swsp',None,2,15,72,('store',32,2,72),None),
 (0x1472a,0x04a10623,4,'sb',None,2,10,76,('store',8,2,76),None),
 (0x1472e,0x46f5,2,'c.li',13,0,None,29,None,None),
 (0x14730,0x1810,2,'c.addi4spn',12,2,None,48,None,None),
 (0x14732,0x0d000593,4,'addi',11,0,None,208,None,None),
 (0x14736,0x8526,2,'c.mv',10,0,9,None,None,None),
 (0x14738,0xb1ef40ef,4,'jal',1,None,None,-48354,None,0x8a56),
]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def signed(n, bits):
    return n - (1 << bits) if n & (1 << (bits - 1)) else n


def decode(data, pc):
    require(0 <= pc <= 0xfffffffe and pc % 2 == 0 and len(data) >= 2, 'unaligned or truncated')
    h = int.from_bytes(data[:2], 'little')
    rd = rs1 = rs2 = imm = mem = target = None
    if h & 3 != 3:
        raw, size = h, 2
        if h & 3 == 2 and h >> 13 == 2:
            rd, rs1 = h >> 7 & 31, 2
            require(rd != 0, 'reserved c.lwsp')
            imm = ((h >> 12 & 1) << 5) | ((h >> 4 & 7) << 2) | ((h >> 2 & 3) << 6)
            op, mem = 'c.lwsp', ('load',32,2,imm)
        elif h & 3 == 2 and h >> 13 == 6:
            rs1, rs2 = 2, h >> 2 & 31
            imm = ((h >> 9 & 15) << 2) | ((h >> 7 & 3) << 6)
            op, mem = 'c.swsp', ('store',32,2,imm)
        elif h & 3 == 1 and h >> 13 == 4 and (h >> 10 & 3) == 0:
            rd = rs1 = 8 + (h >> 7 & 7)
            imm = ((h >> 12 & 1) << 5) | (h >> 2 & 31)
            require(0 < imm < 32, 'reserved or hint c.srli')
            op = 'c.srli'
        elif h & 3 == 2 and h >> 13 == 0:
            rd = rs1 = h >> 7 & 31
            imm = ((h >> 12 & 1) << 5) | (h >> 2 & 31)
            require(rd != 0 and 0 < imm < 32, 'reserved or hint c.slli')
            op = 'c.slli'
        elif h & 3 == 1 and h >> 13 == 4 and (h >> 10 & 7) == 3 and (h >> 5 & 3) == 2:
            rd = rs1 = 8 + (h >> 7 & 7)
            rs2, op = 8 + (h >> 2 & 7), 'c.or'
        elif h & 3 == 1 and h >> 13 == 2:
            rd, rs1 = h >> 7 & 31, 0
            require(rd != 0, 'hint c.li')
            imm, op = signed(((h >> 12 & 1) << 5) | (h >> 2 & 31), 6), 'c.li'
        elif h & 3 == 0 and h >> 13 == 0:
            rd, rs1 = 8 + (h >> 2 & 7), 2
            imm = ((h >> 7 & 15) << 6) | ((h >> 11 & 3) << 4) | ((h >> 5 & 1) << 3) | ((h >> 6 & 1) << 2)
            require(imm != 0, 'reserved c.addi4spn')
            op = 'c.addi4spn'
        elif h & 3 == 2 and h >> 12 == 8:
            rd, rs1, rs2 = h >> 7 & 31, 0, h >> 2 & 31
            require(rd != 0 and rs2 != 0, 'reserved, hint, or control transfer')
            op = 'c.mv'
        else:
            raise ValueError('unsupported compressed instruction')
    else:
        require(h & 31 != 31 and len(data) >= 4, 'unsupported length or truncated')
        raw, size = int.from_bytes(data[:4], 'little'), 4
        opcode, funct3 = raw & 127, raw >> 12 & 7
        if opcode == 0x13 and funct3 == 1 and raw >> 25 == 0:
            op, rd, rs1, imm = 'slli', raw >> 7 & 31, raw >> 15 & 31, raw >> 20 & 31
        elif opcode == 0x13 and funct3 == 0:
            op, rd, rs1, imm = 'addi', raw >> 7 & 31, raw >> 15 & 31, signed(raw >> 20, 12)
        elif opcode == 0x23 and funct3 == 0:
            op, rs1, rs2 = 'sb', raw >> 15 & 31, raw >> 20 & 31
            imm = signed(((raw >> 25) << 5) | (raw >> 7 & 31), 12)
            mem = ('store',8,rs1,imm)
        elif opcode == 0x6f:
            op, rd = 'jal', raw >> 7 & 31
            imm = signed(((raw >> 31) << 20) | ((raw >> 12 & 255) << 12) | ((raw >> 20 & 1) << 11) | ((raw >> 21 & 1023) << 1), 21)
            target = (pc + imm) & 0xffffffff
        else:
            raise ValueError('unsupported standard instruction')
    return (pc, raw, size, op, rd, rs1, rs2, imm, mem, target)


def survey(binary, source):
    window = binary[START-BASE:END-BASE]
    require(window == WINDOW, 'window mismatch')
    lines = [line.strip() for line in source.decode('utf-8').splitlines()]
    block = tuple('"' + s + r'\n"' for s in SOURCE_LINES)
    require(sum(tuple(lines[i:i+len(block)]) == block for i in range(len(lines))) == 1, 'source block mismatch')
    prior = decode(binary[0x14716-BASE:START-BASE], 0x14716)
    require(prior == (0x14716,0x975fb0ef,4,'jal',1,None,None,-18060,None,0x1008a), 'prior JAL mismatch')
    rows, pc = [], START
    while pc < END:
        row = decode(window[pc-START:], pc)
        rows.append(row)
        pc += row[2]
        if row[3] == 'jal':
            break
    require(pc == END and rows == EXPECTED and rows[-1][3] == 'jal', 'ledger mismatch')
    return {'bounded_passed': True, 'prior_jal': prior, 'records': rows, 'boundary': 'first control transfer inclusive', 'assumptions': 'callee returned to 0x1471a; ABI stack pointer restoration is required for caller frame interpretation; callee may modify memory and registers; no reachability or callee behavior established'}


def pins():
    contents, statuses = [], {}
    for name, path, pin in zip(('binary','source'), (BIN,SOURCE), PINS):
        try:
            data = path.read_bytes()
            status = 'ok' if hashlib.sha256(data).hexdigest() == pin else 'drift'
        except OSError as exc:
            data, status = None, 'unreadable: ' + str(exc)
        contents.append(data)
        statuses[name] = status
    return contents, statuses


def main():
    errors, statuses, result = [], {}, None
    try:
        snapshot, statuses['pre'] = pins()
        require(all(s == 'ok' for s in statuses['pre'].values()), 'pre-pin failure')
        require(len(sys.argv) == 1, 'unsupported arguments')
        result = survey(*snapshot)
    except Exception as exc:
        errors.append(str(exc))
    finally:
        _, statuses['post'] = pins()
        if any(s != 'ok' for s in statuses['post'].values()):
            errors.append('post-pin failure')
    if errors:
        result = {'bounded_passed': False, 'errors': errors}
    result.update(pin_status=statuses, passed=False)
    print(json.dumps(result))
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
