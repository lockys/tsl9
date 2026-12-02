"""Offline APP 0x170f8..0x1712e: trace both line selectors and the mask/trigger setup.
Args: decoded v4.1.60 BIN, rasm2. Fresh synthetic reads; no interrupt controller or pin emulation.
"""
import hashlib, re, subprocess, sys
from pathlib import Path


def check(ok):
    if not ok:
        raise ValueError('unexpected APP IRQ setup')


img = Path(sys.argv[1]).read_bytes()
check(hashlib.sha256(img).hexdigest() == '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667')
code = {}
for start, end in [(0x170f8, 0x1712e), (0x1904a, 0x19076), (0x18e1c, 0x18e86)]:
    raw = img[start-0x8000:end-0x8000]
    pc = start
    for line in subprocess.check_output([sys.argv[2], '-a', 'riscv', '-b', '32', '-s', hex(start), '-D', raw.hex()], text=True).splitlines():
        addr, size, h, op, *args = line.split()
        size = int(size)
        check(int(addr, 16) == pc and bytes.fromhex(h) == raw[pc-start:pc-start+size])
        code[pc] = size, op, ''.join(args).split(',')
        pc += size
    check(pc == end)


def trace(seed):
    pc, sp, mask = 0x170f8, 0x2000ff00, 0xffffffff
    r, ram, reads, writes = {'zero': 0, 'sp': sp}, {}, [], []
    for step in range(160):
        if pc == 0x1712e:
            break
        n, op, a = code[pc]; nxt = pc+n; d = a[0]
        if op in ('lw', 'sw'):
            m = re.fullmatch(r'(-?\d+)\((\w+)\)', a[1]); p = (r[m[2]]+int(m[1])) & mask
            if sp <= p < sp+48:
                if op == 'lw': r[d] = ram[p]
                else: ram[p] = r[d]
            elif op == 'lw':
                r[d] = (seed + len(reads)*0x9e3779b9) & mask
                reads.append((p, r[d]))
            else: writes.append((p, r[d]))
        elif op == 'li': r[d] = int(a[1], 0) & mask
        elif op == 'lui': r[d] = int(a[1], 0) << 12
        elif op == 'not': r[d] = mask ^ r[a[1]]
        elif op in ('add','addi','and','andi','or','ori','sll','slli'):
            src, other = (a[0], a[1]) if len(a)==2 else a[1:]
            x = r[src]; y = int(other,0) if op.endswith('i') else r[other]
            r[d] = (x+y if op.startswith('add') else x&y if op.startswith('and') else x|y if op.startswith('or') else x<<(y&31)) & mask
        elif op == 'jal': check(d=='ra'); r[d]=nxt; nxt=int(a[1],16)
        elif op == 'ret': nxt=r['ra']
        elif op == 'beqz': nxt=int(a[1],16) if r[d]==0 else nxt
        elif op == 'bne': nxt=int(a[2],16) if r[d]!=r[a[1]] else nxt
        else: raise ValueError(op)
        pc = nxt
    check(pc==0x1712e and [ram[sp+i] for i in (12,16,20,24)]==[192,0,12,1])
    route, base = 0x4001000c, 0x40010400
    expected = [(route,~0xf00,0),(route,-1,0x200),(route,~0xf000,0),(route,-1,0x2000),
                (base,~192,0),(base+4,~192,0),(base,-1,192),(base+8,~192,0),(base+12,~192,0),(base+12,-1,192)]
    check([p for p,v in reads]==[p for p,k,b in expected])
    check(writes==[(p,(v&k)|b) for (_,v),(p,k,b) in zip(reads,expected)])

for seed in (0, 0xffffffff, 0x55555555, 0xaaaaaaaa): trace(seed)
print('PASS: 4 traces, 10 fresh peripheral reads and 10 verified writes each; line mask 0xc0')
