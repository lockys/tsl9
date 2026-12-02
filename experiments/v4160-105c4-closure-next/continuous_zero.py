#!/usr/bin/env python3
"""Bounded continuous callback and zero return, using one register file and RAM."""
import hashlib
import outer_input_probe as outer
import caller_abi_probe as caller
import outer_to_leaf_composition as composition

EXTRA = {0x10866: bytes.fromhex('2285b240224441018280'),
         0x1095a: bytes.fromhex('2dc1')}


def check(ok, why):
    if not ok:
        raise ValueError(why)


def run(raw, registers, memory):
    check(len(raw) == 76800 and hashlib.sha256(raw).hexdigest() == outer.SHA, 'image identity')
    for address, blob in [(0x10944, composition.PREFIX), (0x1083c, composition.CALLER),
                          (0x105c4, composition.LEAF), *EXTRA.items()]:
        composition.window(raw, address, blob)
    for address, blob in outer.WINDOWS.items():
        composition.window(raw, address, bytes.fromhex(blob))
    check(len(registers) == 32 and all(isinstance(x, int) and 0 <= x <= outer.MASK for x in registers), 'registers')
    check(all(isinstance(a, int) and 0 <= a <= outer.MASK and isinstance(v, int) and 0 <= v <= 255 for a, v in memory.items()), 'RAM bytes')
    sp, ptr = registers[2], registers[10]
    check(sp >= 32 and sp % 4 == 0 and ptr <= outer.MASK - 3, 'stack or input bounds')
    check(not (set(range(ptr, ptr + 4)) & set(range(sp - 32, sp))), 'input/frame alias')
    check(0x2000bfb5 not in range(sp - 32, sp) and
          0x2000bfb5 not in range(ptr, ptr + 4), 'mode byte alias')
    check(all(a in memory for a in range(sp - 32, sp)) and all(a in memory for a in range(ptr, ptr + 4)), 'unmapped RAM')
    r, memory, trace = outer.run(raw, registers, memory)
    pc = 0x10944  # outer.run stops here before fetching this instruction
    events, steps = [], []
    allowed = {0x10944, 0x10946, 0x10948, 0x1094a, 0x1094c, 0x10950, 0x10954, 0x10956,
               0x1083c, 0x1083e, 0x10840, 0x10842, 0x10844, 0x10846,
               0x105c4, 0x105c8, 0x105ca, 0x105ce, 0x10848, 0x1084a,
               0x10866, 0x10868, 0x1086a, 0x1086c, 0x1086e, 0x1095a}
    for _ in range(64):
        if pc in (0x1084c, 0x109bc):
            return {'pc': pc, 'registers': r, 'memory': memory, 'events': events,
                    'steps': steps, 'outer_trace': trace}
        check(pc in allowed, 'unexpected PC %#x' % pc)
        steps.append((pc, r[1], r[2], r[8], r[10]))
        if pc == 0x1094c:
            r[10], pc = pc, pc + 4
        elif pc == 0x10950:
            r[10], pc = (r[10] - 904) & outer.MASK, pc + 4
        elif pc == 0x10956:
            r[1], pc = pc + 4, 0x1083c
        elif pc == 0x105c4:  # LBU a0,3(a0)
            addr = (r[10] + 3) & outer.MASK
            check(addr in memory, 'unmapped leaf read')
            events.append((pc, 'read', addr, 1, memory[addr]))
            r[10], pc = memory[addr], pc + 4
        elif pc == 0x105c8:  # C.ADDI a0,-4
            r[10], pc = (r[10] - 4) & outer.MASK, pc + 2
        elif pc == 0x105ca:  # SLTIU a0,a0,1
            r[10], pc = int(r[10] < 1), pc + 4
        elif pc in (0x105ce, 0x1086e):  # C.JR ra
            pc = r[1] & ~1
        elif pc in (0x10868, 0x1086a):  # C.LWSP
            addr = r[2] + (12 if pc == 0x10868 else 8)
            check(addr <= outer.MASK - 3 and addr % 4 == 0 and all(addr+i in memory for i in range(4)), 'unmapped stack read')
            value = sum(memory[addr+i] << (8*i) for i in range(4))
            events.append((pc, 'read', addr, 4, value))
            r[1 if pc == 0x10868 else 8] = value
            pc += 2
        else:
            if pc in (0x10946, 0x10954, 0x10842, 0x10844):
                h = caller.half(raw, pc)
                rs = (h >> 2) & 31
                imm = ((h >> 9) & 15) * 4 | ((h >> 7) & 3) * 64
                events.append((pc, 'write', (r[2] + imm) & outer.MASK, 4, r[rs]))
            pc = caller.step(raw, pc, r, memory)
    raise ValueError('step limit')
