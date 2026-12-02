#!/usr/bin/env python3
"""Offline raw halfword-aligned adjacent AUIPC/ADDI candidate scan, not CFG analysis."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PAYLOAD = ROOT / 'src/native/tx_candidate/full-image-payload.json'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
PAYLOAD_SHA = '78f8a5e0dbad6ca5ed58b0984d61365045f6bf53755aa8a20ebdec9af9e4a20a'
BASE, TARGET = 0x8000, 0x1a69c


def digest(b):
    return hashlib.sha256(b).hexdigest()


def scan(b):
    hits = []
    for off in range(0, len(b) - 7, 2):
        a = int.from_bytes(b[off:off+4], 'little')
        c = int.from_bytes(b[off+4:off+8], 'little')
        rd = (a >> 7) & 31
        if a & 127 != 0x17 or not rd or c & 0x707f != 0x13 or (c >> 15) & 31 != rd:
            continue
        upper = a & 0xfffff000
        imm = c >> 20
        imm -= (imm & 0x800) * 2
        if (BASE + off + upper + imm) & 0xffffffff == TARGET:
            hits.append((BASE + off, rd, (c >> 7) & 31))
    return hits


def verify(b, payload):
    if len(b) != 76800 or digest(b) != SHA or digest(payload) != PAYLOAD_SHA:
        raise ValueError('input identity mismatch')
    ranges = json.loads(payload)['ranges']
    item = next(x for x in ranges if x['start'] == TARGET and x['end'] == TARGET + 4)
    value = bytes.fromhex(item['hex'])
    if value != b[TARGET-BASE:TARGET-BASE+4] or digest(value) != item['sha256']:
        raise ValueError('payload mismatch')
    hits = scan(b)
    if (0x131aa, 11, 11) not in hits:
        raise ValueError('expected reference absent')
    # The copy call uses a fresh pointer, length 4, and slot 0x4004c.
    if b[0x131a0-BASE:0x131b6-BASE].hex() != '938741058843fc441146977500009385254f31058297':
        raise ValueError('reader window mismatch')
    return {'original_sha256': SHA, 'base': hex(BASE), 'target': hex(TARGET),
            'file_offset': hex(TARGET-BASE), 'bytes_hex': value.hex(),
            'adjacent_auipc_addi_candidates': [[hex(pc), rs, rd] for pc, rs, rd in hits]}


if __name__ == '__main__':
    print(json.dumps(verify(BIN.read_bytes(), PAYLOAD.read_bytes()), indent=2))
