#!/usr/bin/env python3
"""Offline byte-to-existing-listing check; does not decode or execute firmware."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
IMAGE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
EVIDENCE = ROOT / 'analysis/callback-dependencies-2026-10-24/evidence.json'
START, END, BASE = 0x11356, 0x11442, 0x8000
IMAGE_HASH = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
SPAN_HASH = '81f54f764a9e363e99d96bb4a2408924867addf7b76fd5211b50bed500d37f48'

def sha(data):
    return hashlib.sha256(data).hexdigest()

def main():
    image = IMAGE.read_bytes()
    assert sha(image) == IMAGE_HASH, 'image digest mismatch'
    span = image[START-BASE:END-BASE]
    assert len(span) == END-START and sha(span) == SPAN_HASH, 'span mismatch'
    evidence = json.loads(EVIDENCE.read_text(encoding='utf-8'))
    funcs = [f for f in evidence['selected_functions'] if f['name'] == 'tsl9_registered_callbacks_provider_11356']
    assert len(funcs) == 1
    f = funcs[0]
    assert f['end'] == END
    ops = f['operations']
    assert len(ops) == 83
    pc = START
    for op in ops:
        raw = bytes.fromhex(op['bytes'])
        assert op['addr'] == pc and len(raw) == op['size']
        assert len(raw) in (2, 4)
        assert len(raw) == (4 if raw[0] & 3 == 3 else 2)
        assert image[pc-BASE:pc-BASE+len(raw)] == raw, hex(pc)
        print(f"{pc:05x} {raw.hex():8} {op['opcode']}")
        pc += len(raw)
    assert pc == END
    # Decode the three direct JALs from raw instruction fields, independently
    # of the existing listing. This is not a complete instruction decoder.
    for addr, target in ((0x113be, 0x155d0), (0x11400, 0x10dcc), (0x1143a, 0x155d0)):
        ins = int.from_bytes(image[addr-BASE:addr-BASE+4], 'little')
        assert ins & 0x7f == 0x6f and (ins >> 7) & 31 == 1
        imm = ((ins >> 31) & 1) << 20 | ((ins >> 12) & 0xff) << 12 | ((ins >> 20) & 1) << 11 | ((ins >> 21) & 0x3ff) << 1
        if imm & (1 << 20): imm -= 1 << 21
        assert (addr + imm) & 0xffffffff == target
    print(f'OK image={IMAGE_HASH} span={SPAN_HASH} instructions={len(ops)} direct_jal=3')

if __name__ == '__main__':
    main()
