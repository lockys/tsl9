#!/usr/bin/env python3
"""Selected synthetic outer-to-callback path, ending at the caller branch."""
import hashlib
import outer_input_probe as outer
import caller_abi_probe as caller

PREFIX = bytes.fromhex('411122c4aa852a8417050000130585c706c6eff07fee')
CALLER = bytes.fromhex('4111aa872e8522c406c682972a8411cd')
LEAF = bytes.fromhex('034535007115133515008280')


def check(ok, message):
    if not ok:
        raise ValueError(message)


def window(raw, address, expected):
    start = address - 0x8000
    check(start >= 0 and raw[start:start + len(expected)] == expected, 'window identity')


def run(raw, registers, memory):
    """Mutates memory, including on failure; no rollback or continuation is modeled."""
    check(len(raw) == 76800 and hashlib.sha256(raw).hexdigest() == outer.SHA, 'image identity')
    window(raw, 0x10944, PREFIX)
    window(raw, 0x1083c, CALLER)
    window(raw, 0x105c4, LEAF)
    check(len(registers) == 32 and all(isinstance(x, int) and 0 <= x <= outer.MASK for x in registers), 'registers')
    check(all(isinstance(a, int) and 0 <= a <= outer.MASK and isinstance(v, int) and 0 <= v <= 255 for a, v in memory.items()), 'RAM bytes')
    sp, ptr = registers[2], registers[10]
    check(sp >= 32 and sp % 4 == 0 and ptr <= outer.MASK - 3, 'stack or input bounds')
    check(not (set(range(ptr, ptr + 4)) & set(range(sp - 32, sp))), 'input/frame alias')
    check(all(a in memory for a in range(sp - 32, sp)) and all(a in memory for a in range(ptr, ptr + 4)), 'unmapped RAM')
    r, memory, trace = outer.run(raw, registers, memory)
    check(r[10] == ptr and r[2] == sp, 'outer handoff')
    # 10944..10956: exact byte guard above, compressed instructions use the
    # existing caller decoder; the three 32-bit effects are explicitly bounded.
    pc = 0x10944
    while pc != 0x1083c:
        if pc == 0x1094c:
            r[10], pc = pc, pc + 4  # AUIPC a0,0
        elif pc == 0x10950:
            r[10], pc = (r[10] - 904) & outer.MASK, pc + 4
        elif pc == 0x10956:
            r[1], pc = pc + 4, 0x1083c
        else:
            check(pc in (0x10944, 0x10946, 0x10948, 0x1094a, 0x10954), 'prefix PC')
            pc = caller.step(raw, pc, r, memory)
    check(r[10] == 0x105c4 and r[11] == ptr and r[8] == ptr and r[1] == 0x1095a, 'prefix handoff')
    while pc != 0x105c4:
        check(pc in (0x1083c, 0x1083e, 0x10840, 0x10842, 0x10844, 0x10846), 'callback PC')
        pc = caller.step(raw, pc, r, memory)
    check(r[10] == ptr and r[1] == 0x10848, 'callback handoff')
    # The leaf executor starts fresh registers and uses a sentinel ra. Verify its
    # entire non-a0 register footprint before transferring only the result.
    out, before, access, ret = caller.leaf.execute(LEAF, ptr, memory)
    check(access == [('read', ptr + 3, 1)] and ret == before[1], 'leaf access/return')
    check(all(out[i] == before[i] for i in range(32) if i != 10), 'leaf clobber')
    r[10] = out[10]
    pc = caller.step(raw, 0x10848, r, memory)
    check(pc == 0x1084a, 'return boundary')
    pc = caller.step(raw, pc, r, memory)
    check(pc == (0x10866 if r[10] == 0 else 0x1084c), 'branch')
    return {'result': r[10], 'branch': pc, 'registers': r, 'memory': memory, 'outer_trace': trace}
