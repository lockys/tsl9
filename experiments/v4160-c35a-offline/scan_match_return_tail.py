"""Synthetic provider continuation; callbacks are trusted Python, not sandboxed."""
import scan_match_nonzero_call as call
import scan_match_prefix as prefix
import scan_match_zero_tail as tail


def code_from_bin(raw):
    return {**call.code_from_bin(raw), **tail.code_from_bin(raw)}


def execute(code, initial, memory, provider, deny_read=(), deny_write=(), _mutant=None):
    """Provider(target, mutable_regs, shared_ram) returns its next PC.

    Anything other than 0x90e0 is a non-return boundary; exceptions propagate.
    Provider is responsible for reporting its own faults and termination.
    """
    pc, regs, mem, events, trace = call.execute(code, initial, memory, deny_read)
    if not trace or trace[-1] != 0x90de:
        return pc, regs, mem, events, trace
    live = list(regs)
    before_mem = dict(mem)
    pc = provider(pc, live, mem)
    if _mutant == 'discard-regs': live = list(regs)
    if _mutant == 'discard-ram': mem = before_mem
    if _mutant == 'drop-prefix-events': events = ()
    if len(live) != 32 or any(not isinstance(x, int) or not 0 <= x <= call.MASK for x in live) or live[0] != 0:
        raise ValueError('invalid provider registers')
    if pc != 0x90e0:
        return pc, tuple(live), mem, events, trace
    try:
        pc, regs, mem, later_events, later_trace = tail.execute(
            code, live, mem, deny_read, deny_write)
    except tail.Fault as exc:
        later_events = () if _mutant == 'drop-tail-events' else exc.events
        raise tail.Fault(str(exc), exc.pc, exc.regs, exc.mem,
                         events + later_events, trace + exc.trace) from exc
    if _mutant == 'drop-tail-events': later_events = ()
    return pc, regs, mem, events + later_events, trace + later_trace
