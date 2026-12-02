"""Bounded offline continuation of the conditional previous-block merge."""
import heap_copy_bridge as bridge
import heap_release_entry as entry
import heap_release_resume_prev_flag as flag

START, LOAD, BRANCH = 0x2000019c, 0x200001ae, 0x200001b0
FALLTHROUGH, TAKEN = 0x200001b4, 0x200001d8
# Independent ledger: do not trust the isolated model's mutable dictionaries.
_LEDGER = ((START, 'de22'), (0x2000019e, '23a01601'),
           (0x200001a2, '2107'), (0x200001a4, 'be95'),
           (0x200001a6, 'a105'), (0x200001a8, 'cea2'),
           (0x200001aa, '7aa2'), (0x200001ac, 'b687'),
           (LOAD, '9843'), (BRANCH, '63046702'))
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
    flag.validate(heap)
    for pc, raw in _LEDGER:
        raw = bytes.fromhex(raw)
        bridge.require(heap[pc-entry.ENTRY:pc-entry.ENTRY+len(raw)] == raw, 'merge ledger')


class Machine:
    __slots__ = ('source', 'upstream', '_running')

    def __init__(self, upstream):
        bridge.require(type(upstream) is flag.Machine, 'handoff type')
        s = upstream.source
        bridge.require(not upstream._running and not upstream.upstream._running, 'reentrant handoff')
        bridge.require(s.pc == START and s.reason == 'fallthrough' and
                       bool(s.trace) and s.trace[-1] == flag.BRANCH, 'handoff pc')
        bridge.require(not getattr(s, '_prev_merge_handed_off', False), 'handoff already used')
        s._prev_merge_handed_off = True
        self.source, self.upstream, self._running = s, upstream, False

    def __getattr__(self, name):
        return getattr(self.source, name)

    def run(self, heap, budget):
        u, s = self.upstream, self.source
        h = u.upstream
        bridge.require(not self._running and not u._running and not h._running, 'reentrant run')
        self._running = u._running = h._running = True
        had_run = 'run' in s.__dict__
        saved_run = s.__dict__.get('run')
        def blocked(*args, **kwargs):
            raise ValueError('reentrant run')
        s.run = blocked
        try:
            validate(heap)
            bridge.require(type(budget) is int and budget >= 0, 'budget')
            bridge.require(s.pc in {p for p, _ in _LEDGER} | {FALLTHROUGH, TAKEN}, 'pc')
            s.reason = None
            while s.pc not in (FALLTHROUGH, TAKEN):
                if not budget:
                    s.reason = 'budget'
                    return self
                p, r = s.pc, s.regs
                n = p + (4 if p in (0x2000019e, BRANCH) else 2)
                if p in (START, 0x2000019e, 0x200001a8, 0x200001aa, LOAD):
                    reg, base, off, size, read = {
                        START: (15, 13, 4, 2, True),
                        0x2000019e: (17, 13, 0, 4, False),
                        0x200001a8: (11, 13, 4, 2, False),
                        0x200001aa: (14, 12, 6, 2, False),
                        LOAD: (14, 15, 0, 4, True),
                    }[p]
                    addr = (r[base] + off) & 0xffffffff
                    bridge.require(addr % size == 0, 'unaligned read' if read else 'unaligned write')
                    if read:
                        data = s.memory.read(addr, size)
                        bridge.require(type(data) is bytes and len(data) == size, 'memory read width')
                        r[reg] = int.from_bytes(data, 'little')
                    else:
                        s.memory.write(addr, (r[reg] & ((1 << (size * 8)) - 1)).to_bytes(size, 'little'))
                elif p == 0x200001a2: r[14] = (r[14] + 8) & 0xffffffff
                elif p == 0x200001a4: r[11] = (r[11] + r[15]) & 0xffffffff
                elif p == 0x200001a6: r[11] = (r[11] + 8) & 0xffffffff
                elif p == 0x200001ac: r[15] = r[13]
                elif p == BRANCH and r[14] == r[6]: n = TAKEN
                s.trace.append(p)
                s.pc = n
                budget -= 1
            s.reason = 'taken' if s.pc == TAKEN else 'fallthrough'
            return self
        finally:
            if had_run:
                s.run = saved_run
            else:
                del s.run
            self._running = u._running = h._running = False
