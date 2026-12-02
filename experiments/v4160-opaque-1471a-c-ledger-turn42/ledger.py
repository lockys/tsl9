#!/usr/bin/env python3
"""Bounded static RV32 instruction ledger; does not execute target instructions."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SOURCE = ROOT / 'src/native/receive/ota_dispatch_1471a.inc'
PINS = {BIN: '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
        SOURCE: '3f367119f2238f224615b9a5634e68a8e20eb7c1f16aac47b65c41f809d48bd1'}
START, END, BASE = 0x1471a, 0x1473c, 0x8000

# Fixed independently transcribed records: pc, raw, op, rd, rs1, rs2, imm, flags.
EXPECTED = [
 (0x1471a,'a647','c.lwsp',15,2,None,72,'load32'),
 (0x1471c,'1317e500','slli',14,10,None,14,'shift5'),
 (0x14720,'4981','c.srli',10,10,None,18,'shift5'),
 (0x14722,'ca07','c.slli',15,15,None,18,'shift5'),
 (0x14724,'c983','c.srli',15,15,None,18,'shift5'),
 (0x14726,'d98f','c.or',15,15,14,None,'alu'),
 (0x14728,'bec4','c.swsp',None,2,15,72,'store32'),
 (0x1472a,'2306a104','sb',None,2,10,76,'store8'),
 (0x1472e,'f546','c.li',13,0,None,29,'signed6'),
 (0x14730,'1018','c.addi4spn',12,2,None,48,'unsigned10'),
 (0x14732,'9305000d','addi',11,0,None,208,'signed12'),
 (0x14736,'2685','c.mv',10,0,9,None,'alu'),
 (0x14738,'ef40efb1','jal',1,None,None,-48354,'signed21'),
]

# Exact C string literals, including quoting, escapes and the following jump.
BLOCK = '''    __asm__ volatile(
        ".option push\\n"
        ".option rvc\\n"
        ".Ldispatch23:\\n"
        "c.lwsp a5, 72(sp)\\n"
        "slli a4, a0, 14\\n"
        "c.srli a0, 18\\n"
        "c.slli a5, 18\\n"
        "c.srli a5, 18\\n"
        "c.or a5, a4\\n"
        "c.swsp a5, 72(sp)\\n"
        "sb a0, 76(sp)\\n"
        "c.li a3, 29\\n"
        "addi a2, sp, 48\\n"
        "li a1, 208\\n"
        "c.mv a0, s1\\n"
        "jal ra, tsl9_dispatch23_filter_8a56\\n"
        "c.j .Ldispatch23-0x682\\n"
        ".option pop\\n");'''


def need(ok, message):
    if not ok:
        raise ValueError(message)


def signed(v, bits):
    return v - (1 << bits) if v & (1 << (bits - 1)) else v


def decode(data, pc):
    need(len(data) >= 2, 'truncated halfword')
    h = int.from_bytes(data[:2], 'little')
    n = 4 if h & 3 == 3 else 2
    need(len(data) >= n and (n == 2 or h & 31 != 31), 'truncated/long instruction')
    rd = rs1 = rs2 = imm = None
    if n == 4:
        w = int.from_bytes(data[:4], 'little')
        op, d, f, s, t = w & 127, (w >> 7) & 31, (w >> 12) & 7, (w >> 15) & 31, (w >> 20) & 31
        if op == 0x13 and f == 1 and w >> 25 == 0:
            name, rd, rs1, imm, flags = 'slli', d, s, t, 'shift5'
        elif op == 0x13 and f == 0:
            name, rd, rs1, imm, flags = 'addi', d, s, signed(w >> 20, 12), 'signed12'
        elif op == 0x23 and f == 0:
            name, rs1, rs2, imm, flags = 'sb', s, t, signed(((w >> 25) << 5) | d, 12), 'store8'
        elif op == 0x6f:
            v = ((w >> 31) << 20) | (((w >> 12) & 255) << 12) | (((w >> 20) & 1) << 11) | (((w >> 21) & 1023) << 1)
            name, rd, imm, flags = 'jal', d, signed(v, 21), 'signed21'
        else:
            raise ValueError('unsupported 32-bit instruction')
    elif h & 0xe003 == 0x4002:
        rd = (h >> 7) & 31
        need(rd != 0, 'reserved lwsp')
        name, rs1, imm, flags = 'c.lwsp', 2, (((h >> 12) & 1) << 5) | (((h >> 4) & 7) << 2) | (((h >> 2) & 3) << 6), 'load32'
    elif h & 0xe003 == 0xc002:
        name, rs1, rs2, imm, flags = 'c.swsp', 2, (h >> 2) & 31, (((h >> 9) & 15) << 2) | (((h >> 7) & 3) << 6), 'store32'
    elif h & 0xec03 == 0x8001:
        rd = 8 + ((h >> 7) & 7)
        need(not h & 0x1000, 'RV32 shift width')
        name, rs1, imm, flags = 'c.srli', rd, (h >> 2) & 31, 'shift5'
    elif h & 0xe003 == 0x0002:
        rd = (h >> 7) & 31
        need(rd != 0 and not h & 0x1000, 'reserved RV32 slli')
        name, rs1, imm, flags = 'c.slli', rd, (h >> 2) & 31, 'shift5'
    elif h & 0xfc63 == 0x8c41:
        rd = 8 + ((h >> 7) & 7)
        name, rs1, rs2, flags = 'c.or', rd, 8 + ((h >> 2) & 7), 'alu'
    elif h & 0xe003 == 0x4001:
        rd = (h >> 7) & 31
        need(rd != 0, 'reserved li')
        name, rs1, imm, flags = 'c.li', 0, signed((((h >> 12) & 1) << 5) | ((h >> 2) & 31), 6), 'signed6'
    elif h & 0xe003 == 0x0000:
        imm = (((h >> 7) & 15) << 6) | (((h >> 11) & 3) << 4) | (((h >> 5) & 1) << 3) | (((h >> 6) & 1) << 2)
        need(imm != 0, 'reserved addi4spn')
        name, rd, rs1, flags = 'c.addi4spn', 8 + ((h >> 2) & 7), 2, 'unsigned10'
    elif h & 0xf003 == 0x8002:
        rd, rs2 = (h >> 7) & 31, (h >> 2) & 31
        need(rd != 0 and rs2 != 0, 'reserved mv')
        name, rs1, flags = 'c.mv', 0, 'alu'
    else:
        raise ValueError('unsupported compressed instruction')
    return (pc, data[:n].hex(), name, rd, rs1, rs2, imm, flags)


def validate(data, source):
    need(len(data) == 76800, 'BIN length')
    text = source.decode('utf-8').replace('\r\n', '\n')
    need(text.count(BLOCK) == 1, 'exact C instruction block')
    rows, pc = [], START
    while pc < END:
        row = decode(data[pc-BASE:END-BASE], pc)
        rows.append(row)
        pc += len(bytes.fromhex(row[1]))
    need(pc == END and rows == EXPECTED, 'instruction ledger mismatch')
    need(rows[-1][0] + rows[-1][6] == 0x8a56, 'jal target')
    return rows


def run():
    snapshots, errors, rows = {}, [], None
    for path, digest in PINS.items():
        try:
            snapshots[path] = path.read_bytes()
            need(hashlib.sha256(snapshots[path]).hexdigest() == digest, 'pre pin ' + str(path))
        except Exception as exc:
            errors.append(str(exc))
    if not errors:
        try:
            rows = validate(snapshots[BIN], snapshots[SOURCE])
        except Exception as exc:
            errors.append(str(exc))
    for path, digest in PINS.items():
        try:
            after = path.read_bytes()
            need(hashlib.sha256(after).hexdigest() == digest, 'post pin ' + str(path))
            need(path in snapshots and after == snapshots[path], 'input drift ' + str(path))
        except Exception as exc:
            errors.append(str(exc))
    bounded_passed = not errors
    return {'ok': bounded_passed, 'passed': False, 'bounded_passed': bounded_passed,
            'errors': errors, 'records': rows if bounded_passed else None,
            'inputs': ['a0', 's1', 'sp', 'word at sp+72'] if bounded_passed else None,
            'outputs_before_call': ['word at sp+72', 'byte at sp+76', 'a0=s1', 'a1=208', 'a2=sp+48', 'a3=29', 'a4', 'a5', 'ra=0x1473c'] if bounded_passed else None,
            'jal_target': 0x8a56 if bounded_passed else None}


if __name__ == '__main__':
    if sys.argv[1:]:
        result = {'ok': False, 'passed': False, 'bounded_passed': False,
                  'errors': ['unsupported arguments'], 'records': None,
                  'inputs': None, 'outputs_before_call': None, 'jal_target': None}
    else:
        result = run()
        # CLI status is global, not the bounded result returned by run().
        result['ok'] = False
    print(json.dumps(result, indent=2))
    sys.exit(1)
