#!/usr/bin/env python3
"""Finite full TX copy-loop traces using the bounded instruction decoder.

Successful ordinary-memory accesses; no interrupts, concurrent writers, MMIO,
self-modifying code, or faults. Compares only the loop, not either exit tail.
"""
import argparse
import importlib.util
import json
from pathlib import Path

s = importlib.util.spec_from_file_location('iteration', Path(__file__).with_name('tx_copy_iteration_comparison.py'))
it = importlib.util.module_from_spec(s)
s.loader.exec_module(it)


def trace(original, candidate, length, dest, delta):
    source = (dest + 5 + delta) & it.MASK
    mem = {}
    for i in range(length):
        mem[(source+i) & it.MASK] = (i*37 + length) & 255
        mem[(dest+5+i) & it.MASK] = (i*13 + delta) & 255
    a = [0] * 32
    a[8], a[9], a[11], a[14], a[15] = length, source, 0, 237, dest
    b, amem, bmem = a.copy(), mem.copy(), mem.copy()
    for n in range(length + 1):
        # Independent event/checksum oracle reads before the potentially aliased write.
        before_sum = a[14]
        read_at, write_at = (source+n) & it.MASK, (dest+5+n) & it.MASK
        byte = amem[read_at] if n < length else None
        ao, a, amem, ae = it.step(original, a, amem, False)
        bo, b, bmem, be = it.step(candidate, b, bmem, True)
        it.m.need(ao == bo and a == b and ae == be and amem == bmem, 'loop trace mismatch')
        if n < length:
            it.m.need(ao == 'copy' and ae == [('read', read_at, byte), ('write', write_at, byte)] and
                      a[11] == n+1 and a[14] == (before_sum+byte) & 255 and amem[write_at] == byte,
                      'independent iteration oracle')
        else:
            it.m.need(ao == 'exit' and not ae, 'missing exit')
    return length


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--receipt', type=Path, required=True)
    args = p.parse_args()
    raw = args.receipt.read_bytes()
    receipt = json.loads(raw.decode('utf-16' if raw.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8'))
    orig, cand, _ = it.m.construct(it.m.BIN.read_bytes(), receipt)
    count = 0
    # Covers every guarded length with a rotating mix of overlaps and addresses.
    offsets = (-8, -1, 0, 1, 8, 1040)
    for length in range(1040):
        dst = (0x2000b192, 0xfffffe00)[length % 2]
        count += trace(orig, cand, length, dst, offsets[length % len(offsets)])
    print(f'PASS: 1040 complete synthetic copy traces; {count} copy iterations')
    print('LIMIT: selected alias per length; entry state supplied; no target runtime or exit-tail proof')


if __name__ == '__main__':
    main()
