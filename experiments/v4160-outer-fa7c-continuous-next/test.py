#!/usr/bin/env python3
"""Controlled continuous execution, including fail-closed and mutation controls."""
import hashlib
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import oracle


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def exercise(image, byte, last, current, mutate=False):
    record = bytes.fromhex('11220144') + bytes([byte]) + bytes.fromhex('66778899aabbcc')
    seen = []
    def observe(phase, pc, *args):
        if (phase, pc) in (('after', 0xc84e), ('before', 0xfa7c)):
            seen.append((phase, pc, args))
    case = (1, 0, 4, 1, 2, 165)
    if mutate:
        result = oracle._run(image, case, record, last=last, current=current,
                             observer=observe, outer_record=record, ret8202=0)
    else:
        result = oracle.run(image, case, record, last=last, current=current, observer=observe)
    check(len(seen) == 2, 'call or FA7C entry missing')
    target, callregs = seen[0][2]
    entryregs, entryram = seen[1][2]
    check(target == 0xfa7c and callregs == entryregs, 'register continuity at call')
    check((entryregs[1], entryregs[3], entryregs[10]) == (0xc852, oracle.GP, oracle.SP-28), 'call link/arguments')
    check(bytes(entryram[entryregs[10]+i] for i in range(12)) == record, 'upstream synthetic copy')
    return result, entryram


def expected_entry(byte, last, current):
    # Fixed outer-entry fixture: initial mappings, saved registers, copy and outer writes.
    ram = {0x2000bf26: 1, 0x2000bf25: 0, oracle.INDEX: 0,
           oracle.COUNT: 2, oracle.OUT: 165, oracle.CFG + 1: 4,
           oracle.GP + 284: 1, oracle.GP + 285: last, oracle.GP + 286: current}
    for i, value in enumerate(oracle.CFG.to_bytes(4, 'little')):
        ram[oracle.GP + 0x54 + i] = value
    ram.update((addr, 0xa5) for addr in range(oracle.SP - 64, oracle.SP))
    record = bytes.fromhex('11220144') + bytes([byte]) + bytes.fromhex('66778899aabbcc')
    for i, value in enumerate(record): ram[oracle.SP - 28 + i] = value
    for offset, value in ((-12, 0x87654321), (-8, 0x12345678), (-4, oracle.STOP)):
        for i, b in enumerate(value.to_bytes(4, 'little')): ram[oracle.SP + offset + i] = b
    return ram


def main():
    image = oracle.BIN.read_bytes()
    check(hashlib.sha256(image).hexdigest() == oracle.SHA, 'image identity')
    cases = [
        ('changed bit', 0x55, 0, 0, 0x12a08, (1,1,1), 0x53),
        ('nonboolean current', 0x54, 0, 2, 0x12a08, (1,0,2), 0x52),
        ('unchanged bit unequal current', 0x55, 1, 0, 0x12a08, (1,1,0), 0x52),
        ('equal zero', 0x54, 0, 0, 0x12a08, (1,0,0), 0x52),
        ('equal one', 0x55, 1, 1, 0x12a08, (1,1,1), 0x53),
    ]
    killed = False
    mutant = bytearray(image)
    mutant[0xfaca-0x8000:0xface-0x8000] = bytes.fromhex('93e76700')
    for name, byte, last, current, edge, state, finalbyte in cases:
        (pc, regs, memory, events), before = exercise(image, byte, last, current)
        entry = expected_entry(byte, last, current)
        check(before == entry, name + ': full FA7C entry RAM')
        expected = dict(entry)
        for i, v in enumerate(state): expected[oracle.GP+284+i] = v
        expected[oracle.SP-28+4] = finalbyte
        check(pc == edge and regs[1] == 0xc852, name + ': edge/link')
        check(regs[3] == oracle.GP and regs[10] == oracle.SP-28, name + ': preserved arguments')
        check(memory == expected, name + ': full shared mapped RAM')
        check(any(e[0] == 'synthetic 8202' for e in events) and any(e[0] == 'synthetic 82a8' for e in events), name + ': hooks')
        (badpc, badregs, badmem, _), badentry = exercise(mutant, byte, last, current, True)
        check(badentry == entry, name + ': mutant entry RAM')
        affected = oracle.SP - 28 + 4
        check(badmem[affected] == (finalbyte | 4), name + ': mutant affected byte')
        killed |= badmem[affected] != expected[affected]
    # The zero initial index selects s0=1 and upstream mode 2, without injection.
    mode2_entry = []
    def observe_mode2(phase, pc, *args):
        if (phase, pc) == ('before', 0xfa7c):
            mode2_entry.append(args)
    mode2_record = bytes.fromhex('112201445566778899aabbcc')
    pc, regs, memory, _ = oracle.run(image, (1,0,4,0,2,165), mode2_record,
                                      observer=observe_mode2)
    check(len(mode2_entry) == 1, 'mode 2 FA7C entry missing')
    entryregs, entryram = mode2_entry[0]
    expected = expected_entry(0x55, 0, 0)
    expected[oracle.INDEX] = 1
    expected[oracle.GP + 284] = 2
    check(entryregs[8] == 1 and entryregs[1] == 0xc852 and entryram == expected,
          'mode 2 entry state')
    expected[oracle.GP + 285] = 1
    expected[oracle.GP + 286] = 1
    expected[oracle.SP - 28 + 4] = 0x57
    check(pc == 0x12a08 and regs[1] == 0xc852 and memory == expected,
          'mode 2 tail or full mapped RAM')
    # Change the mode-2 OR immediate from 6 to 2, preserving a valid instruction.
    mode2_mutant = bytearray(image)
    check(mode2_mutant[0xfadc-0x8000:0xfae0-0x8000] == bytes.fromhex('93e76700'),
          'mode 2 instruction identity')
    mode2_mutant[0xfadc-0x8000:0xfae0-0x8000] = bytes.fromhex('93e72700')
    try:
        oracle.run(mode2_mutant, (1,0,4,0,2,165), mode2_record)
    except RuntimeError as exc:
        check(str(exc) == 'image SHA-256 mismatch', 'mode 2 identity rejection')
    else:
        raise RuntimeError('mode 2 mutant accepted by public runner')
    badpc, badregs, badmem, _ = oracle._run(mode2_mutant, (1,0,4,0,2,165),
        mode2_record, outer_record=mode2_record, ret8202=0)
    check(badpc == 0x12a08 and badregs[1] == 0xc852 and
          badmem[oracle.SP - 28 + 4] == 0x53 and
          badmem[oracle.SP - 28 + 4] != expected[oracle.SP - 28 + 4],
          'mode 2 mutant affected byte')
    # An observer can mutate the caller's buffer, but not the verified snapshot.
    mutable = bytearray(image)
    record = bytes.fromhex('112201445566778899aabbcc')
    baseline = oracle.run(image, (1,0,4,1,2,165), record)
    mutations = []
    def mutate_during_run(phase, pc, *args):
        if phase == 'before' and pc == 0xfa7c:
            mutable[0xfa7c-0x8000:0xfa80-0x8000] = bytes(4)
            mutations.append(pc)
    actual = oracle.run(mutable, (1,0,4,1,2,165), record, observer=mutate_during_run)
    check(mutations == [0xfa7c] and mutable != image, 'observer mutation not exercised')
    check(actual == baseline, 'execution did not use verified immutable snapshot')
    # Disabled outer entry returns directly to STOP using the same result shape.
    pc, regs, ram, events = oracle.run(image, (0,0,4,1,2,165), record)
    check(pc == oracle.STOP and isinstance(regs, tuple) and len(regs) == 32
          and isinstance(ram, dict) and isinstance(events, list), 'STOP result shape')
    check(regs[2] == oracle.SP and regs[8:10] == (0x12345678, 0x87654321)
          and ram[0x2000bf26] == 0, 'STOP state')
    # A separate deliberately injected FA7C state tests the return instruction;
    # the continuous upstream path supplies mode 1 or 2, not this mode 0.
    snapshots = []
    rec = bytes.fromhex('112201445466778899aabbcc')
    def capture(phase, addr, *args):
        if phase == 'before' and addr == 0xfa7c:
            snapshots.append(args)
    oracle.run(image, (1,0,4,1,2,165), rec, observer=capture)
    check(len(snapshots) == 1, 'missing entry snapshot')
    entryregs, entryram = snapshots[0]
    entryram[oracle.GP+284] = 0
    pc, regs, ram, _ = oracle._run(image, (1,0,4,1,2,165), rec,
        replay=(0xfa7c, entryregs, entryram), outer_record=rec, ret8202=0)
    check(pc == 0xc852 and regs[1] == 0xc852 and ram == entryram,
          'injected mode-0 return/link or RAM')
    # Byte 2 zero skips the FA7C call and reaches the same outer boundary.
    skipped = bytearray.fromhex('112200445566778899aabbcc')
    seen = []
    pc, regs, memory, events = oracle.run(image, (1,0,4,1,2,165), skipped,
        observer=lambda phase, addr, *args: seen.append(addr) if phase == 'before' else None)
    check(pc == 0xc852 and 0xfa7c not in seen and 0xc84e not in seen,
          'zero selector must bypass FA7C')
    check(killed, 'valid opcode mutation survived')
    try:
        oracle.run(mutant, (1,0,4,1,2,165), bytes(12))
    except RuntimeError as exc:
        check(str(exc) == 'image SHA-256 mismatch', 'wrong rejection')
    else:
        raise RuntimeError('mutated image accepted')
    print('PASS: image identity and observer mutation; six continuous mode-1/2 cases, STOP, injected return and bypass; registers and RAM; valid opcode mutation rejected and detected')

if __name__ == '__main__':
    main()
