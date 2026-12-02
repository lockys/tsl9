#!/usr/bin/env python3
"""Bounded, offline RV32 leaf semantics against real host C/C++ calls."""
import hashlib
import importlib.util
import os
from pathlib import Path
import struct
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
OLD = ROOT / 'experiments/v4160-new-leaf-turn'
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
TOOLS = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
VCVARS = r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat'
MASK = 0xffffffff


def require(ok, why):
    if not ok:
        raise ValueError(why)


def run(cmd, cwd, env=None):
    p = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, timeout=60)
    if p.returncode:
        raise RuntimeError(repr(cmd) + '\n' + (p.stdout + p.stderr).decode(errors='replace'))
    return p.stdout


def execute(code, base, memory):
    """Only LBU, C.ADDI, SLTIU, C.JR; reject all other encodings."""
    r = [((0x9e3779b9 * (i + 1)) & MASK) for i in range(32)]
    r[0], r[1], r[10] = 0, 0x2468ace0, base
    before = r[:]
    pc, accesses = 0, []
    for _ in range(8):
        require(pc + 2 <= len(code), 'instruction bounds')
        h = int.from_bytes(code[pc:pc+2], 'little')
        if h & 3 != 3:
            if h & 0xe003 == 0x0001:  # C.ADDI
                rd = (h >> 7) & 31
                imm = ((h >> 2) & 31) | ((h >> 7) & 32)
                imm -= 64 if imm & 32 else 0
                require(rd != 0, 'unsupported c.addi')
                r[rd] = (r[rd] + imm) & MASK
                pc += 2
            elif h & 0xf07f == 0x8002 and ((h >> 7) & 31) != 0:
                target = r[(h >> 7) & 31] & ~1
                require(pc + 2 == len(code), 'early return')
                return r, before, accesses, target
            else:
                raise ValueError('unsupported compressed instruction')
        else:
            require(pc + 4 <= len(code), 'instruction bounds')
            w = int.from_bytes(code[pc:pc+4], 'little')
            op, rd, f, rs = w & 127, (w >> 7) & 31, (w >> 12) & 7, (w >> 15) & 31
            imm = w >> 20
            imm -= 4096 if imm & 2048 else 0
            if op == 3 and f == 4:
                addr = (r[rs] + imm) & MASK
                accesses.append(('read', addr, 1))
                if addr not in memory:
                    raise MemoryError(addr)
                value = memory[addr]
            elif op == 0x13 and f == 3:
                value = int(r[rs] < (imm & MASK))
            else:
                raise ValueError('unsupported instruction')
            if rd:
                r[rd] = value
            pc += 4
    raise ValueError('instruction budget')


def compare(code, host):
    require(len(host) == 5 * 256, 'host result count')
    for base in (0, 0x1000, 0xfffffffc, 0xfffffffd, 0xfffffffe, 0xffffffff):
        addr = (base + 3) & MASK
        for pattern in range(5):
            for byte in range(256):
                r, before, access, target = execute(code, base, {addr: byte})
                require(access == [('read', addr, 1)], 'access mismatch')
                require(r[10] == host[pattern * 256 + byte] and r[10] in (0, 1), 'result mismatch')
                require(all(r[i] == before[i] for i in range(32) if i != 10), 'register mismatch')
                require(target == before[1], 'return mismatch')
        try:
            execute(code, base, {})
        except MemoryError as e:
            require(e.args == (addr,), 'fault address')
        else:
            raise ValueError('missing memory fault')


def main():
    reference = BIN.read_bytes()
    require(len(reference) == 76800 and hashlib.sha256(reference).hexdigest() == '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667', 'BIN hash')
    ref = reference[0x105c4-0x8000:0x105d0-0x8000]
    require(len(ref) == 12, 'BIN window')
    spec = importlib.util.spec_from_file_location('leaf_verify', OLD/'verify.py')
    helper = importlib.util.module_from_spec(spec); spec.loader.exec_module(helper)
    source = (OLD/'leaf.c').read_bytes()
    clang, ld = TOOLS/'clang.exe', TOOLS/'ld.lld.exe'
    with tempfile.TemporaryDirectory(prefix='leaf-semantics-') as temp:
        d = Path(temp)
        (d/'leaf.c').write_bytes(source)
        (d/'layout.ld').write_text('SECTIONS { .leaf 0x105c4 : { KEEP(*(.leaf)) } }\n')
        # Valid host arrays only; direct call through the candidate's real signature.
        marker = b'__attribute__((used, noinline, section(".leaf")))'
        require(source.count(marker) == 1, 'host attribute marker')
        hostsource = source.replace(marker, b'__declspec(noinline)')
        expression = b'return p[3] == 4;'
        require(hostsource.count(expression) == 1, 'host mutant marker')
        hostsource = hostsource.replace(expression, b'#ifdef OTHER_BYTES\n    return (p[3] == 4) ^ ((p[0] | p[1] | p[2]) != 0);\n#else\n    return p[3] == 4;\n#endif')
        (d/'hostleaf.c').write_bytes(hostsource)
        (d/'host.c').write_text('#include <stdio.h>\n#include "hostleaf.c"\nint main(void){ unsigned char patterns[5][3]={{0,0,0},{1,0,0},{0,1,0},{0,0,1},{19,37,83}}; unsigned char p[4]; for(unsigned j=0;j<5;j++){for(unsigned k=0;k<3;k++)p[k]=patterns[j][k]; for(unsigned i=0;i<256;i++){p[3]=(unsigned char)i; printf("%u\\n",leaf(p));}} return 0;}\n')
        for lang, std in (('c','c11'), ('c++','c++17')):
            run([str(clang), '--target=riscv32-unknown-elf', '-x', lang, '-std='+std, '-march=rv32imac_zicsr', '-mabi=ilp32', '-ffreestanding', '-fno-stack-protector', '-fno-pic', '-Oz', '-c', str(d/'leaf.c'), '-o', str(d/'leaf.o')], d)
            run([str(ld), '--no-relax', '-T', str(d/'layout.ld'), '-o', str(d/'leaf.elf'), str(d/'leaf.o')], d)
            _, code = helper.elf((d/'leaf.elf').read_bytes(), 2)
            require(len(code) == 12, 'linked leaf length')
            hosts = []
            for variant in ('host', 'negative', 'other_bytes'):
                exe = d/(variant + '.exe')
                flags = {'host': '', 'negative': ' /DNEGATIVE', 'other_bytes': ' /DOTHER_BYTES'}[variant]
                flags += (' /TP /std:c++17' if lang == 'c++' else ' /TC /std:c11')
                cmd = 'call "' + VCVARS + '" >nul && cl /nologo /WX /O2' + flags + ' "' + str(d/'host.c') + '" /Fe:"' + str(exe) + '"'
                (d/'build.cmd').write_text('@echo off\n' + cmd + '\n')
                run(['cmd.exe', '/d', '/c', str(d/'build.cmd')], d)
                hosts.append([int(x) for x in run([str(exe)], d).splitlines()])
            compare(ref, hosts[0]); compare(code, hosts[0])
            # All mutations use precisely the same semantic comparison.
            mutated = bytearray(ref); mutated[4:6] = bytes.fromhex('6d15')
            for label, badcode, badhost in (('machine', mutated, hosts[0]), ('C', ref, hosts[1]), ('other bytes', ref, hosts[2])):
                try:
                    compare(badcode, badhost)
                except ValueError as e:
                    require(str(e) == 'result mismatch', label + ' wrong failure')
                else:
                    raise ValueError(label + ' mutation accepted')
            print(std, 'reference and linked semantics pass; machine and host mutations rejected', code.hex())
    print('bounded leaf semantics PASS; integration/physical execution not established')


if __name__ == '__main__':
    main()
