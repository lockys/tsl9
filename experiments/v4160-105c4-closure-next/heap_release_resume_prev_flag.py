"""Offline conditional-Xwchc continuation, sharing the handoff's source state."""
import heap_copy_bridge as bridge
import heap_release_entry as entry
import heap_release_resume_handoff as handoff
import heap_release_multi_join as join

START, BRANCH, FALLTHROUGH, TAKEN = 0x20000198, 0x2000019a, 0x2000019c, 0x200001ae
_PINS = ((START, bytes.fromhex('ea22')), (BRANCH, bytes.fromhex('11e9')))
# Independent immutable copy, not an alias to a mutable validator.
_IDENTITY = bytes.fromhex(
    'b747024003a8c72023a607200f10000001e523a607218280b737002003ae4719'
    'b737002003a3c7188146f28763fe670883a80700636df50863eba80813878700'
    '6364e508f223216705076319e60037360020034746fa05072302e6fa37360020'
    '1305c619ce237a21239307001306c6192e97420741837aa16383c70337350020'
    '03250519630df500ea2211e9de2223a016012107be95a105cea27aa2b6879843'
    '63046702b736002083a60619630ed700762399ead6234e231843a106ae96d6a3'
    '98c37e22a1077ea2b747024099b7be86c687a9bf')


def validate(heap):
    bridge.require(type(heap) is bytes and heap == _IDENTITY, 'candidate identity')
    handoff.validate(heap)
    for pc, raw in _PINS:
        bridge.require(heap[pc-entry.ENTRY:pc-entry.ENTRY+len(raw)] == raw, 'prev flag ledger')


class Machine:
    __slots__ = ('source', 'upstream', '_running')

    def __init__(self, upstream):
        bridge.require(type(upstream) is handoff.Machine, 'handoff type')
        s = upstream.source
        bridge.require(type(s) is join.Machine and getattr(s, '_handed_off', False), 'source')
        bridge.require(not upstream._running and s.pc == START and s.reason == 'fallthrough'
                       and bool(s.trace) and s.trace[-1] == handoff.BRANCH, 'handoff pc')
        bridge.require(not getattr(upstream, '_prev_flag_handed_off', False), 'handoff already used')
        upstream._prev_flag_handed_off = True
        self.source = s
        self.upstream = upstream
        self._running = False

    def __getattr__(self, name):
        return getattr(self.source, name)

    def run(self, heap, budget):
        bridge.require(not self._running and not self.upstream._running, 'reentrant run')
        self._running = True
        # Block reentrant upstream.run as well as another handoff during backend callbacks.
        self.upstream._running = True
        try:
            validate(heap)
            bridge.require(type(budget) is int and budget >= 0, 'budget')
            s = self.source
            bridge.require(s.pc in (START, BRANCH, FALLTHROUGH, TAKEN), 'pc')
            s.reason = None
            while s.pc not in (FALLTHROUGH, TAKEN):
                if budget == 0:
                    s.reason = 'budget'
                    return self
                pc = s.pc
                if pc == START:
                    addr = (s.regs[13] + 6) & 0xffffffff
                    bridge.require(addr % 2 == 0, 'unaligned read')
                    data = s.memory.read(addr, 2)
                    bridge.require(type(data) is bytes and len(data) == 2, 'memory read width')
                    s.regs[10] = int.from_bytes(data, 'little')
                    dest = BRANCH
                else:
                    dest = TAKEN if s.regs[10] != 0 else FALLTHROUGH
                s.trace.append(pc)
                s.pc = dest
                budget -= 1
            s.reason = 'taken' if s.pc == TAKEN else 'fallthrough'
            return self
        finally:
            self.upstream._running = False
            self._running = False
