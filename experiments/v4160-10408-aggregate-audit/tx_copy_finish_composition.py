#!/usr/bin/env python3
"""Compose TX loop and exit tail over one shared synthetic memory map.

Successful ordinary memory, stable code, no concurrent writers, interrupts,
MMIO or faults. Not an ABI, reachability, provider, or hardware proof.
"""
import argparse
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, HERE / path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

loop = load('loop', 'tx_copy_iteration_comparison.py')
tail = load('tail', 'tx_finish_comparison.py')
MASK = 0xffffffff


def exercise(original, candidate, n, delta, mode):
    dest = (0x2000b192, (0x4004b-n)&MASK, 0xffffffe8, 0x20008000)[mode]
    source = (dest+5+delta)&MASK
    r = [0]*32
    r[2] = (0x20008000, 0x2000c000, 0xffffffec, (dest+5+n-28)&MASK)[mode]
    r[3], r[8], r[9], r[11] = 0x20004000, n, source, 0
    r[12], r[13], r[14], r[15] = mode & 1, (0x2000b18c, 0x4004e, 0xfffffff0, 0x2000b18c)[mode], 251, dest
    desc = (r[13]+r[12]*1062)&MASK
    indexed = (r[3]+148+(r[12]<<2))&MASK
    addresses = {(source+i)&MASK for i in range(n)} | {(dest+5+i)&MASK for i in range(n+1)}
    addresses |= {(r[2]+j)&MASK for j in range(12,32)}
    addresses |= {0x40050+j for j in range(4)} | {(desc+j)&MASK for j in range(2,6)} | {indexed}
    initial = {x: (x*37+n*11+mode)&255 for x in addresses}
    a, b, amem, bmem = r.copy(), r.copy(), initial.copy(), initial.copy()
    for i in range(n+1):
        x,a,amem,ae = loop.step(original,a,amem,False)
        y,b,bmem,be = loop.step(candidate,b,bmem,True)
        tail.m.need((x,a,amem,ae)==(y,b,bmem,be), 'copy stage differs')
        tail.m.need(x == ('exit' if i == n else 'copy'), 'incorrect loop path')
    first = tail.run(original,a,amem,False)
    second = tail.run(candidate,b,bmem,True)
    tail.m.need(first == second, 'tail stage differs')
    tail.m.need(first[3][0][:3] == ('write',(dest+n+5)&MASK,1), 'checksum order')
    return first


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--receipt', required=True, type=Path)
    a = p.parse_args()
    raw = a.receipt.read_bytes()
    receipt = json.loads(raw.decode('utf-16' if raw.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8'))
    original,candidate,_ = tail.m.construct(tail.m.BIN.read_bytes(),receipt)
    cases = 0
    for n in (0,1,2,7,32,255,1039):
        for delta in (-8,-1,0,1,8):
            for mode in range(4):
                exercise(original,candidate,n,delta,mode)
                cases += 1
    print(f'PASS: {cases} composed loop-and-tail traces, with shared stack and slot aliases')
    print('LIMIT: synthetic ordinary memory, no proof of entry states, provider behavior, interrupts or hardware')


if __name__ == '__main__':
    main()
