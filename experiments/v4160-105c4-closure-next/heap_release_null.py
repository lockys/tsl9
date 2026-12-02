"""Conditional V1.31 candidate heap entry through its zero-argument return."""
import heap_copy_bridge as bridge
import heap_release_entry as entry
import reference_40068 as ref

BRANCH, STORE, RET, NONZERO = 0x20000120, 0x20000122, 0x20000126, 0x20000128
TAIL = bytes.fromhex('01e523a607218280')


def validate(heap):
    entry.validate_heap(heap)
    bridge.require(heap[BRANCH-entry.ENTRY:NONZERO-entry.ENTRY] == TAIL, 'null path ledger')


def run(heap, regs, memory):
    """Execute prefix, branch and null store, stopping *before* RET or nonzero path.

    Instructions are immutable input; memory is synthetic and successful word
    operations are atomic. No physical MMIO or instruction cache is modeled.
    A fault raises; earlier successful memory effects remain observable, but the
    internally created machine state is not returned on failure.
    """
    validate(heap)
    state = entry.Machine(regs, memory)
    state.run(heap)
    # 0xe501 is c.bnez a0, +8; checked by the exact instruction ledger.
    branch_taken = state.regs[10] != 0
    state.trace.append(BRANCH)
    state.pc = NONZERO if branch_taken else STORE
    if branch_taken:
        return state
    addr = (state.regs[15] + 524) & 0xffffffff
    bridge.require(addr % 4 == 0, 'unaligned write')
    memory.write(addr, state.regs[16].to_bytes(4, 'little'))
    state.trace.append(STORE)
    state.pc = RET
    return state


def main():
    heap = entry.checked_heap(ref.CARRIER.read_bytes())
    mem = bridge.Memory()
    mem.map(entry.PORT, bytes.fromhex('78563412'))
    state = run(heap, [0] * 32, mem)
    print(f'zero path: stop before ret at {state.pc:#x}, port={mem.read(entry.PORT, 4).hex()}')
    print('conditional V1.31 mapping and synthetic memory; not a device or boot result')


if __name__ == '__main__':
    main()
