#!/usr/bin/env python3
"""Bounded raw RISC-V address-candidate scan; not an instruction boundary oracle."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IMAGE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA256 = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE, END = 0x8000, 0x1ac00
START, STOP = 0x1a6a0, 0x1a6b8


def signed12(value):
    return value - 4096 if value & 0x800 else value


def scan(data, base=BASE):
    """Scan every halfword for adjacent 32-bit LUI/AUIPC + ADDI/load and every byte for literals."""
    pairs, literals = [], []
    for i in range(0, len(data) - 7, 2):
        hi = int.from_bytes(data[i:i+4], 'little')
        lo = int.from_bytes(data[i+4:i+8], 'little')
        kind, rd = hi & 0x7f, (hi >> 7) & 31
        op, funct3, rs1 = lo & 0x7f, (lo >> 12) & 7, (lo >> 15) & 31
        if kind not in (0x17, 0x37) or rd == 0 or rs1 != rd:
            continue
        if not ((op == 0x13 and funct3 == 0) or (op == 3 and funct3 in (0, 1, 2, 4, 5))):
            continue
        value = ((base + i if kind == 0x17 else 0) + (hi & 0xfffff000) + signed12(lo >> 20)) & 0xffffffff
        if START <= value < STOP:
            pairs.append({'pc': base+i, 'second_pc': base+i+4, 'target': value,
                          'high': 'auipc' if kind == 0x17 else 'lui',
                          'low': 'addi' if op == 0x13 else 'load', 'raw': data[i:i+8].hex()})
    for i in range(len(data) - 3):
        value = int.from_bytes(data[i:i+4], 'little')
        if START <= value < STOP:
            literals.append({'pc': base+i, 'value': value})
    return {'pairs': pairs, 'literals': literals}


def main():
    data = IMAGE.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if len(data) != END-BASE or digest != SHA256:
        raise ValueError('original APP length or SHA-256 mismatch')
    print(json.dumps({'image_sha256': digest, 'image_range': [BASE, END],
                      'target_range': [START, STOP], 'results': scan(data)}, indent=2))


if __name__ == '__main__':
    main()
