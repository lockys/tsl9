#!/usr/bin/env python3
"""Offline field decoding and symbolic register-transfer contract, not execution."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE, END = 0x8000, 0x1ac00
WINDOW = bytes.fromhex('b707040003a3c704b147b385f50297470020938727f032873146ae9701c5be853a850283ba853e85edbf')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def decode(window):
    require(len(window) == len(WINDOW), 'window length')
    # Independent instruction boundaries are assumed; field values and all
    # opcode/funct/reserved bits are checked, not just mnemonic labels.
    sizes = (4, 4, 2, 4, 4, 4, 2, 2, 2, 2, 2, 2, 2, 2, 2)
    names = ('lui', 'lw', 'c.li', 'mul', 'auipc', 'addi', 'c.mv',
             'c.li', 'c.add', 'c.beqz', 'c.mv', 'c.mv', 'c.jr', 'c.mv', 'c.mv')
    # The final c.j is checked separately; its displacement reaches c.jr.
    sizes += (2,)
    names += ('c.j',)
    expected = ('b7070400','03a3c704','b147','b385f502','97470020',
                '938727f0','3287','3146','ae97','01c5','be85','3a85',
                '0283','ba85','3e85','edbf')
    instructions = []
    off = 0
    for size, name, raw in zip(sizes, names, expected):
        actual = window[off:off + size]
        require(actual.hex() == raw, 'instruction fields at %#x (%s)' % (0x82a8 + off, name))
        instructions.append({'pc': hex(0x82a8 + off), 'bytes': actual.hex(), 'operation': name})
        off += size
    require(off == len(window), 'decode extent')
    # Explicitly extract the fields used for the transfer and return-address claim.
    lui = int.from_bytes(window[0:4], 'little')
    lw = int.from_bytes(window[4:8], 'little')
    jr = int.from_bytes(window[34:36], 'little')
    require((lui & 127, (lui >> 7) & 31, lui & 0xfffff000) == (0x37, 15, 0x40000), 'lui fields')
    require((lw & 127, (lw >> 7) & 31, (lw >> 12) & 7, (lw >> 15) & 31, lw >> 20) == (3, 6, 2, 15, 76), 'lw fields')
    require((jr & 3, jr >> 12, (jr >> 7) & 31, (jr >> 2) & 31) == (2, 8, 6, 0), 'c.jr fields')
    # AUIPC is relative to its own PC, not the start of the window.
    auipc = int.from_bytes(window[14:18], 'little')
    addi = int.from_bytes(window[18:22], 'little')
    imm = (addi >> 20) - (4096 if addi & 0x80000000 else 0)
    table = (0x82b6 + (auipc & 0xfffff000) + imm) & 0xffffffff
    require(table == 0x2000c1b8, 'pc-relative base')
    return {'instructions': instructions, 'slot': '0x4004c', 'slot_value': 'unknown',
            'table_base': hex(table), 'record_expression': '(0x2000c1b8 + 12 * entry_a1) mod 2^32',
            'nonzero_entry_a0': {'a0': 'entry_a2', 'a1': 'record_expression', 'a2': 12},
            'zero_entry_a0': {'a0': 'record_expression', 'a1': 'entry_a2', 'a2': 12},
            'requested_case': {'preconditions': ['entry_a0 != 0', 'entry_a1 == 5', 'entry_a2 == entry_sp + 36'],
                               'a0': 'entry_sp + 36', 'a1': '0x2000c1f4', 'a2': 12},
            'tail': {'pc': '0x82ca', 'encoding': '0283', 'kind': 'c.jr t1',
                     'equivalent': 'jalr x0, 0(t1)', 'target': 'loaded_word & ~1',
                     'ra': 'unchanged by decoded window', 'link_register': 'x0'}}


def guard(data):
    require(len(data) == END - BASE, 'reference length')
    require(digest(data) == SHA, 'reference SHA-256')
    return decode(data[0x82a8 - BASE:0x82d2 - BASE])


def report():
    before = BIN.read_bytes()
    result = guard(before)
    after = BIN.read_bytes()
    require(digest(after) == SHA and len(after) == END - BASE, 'post SHA-256 or length')
    return {'passed': False, 'overall': False, 'pre_sha256': digest(before), 'post_sha256': digest(after),
            'base': hex(BASE), 'end_exclusive': hex(END), 'contract': result,
            'boundary': 'instruction boundaries assumed at 0x82a8; not proof of reachability or code',
            'source_marker': 'src/native/receive/state_access.c: tsl9_feature_external_82a8 (local reconstruction, not independent provenance)',
            'unknown': 'installed slot content, target identity, function and provenance; no safety claim'}


def main():
    try:
        print(json.dumps(report(), indent=2))
    except (ValueError, OSError) as exc:
        print(json.dumps({'passed': False, 'overall': False, 'error': str(exc)}))
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
