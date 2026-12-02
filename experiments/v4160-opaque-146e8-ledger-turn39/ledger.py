"""Bounded static instruction ledger; no target execution or ISA simulation."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SOURCE = ROOT / 'src/native/receive/ota_dispatch_146e8.inc'
PINS = ('0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667', '81eaea395f412307b33ea35cd49e0c290ce129c9fd3405c17e29b2ddf6d928b3')
START, END, BASE = 0x146e8, 0x14700, 0x8000
WINDOW = bytes.fromhex('0d899317c5011645370700d07d17798d5d8daac2ef805fde')
MARKER = ('c.andi a0, 3', 'slli a5, a0, 28', 'c.lwsp a0, 68(sp)', 'lui a4, 0xd0000', 'c.addi a4, -1', 'c.and a0, a4', 'c.or a0, a5', 'c.swsp a0, 68(sp)', 'jal ra, tsl9_dispatch22_leaf_d4e0')
# pc, raw, length, opcode, rd, rs1, rs2, immediate, memory, target
EXPECTED = [
 (0x146e8,0x890d,2,'c.andi',10,10,None,3,None,None),
 (0x146ea,0x01c51793,4,'slli',15,10,None,28,None,None),
 (0x146ee,0x4516,2,'c.lwsp',10,2,None,68,('load',32,2,68),None),
 (0x146f0,0xd0000737,4,'lui',14,None,None,0xd0000000,None,None),
 (0x146f4,0x177d,2,'c.addi',14,14,None,-1,None,None),
 (0x146f6,0x8d79,2,'c.and',10,10,14,None,None,None),
 (0x146f8,0x8d5d,2,'c.or',10,10,15,None,None,None),
 (0x146fa,0xc2aa,2,'c.swsp',None,2,10,68,('store',32,2,68),None),
 (0x146fc,0xde5f80ef,4,'jal',1,None,None,-29212,None,0xd4e0),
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
        if h & 3 == 2 and h >> 13 == 2:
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
    lines = [line.strip().removeprefix('"').removesuffix('\\n"') for line in source.decode('utf-8').splitlines()]
    require(sum(tuple(lines[i:i+len(MARKER)]) == MARKER for i in range(len(lines))) == 1, 'source marker mismatch')
    records, pc = [], START
    while pc < END:
        r = decode(window[pc-START:], pc)
        records.append(r)
        pc += r[2]
    require(pc == END and records == EXPECTED, 'ledger mismatch')
    return {'window': window.hex(), 'records': records, 'modified_registers': ['a0','a5','a4','ra'], 'live_in_registers': ['a0','sp'], 'memory_order': [{'pc':0x146ee,'access':'load','width_bits':32,'address':'sp+68','output_register':'a0'}, {'pc':0x146fa,'access':'store','width_bits':32,'address':'sp+68','input_register':'a0'}], 'memory_inputs':['word at sp+68'], 'memory_outputs':['word at sp+68'], 'jal_link':0x14700, 'memory_address_rule':'(sp+68) modulo 2^32', 'boundary':'stops at JAL; callee effects excluded', 'bounded_passed':True}


def read_inputs():
    return BIN.read_bytes(), SOURCE.read_bytes()


def check_pins():
    require(tuple(hashlib.sha256(b).hexdigest() for b in read_inputs()) == PINS, 'full-file pin mismatch')


def main():
    result, errors = None, []
    try:
        check_pins()
        snapshot = read_inputs()
        require(tuple(hashlib.sha256(b).hexdigest() for b in snapshot) == PINS, 'snapshot pin mismatch')
        require(len(sys.argv) == 1, 'unsupported arguments')
        result = survey(*snapshot)
    except Exception as exc:
        errors.append(str(exc))
    finally:
        try:
            check_pins()
        except Exception as exc:
            errors.append('post-pin: ' + str(exc))
    if errors:
        result = {'bounded_passed':False, 'errors':errors}
    result['passed'] = False
    print(json.dumps(result))
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
