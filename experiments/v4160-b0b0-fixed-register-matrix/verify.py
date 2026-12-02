#!/usr/bin/env python3
"""Offline RV32 compile/link matrix; generated code is never executed."""
import argparse
import hashlib
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'experiments/v4160-b0b0-symbolic-c/leaf.c'
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SOURCE_SHA = '290336e8361500a563b725efed97714de0b293587fb79a3a2a762f2cc214d1ba'
BIN_SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
CLANG_SHA = '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6'
LD_SHA = 'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f'
ADDR = 0xb0b0
FLAGS = ['--target=riscv32-unknown-elf', '-march=rv32imac_zicsr', '-mabi=ilp32',
         '-mno-relax', '-mcmodel=medany', '-fno-pic', '-ffreestanding',
         '-fno-stack-protector', '-Oz', '-std=c11']


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pinned(path, digest, size=None):
    data = path.read_bytes()
    require((size is None or len(data) == size) and hashlib.sha256(data).hexdigest() == digest,
            'identity mismatch: ' + str(path))
    return data


def fixed(mask):
    require(type(mask) is int and 0 <= mask < 16, 'invalid mask')
    return ['-ffixed-x' + str(11 + i) for i in range(4) if mask & (1 << i)]


def section(data):
    def span(off, size):
        require(off <= len(data) and size <= len(data) - off, 'truncated ELF')
        return data[off:off + size]

    def unpack(fmt, off):
        return struct.unpack(fmt, span(off, struct.calcsize(fmt)))

    h = unpack('<16sHHIIIIIHHHHHH', 0)
    require(h[0][:7] == b'\x7fELF\x01\x01\x01' and h[1:4] == (2, 243, 1), 'ELF identity')
    require(h[4] == ADDR and h[7] == 1 and (h[8], h[9], h[11]) == (52, 32, 40), 'ELF header or unsupported RISC-V ABI flags')
    require(h[10] > 0 and h[12] > 0 and 0 < h[13] < h[12], 'ELF table counts')
    span(h[5], h[9] * h[10]); span(h[6], h[11] * h[12])
    sections = [unpack('<10I', h[6] + i * 40) for i in range(h[12])]
    names = sections[h[13]]
    require(names[1] == 3, 'ELF name table')
    strings = span(names[4], names[5])
    require(strings and strings[0] == 0 and strings[-1] == 0, 'ELF names')
    found = []
    for s in sections:
        require(s[0] < len(strings), 'ELF name bounds')
        end = strings.find(b'\0', s[0])
        require(end >= 0 and s[3] + s[5] <= 0x100000000, 'ELF section')
        if s[1] != 8:
            span(s[4], s[5])
        if strings[s[0]:end] == b'.text':
            found.append(s)
    require(len(found) == 1, 'missing or duplicate .text')
    s = found[0]
    require(s[1] == 1 and s[2] & 6 == 6 and s[3] == ADDR and s[5] >= 10, 'invalid .text')
    mapped = 0
    for i in range(h[10]):
        p = unpack('<8I', h[5] + i * 32)
        if p[0] != 1:
            continue
        require(p[4] <= p[5] and p[2] + p[5] <= 0x100000000
                and p[3] + p[5] <= 0x100000000, 'invalid PT_LOAD')
        require(p[7] <= 1 or (p[7] & (p[7] - 1) == 0 and (p[2] - p[1]) % p[7] == 0), 'PT_LOAD alignment')
        span(p[1], p[4])
        virtual_overlap = p[5] and p[2] < s[3] + s[5] and s[3] < p[2] + p[5]
        physical_overlap = p[5] and p[3] < s[3] + s[5] and s[3] < p[3] + p[5]
        if virtual_overlap or physical_overlap:
            require(virtual_overlap and p[6] & 1 and p[2] <= s[3] and s[3] + s[5] <= p[2] + p[4]
                    and p[1] <= s[4] and s[4] + s[5] <= p[1] + p[4]
                    and s[3] - p[2] == s[4] - p[1]
                    and p[3] + (s[4] - p[1]) == ADDR, 'invalid executable mapping')
            mapped += 1
    require(mapped == 1, 'ambiguous or missing executable mapping')
    return span(s[4], 10)


def validate(results, ref):
    require(len(ref) == 10 and set(results) == set(range(16)), 'incomplete matrix')
    require(all(isinstance(v, bytes) and len(v) == 10 for v in results.values()), 'invalid result')
    matches = [mask for mask in range(16) if results[mask] == ref]
    require(matches == [15], 'unexpected matching masks: ' + str(matches))


def run(command):
    subprocess.run([str(x) for x in command], shell=False, timeout=30, check=True, capture_output=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--clang', type=Path, required=True)
    parser.add_argument('--ld', type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        for path in (args.clang, args.ld):
            require(path.is_absolute() and path.is_file(), 'tool must be an absolute file: ' + str(path))
        pinned(args.clang, CLANG_SHA); pinned(args.ld, LD_SHA)
        source = pinned(SOURCE, SOURCE_SHA)
        image = pinned(BIN, BIN_SHA, 76800)
        ref = image[ADDR - 0x8000:ADDR - 0x8000 + 10]
        require(len(ref) == 10, 'reference window')
        print('reference:', ref.hex())
        results = {}
        with tempfile.TemporaryDirectory(prefix='b0b0-matrix-') as tmp:
            d = Path(tmp)
            src = d / 'leaf.c'
            src.write_bytes(source)
            for mask in range(16):
                obj, elf = d / (str(mask) + '.o'), d / (str(mask) + '.elf')
                run([args.clang, *FLAGS, *fixed(mask), '-c', src, '-o', obj])
                run([args.ld, '--no-relax', '--section-start=.text=0xb0b0',
                     '--defsym=destination=0x2000beeb', '-e', 'candidate', '-o', elf, obj])
                results[mask] = section(elf.read_bytes())
                print(f'mask={mask:02d} {fixed(mask)} {results[mask].hex()} match={results[mask] == ref}')
        validate(results, ref)
        print('PASS: only mask 15 matches the 10-byte reference window')
        return 0
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print('FAIL:', exc, file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
