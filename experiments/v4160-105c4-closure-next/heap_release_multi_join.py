"""Synthetic, resumable traversal through the conditional Xwchc join.

Starts at 0x13c with caller-provided state; no claim of entry/CPU continuity.
The memory object is shared and controls aliasing and fault atomicity.
"""
import heap_copy_bridge as bridge
import heap_release_multi_loop as loop
import heap_release_join_step as join
import heap_release_prev_branch as prev

STOP = 0x2000018c
EXITS = {loop.EXIT, STOP, join.TAKEN}
EXTRA = {0x2000014c, 0x20000150, 0x20000154, 0x20000156,
         0x20000158, 0x2000015a, 0x2000015e, 0x20000162,
         0x20000166, 0x20000168} | set(join.LEDGER)


class Machine(loop.Machine):
    def run(self, heap, budget):
        join.validate(heap)  # full immutable candidate identity and all ledgers
        loop.validate(heap)
        bridge.require(type(budget) is int and budget >= 0, 'budget')
        bridge.require(self.pc in {p for p, _ in loop._PINS} | EXTRA | EXITS, 'pc')
        self.reason = None
        while self.pc not in EXITS:
            if not budget:
                self.reason = 'budget'
                return self
            p, r = self.pc, self.regs
            n = p + 4
            if p == loop.START:
                n = loop.EXIT if r[15] >= r[6] else loop.LOAD
            elif p == loop.LOAD:
                r[17] = self._read(r[15], 4)
            elif p == loop.FIRST:
                n = loop.PREV if r[10] < r[15] else loop.SECOND
            elif p == loop.SECOND:
                n = loop.PREV if r[17] < r[10] else loop.FOUND
            elif p == loop.PREV:
                r[13] = r[15]; n = loop.NEXT
            elif p == loop.NEXT:
                r[15] = r[17]; n = loop.JUMP
            elif p == loop.JUMP:
                n = loop.START
            elif p == 0x2000014c:
                r[14] = (r[15] + 8) & 0xffffffff
            elif p == 0x20000150:
                n = loop.EXIT if r[10] < r[14] else 0x20000154
            elif p == 0x20000154:
                r[12] = self._read((r[15] + 6) & 0xffffffff, 2); n = p + 2
            elif p == 0x20000156:
                r[14] = 0x8000; n = p + 2
            elif p == 0x20000158:
                r[14] = (r[14] + 1) & 0xffffffff; n = p + 2
            elif p == 0x2000015a:
                n = 0x2000016c if r[12] != r[14] else 0x2000015e
            elif p == 0x2000015e:
                r[12] = 0x20003000
            elif p == 0x20000162:
                r[14] = self._read((r[12] - 92) & 0xffffffff, 1)
            elif p == 0x20000166:
                r[14] = (r[14] + 1) & 0xffffffff; n = p + 2
            elif p == 0x20000168:
                self._write((r[12] - 92) & 0xffffffff, 1, r[14])
            else:
                op = join.OPS[p]; kind = op[0]
                n = p + len(join.LEDGER[p])
                if kind == 'lui': r[op[1]] = op[2]
                elif kind == 'addi': r[op[1]] = (r[op[2]] + op[3]) & 0xffffffff
                elif kind == 'add': r[op[1]] = (r[op[2]] + r[op[3]]) & 0xffffffff
                elif kind == 'slli': r[op[1]] = (r[op[2]] << op[3]) & 0xffffffff
                elif kind == 'srli': r[op[1]] = r[op[2]] >> op[3]
                elif kind == 'lhu': r[op[1]] = self._read((r[op[2]] + op[3]) & 0xffffffff, 2)
                elif kind == 'sh': self._write((r[op[2]] + op[3]) & 0xffffffff, 2, r[op[1]])
                elif kind == 'beq' and r[op[1]] == r[op[2]]: n = op[3]
            self.trace.append(p)
            self.pc = n
            budget -= 1
        self.reason = {loop.EXIT: 'bounds', STOP: 'fallthrough', join.TAKEN: 'taken'}[self.pc]
        return self

    def _read(self, address, size):
        bridge.require(address % size == 0, 'unaligned read')
        return int.from_bytes(self.memory.read(address, size), 'little')

    def _write(self, address, size, value):
        bridge.require(address % size == 0, 'unaligned write')
        self.memory.write(address, (value & ((1 << (8 * size)) - 1)).to_bytes(size, 'little'))

    def handoff_prev(self):
        """One explicit state handoff; execute prev separately, never replay join."""
        bridge.require(self.pc == STOP, 'handoff pc')
        bridge.require(not getattr(self, '_handed_off', False), 'handoff already used')
        self._handed_off = True
        return prev.Machine(self.regs, self.memory)
