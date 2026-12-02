"""One offline RV32C jump after the existing synthetic zero-payload tail."""
import scan_match_zero_tail as tail

PC = 0x910e
INSN = bytes.fromhex('0283')


def code_from_bin(raw):
    return tail.code_from_bin(raw)


def execute(code, initial, memory, deny_read=(), deny_write=(), _mutant=None):
    """Run the tail and exactly C.JR t1; never fetch or execute its target.

    Trace/events describe this tail only, not the preceding scan/prefix.
    Faults retain the existing tail's snapshots and ordering.
    """
    pc, regs, mem, events, trace = tail.execute(
        code, initial, memory, deny_read, deny_write)
    if pc != PC or code.get(PC) != INSN:
        raise tail.Fault('instruction', pc, regs, mem, events, trace)
    r = list(regs)
    target = r[6] if _mutant == 'uncleared' else r[6] & 0xfffffffe
    if _mutant == 'link':
        r[1] = PC + 2
    if _mutant == 'wrong-source':
        target = r[1] & 0xfffffffe
    return target, tuple(r), mem, events, trace + (PC,)
