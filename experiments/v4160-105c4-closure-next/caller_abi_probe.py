#!/usr/bin/env python3
"""Bounded RV32C callback windows; not a whole caller emulator."""
import hashlib
import importlib.util
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('leaf_semantics', HERE / 'test_leaf_semantics.py')
leaf = importlib.util.module_from_spec(spec); spec.loader.exec_module(leaf)
MASK = 0xffffffff


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def image():
    raw = leaf.BIN.read_bytes()
    check(len(raw) == 76800 and hashlib.sha256(raw).hexdigest() == '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667', 'BIN hash')
    return raw


def half(raw, pc):
    off = pc - 0x8000
    check(0 <= off and off + 2 <= len(raw), 'fetch bounds')
    return int.from_bytes(raw[off:off+2], 'little')


def step(raw, pc, r, memory):
    h = half(raw, pc)
    check(h & 3 != 3, 'unsupported instruction width')
    rd, rs = (h >> 7) & 31, (h >> 2) & 31
    if h & 0xe003 == 0x0001 and rd:  # c.addi
        imm = ((h >> 2) & 31) | ((h >> 7) & 32)
        r[rd] = (r[rd] + imm - (64 if imm & 32 else 0)) & MASK
    elif h & 0xf003 == 0x8002 and rd and rs:  # c.mv
        r[rd] = r[rs]
    elif h & 0xe003 == 0xc002:  # c.swsp
        imm = ((h >> 9) & 15) << 2 | ((h >> 7) & 3) << 6
        addr = (r[2] + imm) & MASK
        check(addr % 4 == 0, 'unaligned store')
        for i in range(4):
            check((addr + i) & MASK in memory, 'unmapped store')
            memory[(addr + i) & MASK] = (r[rs] >> (8*i)) & 255
    elif h & 0xf07f == 0x9002 and rd:  # c.jalr
        target = r[rd] & ~1
        r[1] = pc + 2
        return target
    elif h & 0xe003 == 0xc001:  # c.beqz
        reg = 8 + ((h >> 7) & 7)
        imm = ((h >> 12) & 1) << 8 | ((h >> 10) & 3) << 3 | ((h >> 5) & 3) << 6 | ((h >> 3) & 3) << 1 | ((h >> 2) & 1) << 5
        imm -= 512 if imm & 256 else 0
        return (pc + (imm if r[reg] == 0 else 2)) & MASK
    else:
        raise ValueError('unsupported instruction at %#x: %04x' % (pc, h))
    r[0] = 0
    return pc + 2


WINDOWS = ((0x1083c, 0x10846, 0x1084a, 0x10866, 11, 10),
           (0x107c6, 0x107d6, 0x107d8, 0x10810, 14, 13))


def probe(raw, host):
    check(len(host) == 256, 'host count')
    code = raw[0x105c4-0x8000:0x105d0-0x8000]
    for start, call, branch, zero_target, argreg, fnreg in WINDOWS:
        for seed in (1, 0x12345678, 0xfedcba98):
            for byte in range(256):
                r = [(seed * (i + 1) * 0x9e3779b9) & MASK for i in range(32)]
                r[0], r[2], r[argreg], r[fnreg] = 0, 0x4000, 0x5000, 0x105c4
                mem = {i: 0xa5 for i in range(0x3fc0, 0x4000)}
                mem[0x5003] = byte
                pc = start
                for _ in range(16):
                    old = pc
                    pc = step(raw, pc, r, mem)
                    if old == call:
                        break
                else:
                    raise ValueError('call boundary')
                check(pc == 0x105c4 and r[10] == 0x5000 and r[1] == call + 2, 'call contract')
                out, _, access, ret = leaf.execute(code, r[10], mem)
                check(access == [('read', 0x5003, 1)] and ret == 0x2468ace0, 'leaf contract')
                check(out[10] == host[byte], 'C leaf mismatch')
                r[10] = out[10]
                pc = call + 2
                for _ in range(3):
                    old = pc
                    pc = step(raw, pc, r, mem)
                    if old == branch:
                        break
                else:
                    raise ValueError('branch boundary')
                check(pc == (zero_target if host[byte] == 0 else branch + 2), 'branch mismatch')
                if start == 0x1083c:
                    check(r[8] == host[byte], 'saved result mismatch')


def host_results():
    source = (leaf.OLD / 'leaf.c').read_bytes()
    marker = b'__attribute__((used, noinline, section(".leaf")))'
    check(source.count(marker) == 1, 'host marker')
    with tempfile.TemporaryDirectory(prefix='caller-abi-') as temp:
        d = Path(temp)
        (d/'hostleaf.c').write_bytes(source.replace(marker, b'__declspec(noinline)'))
        (d/'host.c').write_text('#include <stdio.h>\n#include "hostleaf.c"\nint main(void){unsigned char p[4]={0};for(unsigned i=0;i<256;i++){p[3]=(unsigned char)i;printf("%u\\n",leaf(p));}return 0;}\n')
        cmd = 'call "' + leaf.VCVARS + '" >nul && cl /nologo /WX /O2 /TC /std:c11 "' + str(d/'host.c') + '" /Fe:"' + str(d/'host.exe') + '"'
        (d/'build.cmd').write_text('@echo off\n' + cmd + '\n')
        leaf.run(['cmd.exe', '/d', '/c', str(d/'build.cmd')], d)
        return [int(x) for x in leaf.run([str(d/'host.exe')], d).splitlines()]


def main():
    probe(image(), host_results())
    print('bounded indirect caller windows and host C: PASS')


if __name__ == '__main__':
    main()
