#!/usr/bin/env python3
"""Offline, bounded instruction-field audit; no execution or register simulation."""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'experiments/v4160-d472-pic-pure-c-turn7/original-ota_dispatch_146ac.inc'
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PINS = ((SOURCE, 999, '99e9dda0e4dcbc1717ef6b850dd006c588d3116d967f74ec87a560a3525ff466'),
        (BIN, 76800, '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'))
START, END, IMAGE_BASE = 0x146ac, 0x146c6, 0x8000

# Independently transcribed from the original assembly listing, including the
# first transfer; literal encodings also pin every non-memory instruction.
EXPECTED = (
    (0x146ac, 4, 0x3ff57513, None), # andi a0,a0,1023
    (0x146b0, 4, 0x01251793, None), # slli a5,a0,18
    (0x146b4, 2, 0x4516, ('load', 'c.lwsp', 4, 2, 68, 10)),
    (0x146b6, 4, 0xf0040737, None), # lui a4,0xf0040
    (0x146ba, 2, 0x177d, None), # c.addi a4,-1
    (0x146bc, 2, 0x8d79, None), # c.and a0,a4
    (0x146be, 2, 0x8d5d, None), # c.or a0,a5
    (0x146c0, 2, 0xc2aa, ('store', 'c.swsp', 4, 2, 68, 10)),
    (0x146c2, 4, 0xdb1f80ef, None), # jal ra,d472
)


def pinned_read():
    values = []
    for path, size, digest in PINS:
        data = path.read_bytes()
        if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
            raise ValueError('pin mismatch: ' + str(path.relative_to(ROOT)))
        values.append(data)
    return values


def decode(data):
    if len(data) != END - START:
        raise ValueError('wrong window length')
    result = []
    pc = START
    for address, width, opcode, expected_memory in EXPECTED:
        if pc != address or pc + width > END:
            raise ValueError('instruction boundary mismatch')
        pos = pc - START
        half = int.from_bytes(data[pos:pos + 2], 'little')
        actual_width = 2 if half & 3 != 3 else 4
        if actual_width != width:
            raise ValueError('instruction width mismatch at ' + hex(pc))
        word = int.from_bytes(data[pos:pos + width], 'little')
        memory = None
        # Decode the actual compressed opcode and operands, not the listing.
        if width == 2 and (half & 3) == 2:
            funct3 = (half >> 13) & 7
            if funct3 == 2:  # C.LWSP: uimm[5|4:2|7:6]
                reg = (half >> 7) & 31
                if reg == 0:
                    raise ValueError('reserved c.lwsp')
                offset = ((half >> 12) & 1) << 5 | ((half >> 4) & 7) << 2 | ((half >> 2) & 3) << 6
                memory = ('load', 'c.lwsp', 4, 2, offset, reg)
            elif funct3 == 6:  # C.SWSP: uimm[5:2|7:6]
                offset = ((half >> 9) & 15) << 2 | ((half >> 7) & 3) << 6
                memory = ('store', 'c.swsp', 4, 2, offset, (half >> 2) & 31)
        if word != opcode or memory != expected_memory:
            raise ValueError('opcode or memory fields mismatch at ' + hex(pc))
        if memory is not None:
            result.append(dict(pc=hex(pc), access=memory[0], opcode=memory[1],
                               width_bytes=memory[2], base='x' + str(memory[3]),
                               offset=memory[4], reg='x' + str(memory[5])))
        pc += width
    if pc != END:
        raise ValueError('incomplete coverage')
    return result


def run():
    before = pinned_read()
    window = before[1][START - IMAGE_BASE:END - IMAGE_BASE]
    memory = decode(window)
    # Every single actual window bit is flipped in memory, independently.
    count = 0
    for index in range(len(window)):
        for bit in range(8):
            mutant = bytearray(window)
            mutant[index] ^= 1 << bit
            try:
                decode(mutant)
            except ValueError:
                count += 1
            else:
                raise ValueError('undetected mutation at byte %d bit %d' % (index, bit))
    after = pinned_read()
    if before != after:
        raise ValueError('inputs changed during analysis')
    return {'passed': False, 'bounded_passed': True, 'range': ['0x146ac', '0x146c6'], 'memory': memory,
            'single_bit_mutations_rejected': count,
            'callee_memory': 'unknown', 'register_state': 'unknown'}


def main():
    try:
        result = run()
    except (OSError, ValueError) as exc:
        print(json.dumps({'passed': False, 'bounded_passed': False, 'error': str(exc)}))
        return 1
    print(json.dumps(result, indent=2))
    return 1


if __name__ == '__main__':
    sys.exit(main())
