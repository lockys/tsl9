#!/usr/bin/env python3
"""Original/candidate TX exit-tail comparison in synthetic byte-addressed RAM.

No interrupts, faults, memory-mapped I/O, self-modifying code, concurrent
writers or device execution. Unaligned synthetic accesses are not hardware
claims. Register and data-memory states are compared at the tail jump.
"""
import argparse
import importlib.util
import json
from pathlib import Path

p = Path(__file__).with_name('tx_instruction_map.py')
s = importlib.util.spec_from_file_location('tx_map', p)
m = importlib.util.module_from_spec(s)
s.loader.exec_module(m)
MASK = 0xffffffff


def run(blob, registers, memory, candidate):
    r, mem, events = registers.copy(), memory.copy(), []
    pc = 0x8b2e if candidate else 0x8b14

    def read(addr, width):
        addr &= MASK
        value = sum(mem[(addr+i) & MASK] << (8*i) for i in range(width))
        events.append(('read', addr, width, value))
        return value

    def write(addr, width, value):
        addr &= MASK
        value &= (1 << (8*width))-1
        for i in range(width):
            mem[(addr+i) & MASK] = (value >> (8*i)) & 255
        events.append(('write', addr, width, value))

    for _ in range(32):
        off = pc - m.START
        m.need(0 <= off <= len(blob)-2, 'instruction outside pinned window')
        h = int.from_bytes(blob[off:off+2], 'little')
        if h & 3 != 3:
            if h == 0x97a2: r[15] = (r[15]+r[8]) & MASK
            elif h == 0x0419: r[8] = (r[8]+6) & MASK
            elif h == 0x060a: r[12] = (r[12]<<2) & MASK
            elif h == 0x40f2: r[1] = read(r[2]+28, 4)
            elif h == 0x44d2: r[9] = read(r[2]+20, 4)
            elif h == 0x4942: r[18] = read(r[2]+16, 4)
            elif h == 0x49b2: r[19] = read(r[2]+12, 4)
            elif h == 0x4585: r[11] = 1
            elif h == 0x97b6: r[15] = (r[15]+r[13]) & MASK
            elif h == 0x963e: r[12] = (r[12]+r[15]) & MASK
            elif h == 0x960e: r[12] = (r[12]+r[3]) & MASK
            elif h == 0x4462: r[8] = read(r[2]+24, 4)
            elif h == 0x6105: r[2] = (r[2]+32) & MASK
            elif h == 0x8302: return r[6] & ~1, r, mem, events
            else: raise ValueError(f'unsupported compressed instruction {h:04x} at {pc:x}')
            pc += 2
            continue
        m.need(off+4 <= len(blob), 'truncated instruction')
        w = int.from_bytes(blob[off:off+4], 'little')
        op, rd, fn, a, b = w & 127, (w>>7)&31, (w>>12)&7, (w>>15)&31, (w>>20)&31
        if op == 0x13 and fn == 0:
            imm = w>>20
            r[rd] = (r[a] + (imm-4096 if imm & 2048 else imm)) & MASK
        elif op == 0x33 and fn == 0 and w>>25 == 1:
            r[rd] = (r[a]*r[b]) & MASK
        elif op == 0x37:
            r[rd] = w & 0xfffff000
        elif op == 3 and fn in (2, 4):
            imm = w>>20
            imm -= 4096 if imm & 2048 else 0
            r[rd] = read(r[a]+imm, 4 if fn == 2 else 1)
        elif op == 0x23 and fn in (0, 1):
            imm = ((w>>25)<<5) | ((w>>7)&31)
            imm -= 4096 if imm & 2048 else 0
            write(r[a]+imm, 1 if fn == 0 else 2, r[b])
        else:
            raise ValueError(f'unsupported instruction {w:08x} at {pc:x}')
        r[0] = 0
        pc += 4
    raise ValueError('step limit')


def make_case(i):
    r = [0]*32
    r[2] = (0x20008000, 0x40034, 0x2000b170, 0xffffffec)[i%4]
    r[3] = (0x20004000, 0x40000, 0xffffff80, 0)[(i//4)%4]
    r[8] = (0, 1, 1039, 0xffff, 0xffffffff)[(i//16)%5]
    r[12] = (0, 1, 2, 0xffffffff)[(i//80)%4]
    r[13] = (0x2000b18c, 0x4004e, 0xfffffff0, 0)[(i//320)%4]
    r[14] = (i*37) & MASK
    r[15] = (0x2000b192, 0x4004b, 0xfffffffa, 0x20008007)[(i//1280)%4]
    checksum = (r[15]+r[8]+5) & MASK
    desc = (r[13]+r[12]*1062) & MASK
    indexed = (r[3]+148+(r[12]<<2)) & MASK
    addrs = [checksum, indexed] + [(r[2]+j)&MASK for j in range(12,32)] + [0x40050+j for j in range(4)] + [(desc+j)&MASK for j in range(2,6)]
    mem = {addr: ((addr*37+i*13) & 255) for addr in addrs}
    return r, mem


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--receipt', type=Path, required=True)
    a = p.parse_args()
    raw = a.receipt.read_bytes()
    receipt = json.loads(raw.decode('utf-16' if raw.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8'))
    orig, cand, _ = m.construct(m.BIN.read_bytes(), receipt)
    for i in range(5120):
        r, mem = make_case(i)
        m.need(run(orig,r,mem,False) == run(cand,r,mem,True), 'tail mismatch')
    print('PASS: 5120 shared-memory tail traces, including synthetic stack/slot aliases and wrapping')
    print('LIMIT: ordinary successful byte-addressed RAM, no execution/interrupt/IO/hardware or reachability proof')


if __name__ == '__main__':
    main()
