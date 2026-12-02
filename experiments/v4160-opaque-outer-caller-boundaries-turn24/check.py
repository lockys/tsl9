#!/usr/bin/env python3
"""Static, bounded re-decode of four turn23 leads; no target execution."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PINS = {
    BIN: '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
    'src/native/receive/incoming_protocol.c': 'b021f2bb67c04655bd35067df4bebe7a9b6a5ca0e964acfeba66d480eceefc4d',
    'src/native/receive/state_events.c': 'c33e586aa7fd0eea2aef5367f3408675aa4615fc5e2d50d2243cc7a3350d55cf',
    'src/native/receive/feature_dispatch_handlers.c': 'fe42a40106ede68cb20b86ae75b4db40a22cfb4524ce8d92785cc357d9df0dfd',
    'src/native/receive/action_dispatch.c': '9e90217aa02b7e20fdd444a7a637d60c18a9b4da364c4337fe1004012aa06f23',
}
BASE = 0x8000
# Leads are not evidence: every field is checked independently against actual BIN.
LEADS = ((0x8a48, 'efb0e060', 'JAL', 1, 46606, 0x14056),
         (0x13cd2, '45af', 'C.J', 0, 1968, 0x14482),
         (0x15248, '05b4', 'C.J', 0, -1504, 0x14c68),
         (0x16098, 'efe5ef90', 'JAL', 11, -7922, 0x141a6))


def signed(n, bits):
    return n - (1 << bits) if n & (1 << (bits - 1)) else n


def decode(raw, pc):
    if len(raw) < 2:
        raise ValueError('truncated halfword')
    h = int.from_bytes(raw[:2], 'little')
    if h & 3 == 1 and h >> 13 in (1, 5):
        imm = ((h >> 12 & 1) << 11 | (h >> 11 & 1) << 4 | (h >> 9 & 3) << 8 |
               (h >> 8 & 1) << 10 | (h >> 7 & 1) << 6 | (h >> 6 & 1) << 7 |
               (h >> 3 & 7) << 1 | (h >> 2 & 1) << 5)
        kind, rd, size, disp = ('C.JAL' if h >> 13 == 1 else 'C.J'), (1 if h >> 13 == 1 else 0), 2, signed(imm, 12)
    elif h & 127 == 0x6f and len(raw) >= 4:
        w = int.from_bytes(raw[:4], 'little')
        imm = ((w >> 31 & 1) << 20 | (w >> 21 & 1023) << 1 | (w >> 20 & 1) << 11 | (w >> 12 & 255) << 12)
        kind, rd, size, disp = 'JAL', (w >> 7) & 31, 4, signed(imm, 21)
    else:
        raise ValueError('not a complete JAL/C.J/C.JAL')
    return {'pc': pc, 'bytes': raw[:size].hex(), 'kind': kind, 'rd': rd,
            'displacement': disp, 'target': (pc + disp) & 0xffffffff}


def walk(data, entry, pc):
    if entry & 1 or pc & 1 or not BASE <= entry <= pc < BASE + len(data):
        raise ValueError('invalid walk bounds')
    cur, lengths = entry, []
    while cur < pc:
        off = cur - BASE
        if off + 2 > len(data):
            raise ValueError('truncated halfword')
        h = int.from_bytes(data[off:off+2], 'little')
        if h & 3 != 3:
            size = 2
        elif h & 31 != 31:
            size = 4
        else:
            raise ValueError('unsupported long instruction')
        if cur + size > pc or off + size > len(data):
            raise ValueError('PC inside instruction or truncated')
        lengths.append(size)
        cur += size
    return {'steps': len(lengths), 'compressed': lengths.count(2), '32bit': lengths.count(4)}


def inspect(data, sources):
    if len(data) != 76800:
        raise ValueError('BIN size mismatch')
    # Exact source annotations identify regions, not necessarily original function entries.
    checks = [
        ('src/native/receive/incoming_protocol.c', b'/* Original0x888C..0x8898. */\nREGION void tsl9_incoming_entry_888c(void)'),
        ('src/native/receive/state_events.c', b'/* Original0x13CC4-0x13CD4. */\nREGION void tsl9_events_13cc4(void)'),
        ('src/native/receive/feature_dispatch_handlers.c', b'/* Original [0x15246,0x1524a). */\nREGION void tsl9_feature_handler_15246(void)'),
        ('src/native/receive/action_dispatch.c', b'/* Original0x1608A..0x1609A. */\nREGION void tsl9_record_dispatch_block_1608a(void)'),
    ]
    for path, needle in checks:
        if sources[path].count(needle) != 1:
            raise ValueError('missing or ambiguous source annotation: ' + path)
    records = []
    for i, (pc, raw, kind, rd, disp, target) in enumerate(LEADS):
        item = decode(data[pc-BASE:pc-BASE+4], pc)
        expected = {'pc': pc, 'bytes': raw, 'kind': kind, 'rd': rd, 'displacement': disp, 'target': target}
        if item != expected:
            raise ValueError('candidate field mismatch at %#x' % pc)
        item['source_annotation'] = {'path': checks[i][0], 'text': checks[i][1].decode()}
        item['boundary'] = 'unresolved'
        if i == 0:
            item['entry'] = 0x888c
            item['walk'] = walk(data, 0x888c, pc)
            item['boundary'] = 'conditional on explicit original entry and linear RV32C/32-bit walk'
        records.append(item)
    return records


def run(root=ROOT):
    try:
        before = {name: (root / name).read_bytes() for name in PINS}
        for name, data in before.items():
            if hashlib.sha256(data).hexdigest() != PINS[name]:
                raise ValueError('pre hash mismatch: ' + name)
        records = inspect(before[BIN], before)
        after = {name: (root / name).read_bytes() for name in PINS}
        if any(after[name] != before[name] or hashlib.sha256(after[name]).hexdigest() != PINS[name] for name in PINS):
            raise ValueError('post hash mismatch')
        return {'passed': False, 'bounded_checks_passed': True, 'pre_sha256': PINS, 'post_sha256': PINS, 'records': records}
    except (OSError, ValueError) as exc:
        return {'passed': False, 'bounded_checks_passed': False, 'error': str(exc)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, default=ROOT)
    args = parser.parse_args()
    print(json.dumps(run(args.root), indent=2))
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
