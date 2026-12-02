#!/usr/bin/env python3
"""Read-only, offline check of a supplied RV32 executable."""
import argparse
import hashlib
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SOURCE = ROOT / 'experiments/v4160-b0b0-return-value-candidate/leaf.c'
HEADER = ROOT / 'experiments/v4160-b0b0-return-value-candidate/leaf.h'
SOURCE_SHA = '125459d53d0c9a111b2f28d7b5949b9945b64de777fc13403b5fb2849dadee56'
HEADER_SHA = '4c16e55b67d349cd1fbc04aaeeb01d299239cf934eb4f53ecdd1cdd90daf4e77'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
ADDR = 0xb0b0
REF = bytes.fromhex('97170020a38da7e28280')
OBSERVED = bytes.fromhex('b7c50020a385a5ee8280')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def reference(image, source, header):
    require(hashlib.sha256(source).hexdigest() == SOURCE_SHA, 'candidate source pin mismatch')
    require(hashlib.sha256(header).hexdigest() == HEADER_SHA, 'candidate header pin mismatch')
    require(hashlib.sha256(image).hexdigest() == SHA, 'BIN SHA-256 mismatch')
    window = image[ADDR - 0x8000:ADDR - 0x8000 + 10]
    require(window == REF, 'reference bytes or length mismatch')
    return window


def section(data):
    def span(off, size):
        require(off <= len(data) and size <= len(data) - off, 'ELF bounds')
        return data[off:off + size]

    def unpack(fmt, off):
        return struct.unpack(fmt, span(off, struct.calcsize(fmt)))

    h = unpack('<16sHHIIIIIHHHHHH', 0)
    require(h[0][:7] == b'\x7fELF\x01\x01\x01' and h[1:4] == (2, 243, 1), 'ELF identification')
    require(h[4] == ADDR, 'entry address')
    require(h[7] & 1, 'RISC-V RVC flag missing')
    require((h[8], h[9], h[11]) == (52, 32, 40), 'ELF header sizes')
    require(h[10] > 0 and h[12] > 0 and 0 < h[13] < h[12], 'ELF table counts')
    span(h[5], h[9] * h[10])
    span(h[6], h[11] * h[12])
    sections = [unpack('<10I', h[6] + i * 40) for i in range(h[12])]
    names = sections[h[13]]
    require(names[1] == 3, 'invalid section name table type')
    strings = span(names[4], names[5])
    require(strings and strings[0] == 0 and strings[-1] == 0, 'invalid section name table')
    found = []
    for s in sections:
        require(s[0] < len(strings), 'section name out of bounds')
        end = strings.find(b'\0', s[0])
        require(end >= 0, 'unterminated section name')
        if s[1] != 8:  # SHT_NOBITS has no file payload
            span(s[4], s[5])
        require(s[3] + s[5] <= 0x100000000, 'section address overflow')
        if strings[s[0]:end] == b'.text':
            found.append(s)
    require(len(found) == 1, 'missing or duplicate .text')
    s = found[0]
    require(s[1] == 1 and s[2] & 6 == 6 and s[3] == ADDR and s[5] == 10, 'invalid .text')
    mapped = 0
    for i in range(h[10]):
        p = unpack('<8I', h[5] + i * 32)
        if p[0] != 1:
            continue
        require(p[4] <= p[5] and p[2] + p[5] <= 0x100000000, 'invalid PT_LOAD size')
        align = p[7]
        require(align <= 1 or align & (align - 1) == 0, 'invalid PT_LOAD alignment')
        require(align <= 1 or (p[2] - p[1]) % align == 0, 'incongruent PT_LOAD alignment')
        span(p[1], p[4])
        if p[5] and p[2] < s[3] + s[5] and s[3] < p[2] + p[5]:
            require(p[6] & 1 and p[2] <= s[3] and s[3] + s[5] <= p[2] + p[4]
                    and p[1] <= s[4] and s[4] + s[5] <= p[1] + p[4]
                    and s[3] - p[2] == s[4] - p[1], 'overlapping PT_LOAD does not map .text executable')
            mapped += 1
    require(mapped == 1, '.text must have exactly one executable PT_LOAD mapping')
    return span(s[4], s[5])


def decode(code):
    require(len(code) == 10, 'instruction length')
    first, store, ret = struct.unpack('<IIH', code)
    opcode = first & 0x7f
    rd = (first >> 7) & 31
    require(opcode in (0x17, 0x37) and rd != 0, 'expected AUIPC/LUI')
    require(store & 0x7f == 0x23 and (store >> 12) & 7 == 0, 'expected SB')
    rs1, rs2 = (store >> 15) & 31, (store >> 20) & 31
    require(rs1 == rd and ret == 0x8082, 'store base or c.ret invalid')
    imm = ((store >> 25) << 5) | ((store >> 7) & 31)
    imm = imm - 4096 if imm & 0x800 else imm
    base = first & 0xfffff000
    address = (base + (ADDR if opcode == 0x17 else 0) + imm) & 0xffffffff
    return {'op': 'AUIPC' if opcode == 0x17 else 'LUI', 'base_reg': rd,
            'source_reg': rs2, 'offset': imm, 'address': address, 'return': 'c.ret'}


def check(elf, image, source, header):
    ref = reference(image, source, header)
    got = section(elf)
    r, g = decode(ref), decode(got)
    require(r == {'op': 'AUIPC', 'base_reg': 15, 'source_reg': 10, 'offset': -453,
                  'address': 0x2000beeb, 'return': 'c.ret'}, 'reference decode mismatch')
    require(got == OBSERVED, 'ELF does not match pinned observed candidate bytes')
    require(g == {'op': 'LUI', 'base_reg': 11, 'source_reg': 10, 'offset': -277,
                  'address': 0x2000beeb, 'return': 'c.ret'}, 'candidate decode mismatch')
    return ref, got, r, g


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--elf', required=True, type=Path, help='existing ELF; read only')
    args = parser.parse_args(argv)
    try:
        ref, got, r, g = check(args.elf.read_bytes(), BIN.read_bytes(), SOURCE.read_bytes(), HEADER.read_bytes())
        print('reference:', ref.hex(), r)
        print('ELF:      ', got.hex(), g)
        if ref != got:
            print('MISMATCH: ELF .text differs from BIN target bytes')
            return 1
        print('target bytes match')
        return 0
    except (OSError, ValueError, UnicodeError) as exc:
        print('FAIL:', exc, file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
