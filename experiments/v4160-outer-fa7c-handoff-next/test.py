#!/usr/bin/env python3
"""Bounded, explicitly stopped composition of the two existing byte oracles."""
import hashlib
import importlib.util
from pathlib import Path
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


outer = module('outer_oracle', 'experiments/v4160-c7e8-outer-expiry-next/oracle.py')
fa = module('fa_decoder', 'experiments/v4160-fa7c-record-normalize-next/test.py')


def check(value, message):
    if not value:
        raise RuntimeError(message)


class Stop(Exception):
    pass


def handoff(image, record, last, current):
    captured = {}
    def entry(phase, pc, *args):
        if phase == 'before' and pc == 0xc7e8:
            captured['entry'] = (pc, args[0], args[1])
            raise Stop
    case = (1, 0, 4, 1, 2, 165)
    try:
        outer.run(image, case, record, observer=entry, outer_record=record, ret8202=0)
    except Stop:
        pass
    check('entry' in captured, 'missing entry')
    pc, regs, ram = captured.pop('entry')
    ram[outer.GP + 285], ram[outer.GP + 286] = last, current
    def observe(phase, pc, *args):
        if phase == 'before' and pc == 0xc84e:
            captured['ram'] = args[1]
        if phase == 'after' and pc == 0xc84e:
            captured['target'], captured['regs'] = args
            raise Stop
    try:
        outer.run(image, case, record, observer=observe, replay=(pc, regs, ram),
                  outer_record=record, ret8202=0)
    except Stop:
        pass
    check(set(captured) == {'ram', 'target', 'regs'}, 'handoff not reached')
    r, memory = captured['regs'], captured['ram']
    check((captured['target'], r[1], r[3], r[10]) ==
          (0xfa7c, 0xc852, outer.GP, outer.SP - 28), 'handoff registers')
    check(bytes(memory[r[10]+i] for i in range(12)) == record, 'copy mismatch')
    return memory, r[3], r[10]


def decode(memory, gp, rec, code):
    # Relocate one contiguous RAM image, preserving relative addresses and aliases.
    base, end = outer.GP, outer.SP
    check(all(base <= a < end for a in (gp, gp+286, rec, rec+11)), 'unrepresentable addresses')
    buf = bytearray(end-base)
    for addr, value in memory.items():
        if base <= addr < end:
            buf[addr-base] = value
    before = bytes(buf)
    edge = fa.replay(buf, gp-base, rec-base, code)
    # Round-trip all mapped bytes, including the actual stack buffer and GP bytes.
    after = dict(memory)
    for addr in memory:
        if base <= addr < end:
            after[addr] = buf[addr-base]
    check(all(buf[i] == before[i] for i in range(len(buf))
              if base+i not in memory), 'decoder touched unmapped RAM')
    return edge, after


def main():
    image = outer.BIN.read_bytes()
    check(hashlib.sha256(image).hexdigest() == outer.SHA == fa.PIN, 'image SHA-256')
    code = image[0xfa7c-0x8000:0xfae6-0x8000]
    fa.validate(code)
    rec = bytes.fromhex('112201445566778899aabbcc')
    # Fixed expectations derived from the mode-1 field rewrite, bit transition,
    # full-byte comparison, and conditional tail edge, not from either oracle.
    cases = [
        ('changed bit', 0x55, 0, 0, 1, bytes.fromhex('010101'), 0x53),
        ('nonboolean current', 0x54, 0, 2, 1, bytes.fromhex('010002'), 0x52),
        ('unchanged bit', 0x55, 1, 0, 1, bytes.fromhex('010100'), 0x52),
    ]
    mutant = bytearray(code)
    mutant[0xfaca-0xfa7c:0xface-0xfa7c] = bytes.fromhex('93e76700')
    killed = False
    for name, byte, last, current, edge_expected, gp_expected, byte_expected in cases:
        record = rec[:4] + bytes([byte]) + rec[5:]
        memory, gp, ptr = handoff(image, record, last, current)
        check(bytes(memory[gp+i] for i in (284,285,286)) == bytes((1,last,current)), name + ' handoff GP')
        edge, actual = decode(memory, gp, ptr, code)
        expected = dict(memory)
        for i, b in enumerate(gp_expected): expected[gp+284+i] = b
        expected[ptr+4] = byte_expected
        check(edge == edge_expected and actual == expected, name + ' full mapped RAM/edge')
        check(bytes(actual[ptr+i] for i in range(12)) == record[:4]+bytes([byte_expected])+record[5:], name + ' record')
        bad_edge, bad = decode(memory, gp, ptr, mutant)
        killed |= (bad_edge, bad) != (edge_expected, expected)
    check(killed, 'valid opcode mutation survived')
    print('PASS: pinned image; 3 fixed scenarios; relocated mapped RAM and 12-byte records; opcode mutation detected')


if __name__ == '__main__':
    main()
