#!/usr/bin/env python3
"""Conditional code-as-payload counterexample, using pinned real image windows."""
from compare import REF, CAND, HASHES, check_image, run


def witness(ref=REF, candidate=CAND):
    check_image(ref, HASHES[0])
    check_image(candidate, HASHES[1])
    state = dict(a1=0, a2=0, a3=0x3000, a4=0, a5=0x3006,
                 s0=1, s1=0x8b14, s2=0, s3=0, sp=0x7000,
                 gp=0x8000, ra=0, a0=0, a6=0, t1=0)
    base = {i: 0 for start, end in ((0x3000, 0x3100), (0x7000, 0x7020),
                                     (0x8000, 0x8200), (0x40050, 0x40054))
            for i in range(start, end)}
    outputs = []
    for version, path in (('ref', ref), ('candidate', candidate)):
        memory = dict(base)
        with path.open('rb') as f:
            f.seek(0x8b0a - 0x8000)
            memory.update({0x8b0a + i: b for i, b in enumerate(f.read(0x62))})
        regs, out, events, steps = run(version, state, memory)
        outputs.append((out[0x300b], out[0x300c], events, steps))
    return outputs


if __name__ == '__main__':
    for name, (payload, checksum, events, steps) in zip(('reference', 'candidate'), witness()):
        print(f'{name}: payload=0x{payload:02x} checksum=0x{checksum:02x} iterations={steps}')
