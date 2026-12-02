"""Offline synthetic continuation of an already completed multi_join traversal.

The wrapped machine remains the sole owner of registers, memory, PC and trace.
Budgets count retired instructions per run; exceptions leave the failing PC.
"""
import heap_copy_bridge as bridge
import heap_release_entry as entry
import heap_release_multi_join as join
import heap_release_prev_branch as prev

# Capture the complete immutable candidate independently of mutable validators.
_IDENTITY = bytes.fromhex(
    'b747024003a8c72023a607200f10000001e523a607218280b737002003ae4719'
    'b737002003a3c7188146f28763fe670883a80700636df50863eba80813878700'
    '6364e508f223216705076319e60037360020034746fa05072302e6fa37360020'
    '1305c619ce237a21239307001306c6192e97420741837aa16383c70337350020'
    '03250519630df500ea2211e9de2223a016012107be95a105cea27aa2b6879843'
    '63046702b736002083a60619630ed700762399ead6234e231843a106ae96d6a3'
    '98c37e22a1077ea2b747024099b7be86c687a9bf')
_PINS = ((0x2000018c, bytes.fromhex('37350020')),
         (0x20000190, bytes.fromhex('03250519')),
         (0x20000194, bytes.fromhex('630df500')))
START, LOAD, BRANCH = (p for p, _ in _PINS)
FALLTHROUGH, TAKEN = 0x20000198, 0x200001ae


def validate(heap):
    bridge.require(type(heap) is bytes and heap == _IDENTITY, 'candidate identity')
    prev.validate(heap)
    for pc, raw in _PINS:
        bridge.require(heap[pc-entry.ENTRY:pc-entry.ENTRY+len(raw)] == raw,
                       'resume instruction ledger')


class Machine:
    def __init__(self, source):
        bridge.require(type(source) is join.Machine and source.pc == START, 'handoff pc')
        bridge.require(not getattr(source, '_handed_off', False), 'handoff already used')
        source._handed_off = True
        self.source = source
        self._running = False

    def __getattr__(self, name):
        return getattr(self.source, name)

    def run(self, heap, budget):
        bridge.require(not self._running, 'reentrant run')
        self._running = True
        try:
            return self._run(heap, budget)
        finally:
            self._running = False

    def _run(self, heap, budget):
        validate(heap)
        bridge.require(type(budget) is int and budget >= 0, 'budget')
        s = self.source
        bridge.require(s.pc in (START, LOAD, BRANCH, FALLTHROUGH, TAKEN), 'pc')
        s.reason = None
        while s.pc not in (FALLTHROUGH, TAKEN):
            if budget == 0:
                s.reason = 'budget'
                return self
            pc = s.pc
            if pc == START:
                s.regs[10] = 0x20003000
                dest = LOAD
            elif pc == LOAD:
                addr = (s.regs[10] + 400) & 0xffffffff
                bridge.require(addr % 4 == 0, 'unaligned read')
                data = s.memory.read(addr, 4)
                bridge.require(type(data) is bytes and len(data) == 4, 'memory read width')
                s.regs[10] = int.from_bytes(data, 'little')
                dest = BRANCH
            else:
                dest = TAKEN if s.regs[10] == s.regs[15] else FALLTHROUGH
            s.trace.append(pc)
            s.pc = dest
            budget -= 1
        s.reason = 'taken' if s.pc == TAKEN else 'fallthrough'
        return self
