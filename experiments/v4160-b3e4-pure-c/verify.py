#!/usr/bin/env python3
"""Offline compile/link and compare; never run target code."""
import argparse
import hashlib
import itertools
import os
from pathlib import Path
import struct
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
TOOLS = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
ADDR, END = 0xb3e4, 0xb3ee


def reference(data):
    if hashlib.sha256(data).hexdigest() != SHA:
        raise ValueError('reference SHA-256 mismatch')
    result = data[ADDR - 0x8000:END - 0x8000]
    if len(result) != END - ADDR:
        raise ValueError('reference truncated')
    return result


def section(data):
    def get(fmt, off):
        if off < 0 or off + struct.calcsize(fmt) > len(data):
            raise ValueError('truncated ELF')
        return struct.unpack_from(fmt, data, off)
    h = get('<16sHHIIIIIHHHHHH', 0)
    if h[0][:7] != b'\x7fELF\x01\x01\x01' or h[1:4] != (2, 243, 1) or (h[8], h[9], h[11]) != (52, 32, 40):
        raise ValueError('not ELF32 little-endian RISC-V executable')
    if not h[10] or not h[12] or h[5] + h[9]*h[10] > len(data) or h[6] + h[11]*h[12] > len(data):
        raise ValueError('invalid ELF tables')
    ss = [get('<10I', h[6]+i*h[11]) for i in range(h[12])]
    found = [s for s in ss if s[3] == ADDR]
    if len(found) != 1:
        raise ValueError('missing or ambiguous section')
    s = found[0]
    if s[1] != 1 or s[2] & 6 != 6 or not s[5] or s[4]+s[5] > len(data) or s[3]+s[5] > 0x100000000:
        raise ValueError('invalid executable section')
    mapped = False
    for i in range(h[10]):
        p = get('<8I', h[5]+i*h[9])
        if p[0] != 1:
            continue
        if p[4] > p[5] or p[1]+p[4] > len(data) or p[2]+p[5] > 0x100000000:
            raise ValueError('invalid PT_LOAD')
        if (p[6] & 1 and p[2] <= s[3] and s[3]+s[5] <= p[2]+p[4]
                and p[1] <= s[4] and s[4]+s[5] <= p[1]+p[4]
                and s[3]-p[2] == s[4]-p[1]):
            mapped = True
    if not mapped:
        raise ValueError('section not mapped executable')
    return data[s[4]:s[4]+s[5]]


def compare(ref, got):
    differences = [(hex(ADDR+i), f'{ref[i]:02x}' if i < len(ref) else '--',
                    f'{got[i]:02x}' if i < len(got) else '--')
                   for i in range(max(len(ref), len(got)))
                   if i >= len(ref) or i >= len(got) or ref[i] != got[i]]
    print('reference:', ref.hex(), 'compiled:', got.hex(), 'differences:', differences)
    if differences:
        raise ValueError('byte mismatch')


def rejects(name, fn):
    try:
        fn()
    except ValueError as e:
        print(name, 'rejected:', e)
        return
    raise ValueError(name + ' unexpectedly accepted')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--ndk-bin', type=Path, default=TOOLS)
    args = parser.parse_args()
    original = BIN.read_bytes()
    ref = reference(original)
    src = (HERE / 'leaf.c').read_text()
    if src.count('return state_byte;') != 1:
        raise ValueError('missing mutation anchor')
    suffix = '.exe' if os.name == 'nt' else ''
    with tempfile.TemporaryDirectory(prefix='b3e4-pure-c-') as tmp:
        d = Path(tmp)
        clang = args.ndk_bin/('clang'+suffix)
        linker = args.ndk_bin/('ld.lld'+suffix)
        flags = ['--target=riscv32-unknown-elf', '-march=rv32imac_zicsr', '-mabi=ilp32', '-mno-relax', '-fpic', '-ffreestanding', '-fno-stack-protector', '-Oz']
        def run(cmd, **kwargs):
            return subprocess.run([str(x) for x in cmd], capture_output=True, **kwargs)

        def compile_leaf(text, language, standard):
            (d/'leaf.c').write_text(text)
            return run([clang, *flags, '-x', language, '-std='+standard, '-c', d/'leaf.c', '-o', d/'leaf.o'])

        def must_fail(result, marker, label):
            if result.returncode == 0 or marker not in result.stderr.decode(errors='replace'):
                raise ValueError(label + ' did not fail for the expected reason: ' + result.stderr.decode(errors='replace'))
            print(label, 'rejected:', marker)

        if src.count('extern volatile uint8_t state_byte') != 1 or src.count('extern "C" {') != 1:
            raise ValueError('missing contract mutation anchor')
        for language, standard in [('c', 'c11'), ('c++', 'c++17')]:
            result = compile_leaf(src.replace('extern volatile uint8_t state_byte', 'extern uint8_t state_byte'), language, standard)
            must_fail(result, 'state_byte must be volatile uint8_t', standard + ' non-volatile')

        # A separate C translation unit forces an actual unmangled leaf reference.
        (d/'caller.c').write_text('#include <stdint.h>\nextern uint32_t leaf(void);\nuint32_t caller(void) { return leaf(); }\n')
        run([clang, *flags, '-x', 'c', '-std=c11', '-c', d/'caller.c', '-o', d/'caller.o'], check=True)
        (d/'caller.ld').write_text('state_byte = 0x2000bef4; SECTIONS { .text 0xb3e4 : { *(.text*) } }')
        for label, text in [('C linkage', src), ('C++ linkage negative', src.replace('extern "C" {', 'extern "C++" {'))]:
            result = compile_leaf(text, 'c++', 'c++17')
            if result.returncode:
                raise ValueError(label + ' compilation failed: ' + result.stderr.decode(errors='replace'))
            result = run([linker, '--no-relax', '-T', d/'caller.ld', '-o', d/'caller.elf', d/'caller.o', d/'leaf.o'])
            if label == 'C linkage':
                if result.returncode:
                    raise ValueError('C caller link failed: ' + result.stderr.decode(errors='replace'))
                print('C caller linked against C++ leaf')
            else:
                must_fail(result, 'undefined symbol: leaf', label)

        cases = [('candidate', src, 0x2000bef4),
                 ('negative semantics', src.replace('return state_byte;', 'return state_byte + 1;'), 0x2000bef4),
                 ('wrong witness', src, 0x2000bef5)]
        for (name, text, witness), (language, standard) in itertools.product(cases, [('c', 'c11'), ('c++', 'c++17')]):
            print(name, standard)
            (d/'layout.ld').write_text(f'state_byte = {witness:#x}; SECTIONS {{ .text 0xb3e4 : {{ *(.text*) }} }}')
            (d/'leaf.c').write_text(text)
            for cmd in ([args.ndk_bin/('clang'+suffix), '--target=riscv32-unknown-elf', '-x', language, '-std='+standard, '-march=rv32imac_zicsr', '-mabi=ilp32', '-mno-relax', '-fpic', '-ffreestanding', '-fno-stack-protector', '-Oz', '-c', d/'leaf.c', '-o', d/'leaf.o'],
                        [args.ndk_bin/('ld.lld'+suffix), '--no-relax', '-T', d/'layout.ld', '-o', d/'leaf.elf', d/'leaf.o']):
                subprocess.run([str(x) for x in cmd], check=True, capture_output=True)
            elf = (d/'leaf.elf').read_bytes()
            got = section(elf)
            if name == 'candidate':
                compare(ref, got)
                rebuilt = bytearray(original)
                rebuilt[ADDR-0x8000:END-0x8000] = got
                if rebuilt != original:
                    raise ValueError('full image differs')
                print('whole image identical:', len(rebuilt), 'bytes; SHA-256:', hashlib.sha256(rebuilt).hexdigest())
                rejects('truncated ELF', lambda: section(elf[:52]))
                h = struct.unpack_from('<16sHHIIIIIHHHHHH', elf)
                sh = next(h[6]+i*h[11] for i in range(h[12])
                          if struct.unpack_from('<I', elf, h[6]+i*h[11]+12)[0] == ADDR)
                ph = next(h[5]+i*h[9] for i in range(h[10])
                          if struct.unpack_from('<I', elf, h[5]+i*h[9])[0] == 1
                          and struct.unpack_from('<I', elf, h[5]+i*h[9]+24)[0] & 1)
                for label, offset, value in [
                    ('wrong address', sh+12, ADDR+2),
                    ('non-executable section', sh+8, 2),
                    ('non-executable segment', ph+24, 4),
                    ('section outside file', sh+16, len(elf)-1),
                ]:
                    altered = bytearray(elf)
                    struct.pack_into('<I', altered, offset, value)
                    rejects(label, lambda altered=altered: section(altered))
            else:
                rejects(name, lambda: compare(ref, got))
    changed = bytearray(original)
    changed[ADDR-0x8000] ^= 1
    rejects('truncated BIN', lambda: reference(original[:ADDR-0x8000+5]))
    rejects('truncated compared bytes', lambda: compare(ref, ref[:-1]))
    rejects('modified BIN', lambda: reference(changed))
    rejects('modified reference window', lambda: compare(changed[ADDR-0x8000:END-0x8000], ref))


if __name__ == '__main__':
    main()
