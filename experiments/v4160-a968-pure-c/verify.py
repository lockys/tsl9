#!/usr/bin/env python3
"""Compile/link only; never execute RISC-V output."""
import argparse
import hashlib
import os
from pathlib import Path
import struct
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
REFERENCE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
TOOLS = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
ADDRESS = 0xa968


def run(args):
    subprocess.run([str(x) for x in args], check=True, capture_output=True)


def reference(b):
    if hashlib.sha256(b).hexdigest() != SHA:
        raise ValueError('official BIN hash mismatch')
    ref = b[ADDRESS-0x8000:0xa976-0x8000]
    if len(ref) != 14:
        raise ValueError('reference truncated')
    return ref


def section(b):
    def unpack(fmt, offset):
        if offset < 0 or offset + struct.calcsize(fmt) > len(b):
            raise ValueError('truncated ELF structure')
        return struct.unpack_from(fmt, b, offset)

    h = unpack('<16sHHIIIIIHHHHHH', 0)
    if h[0][:7] != b'\x7fELF\x01\x01\x01' or h[1:3] != (2, 243) or h[3] != 1:
        raise ValueError('not RV32 ELF executable')
    if h[8] != 52 or h[9] != 32 or h[11] != 40 or not h[10] or not h[12]:
        raise ValueError('invalid ELF header sizes or counts')
    if h[5] + h[9]*h[10] > len(b) or h[6] + h[11]*h[12] > len(b):
        raise ValueError('truncated ELF tables')
    sections = [unpack('<10I', h[6] + i*h[11]) for i in range(h[12])]
    found = [s for s in sections if s[3] == ADDRESS]
    if len(found) != 1:
        raise ValueError('missing or ambiguous section at original address')
    s = found[0]
    if s[1] != 1 or s[2] & 6 != 6 or not s[5] or s[4] + s[5] > len(b) or s[3] + s[5] > 0x100000000:
        raise ValueError('invalid executable section')
    segments = [unpack('<8I', h[5] + i*h[9]) for i in range(h[10])]
    mapped = False
    for p in segments:
        if p[0] != 1:
            continue
        # Reject malformed load segments even if another one covers the section.
        if p[4] > p[5] or p[1] + p[4] > len(b) or p[2] + p[5] > 0x100000000:
            raise ValueError('invalid load segment')
        if (p[6] & 1 and p[2] <= s[3] and s[3] + s[5] <= p[2] + p[4]
                and p[1] <= s[4] and s[4] + s[5] <= p[1] + p[4]
                and s[3] - p[2] == s[4] - p[1]):
            mapped = True
    if not mapped:
        raise ValueError('section not mapped by executable PT_LOAD')
    return b[s[4]:s[4]+s[5]]


def compare(label, ref, got):
    diffs = [(hex(ADDRESS+i), f'{ref[i]:02x}' if i < len(ref) else '--', f'{got[i]:02x}' if i < len(got) else '--') for i in range(max(len(ref), len(got))) if i >= len(ref) or i >= len(got) or ref[i] != got[i]]
    print(label, 'reference', ref.hex(), 'compiled', got.hex(), 'diffs (address, official, compiled)', diffs)
    if diffs:
        raise ValueError('compiled bytes do not match reference')


def rejected(label, fn):
    try:
        fn()
    except ValueError as e:
        print(label, 'rejected:', e)
    else:
        raise ValueError(label + ' unexpectedly accepted')


def elf_negatives(b):
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', b)
    sh = next(h[6] + i*h[11] for i in range(h[12]) if struct.unpack_from('<I', b, h[6] + i*h[11] + 12)[0] == ADDRESS)
    ph = next(h[5] + i*h[9] for i in range(h[10]) if struct.unpack_from('<I', b, h[5] + i*h[9])[0] == 1 and struct.unpack_from('<I', b, h[5] + i*h[9] + 24)[0] & 1)
    def patch(offset, value):
        result = bytearray(b)
        struct.pack_into('<I', result, offset, value)
        return bytes(result)
    flags = struct.unpack_from('<I', b, sh + 8)[0]
    pflags = struct.unpack_from('<I', b, ph + 24)[0]
    cases = [
        ('section non-alloc', patch(sh + 8, flags & ~2)),
        ('section non-exec', patch(sh + 8, flags & ~4)),
        ('section NOBITS', patch(sh + 4, 8)),
        ('section truncated data', patch(sh + 16, len(b)-1)),
        ('section outside segment file mapping', patch(sh + 16, struct.unpack_from('<I', b, sh + 16)[0] + 1)),
        ('segment non-exec', patch(ph + 24, pflags & ~1)),
        ('segment non-load', patch(ph, 0)),
        ('segment truncated file', patch(ph + 4, len(b)-1)),
        ('segment short file', patch(ph + 16, 1)),
        ('segment short memory', patch(ph + 20, 1)),
        ('segment wrong address', patch(ph + 8, struct.unpack_from('<I', b, ph + 8)[0] + 1)),
        ('truncated section table', b[:h[6] + h[11]*h[12] - 1]),
        ('truncated program table', b[:h[5] + h[9]*h[10] - 1]),
    ]
    for label, data in cases:
        rejected(label, lambda data=data: section(data))


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--ndk-bin', type=Path, default=TOOLS)
    a = p.parse_args()
    original = REFERENCE.read_bytes()
    ref = reference(original)
    src = (HERE/'leaf.c').read_text()
    if src.count('!= 0') != 1:
        raise ValueError('mutation anchor missing')
    suffix = '.exe' if os.name == 'nt' else ''
    with tempfile.TemporaryDirectory(prefix='a968-pure-c-') as tmp:
        d = Path(tmp)
        (d/'layout.ld').write_text('state_byte = 0x2000bed1; SECTIONS { .text 0xa968 : { *(.text*) } }')
        for label, text in [('candidate', src), ('negative-inverted', src.replace('!= 0', '== 0'))]:
            (d/'leaf.c').write_text(text)
            run([a.ndk_bin/('clang'+suffix), '--target=riscv32-unknown-elf', '-march=rv32imac_zicsr', '-mabi=ilp32', '-mno-relax', '-fpic', '-ffreestanding', '-fno-stack-protector', '-Oz', '-c', d/'leaf.c', '-o', d/'leaf.o'])
            run([a.ndk_bin/('ld.lld'+suffix), '--no-relax', '-T', d/'layout.ld', '-o', d/'leaf.elf', d/'leaf.o'])
            elf = (d/'leaf.elf').read_bytes()
            got = section(elf)
            if label == 'candidate':
                compare(label, ref, got)
                candidate = got
                elf_negatives(elf)
            else:
                rejected(label, lambda: compare(label, ref, got))
        changed = bytearray(original)
        changed[ADDRESS-0x8000] ^= 1
        rejected('mutated reference identity', lambda: reference(changed))
        # Exercise the same comparison failure independently of the identity gate.
        changed_ref = changed[ADDRESS-0x8000:0xa976-0x8000]
        rejected('mutated reference comparison', lambda: compare('mutated reference', changed_ref, candidate))

if __name__ == '__main__':
    main()
