#!/usr/bin/env python3
"""Read-only audit of one RV32 JAL in a linked diagnostic ELF."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

PC = 0x14738
EXPECTED_TARGET = 0x8A56


class AuditError(ValueError):
    pass


def audit(data):
    def need(condition, message):
        if not condition:
            raise AuditError(message)

    need(len(data) >= 52, 'truncated ELF header')
    need(data[:7] == b'\x7fELF\x01\x01\x01', 'expected ELF32 little-endian version 1')
    header = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
    _, etype, machine, version, _, _, shoff, _, ehsize, _, _, shentsize, shnum, shstrndx = header
    need(etype == 2 and machine == 243 and version == 1 and ehsize == 52, 'expected linked RV32 ET_EXEC ELF')
    need(shentsize == 40 and shnum > 0 and 0 < shstrndx < shnum, 'unsupported section table')
    need(shoff <= len(data) and shnum * 40 <= len(data) - shoff, 'truncated section table')
    sections = [struct.unpack_from('<10I', data, shoff + 40 * i) for i in range(shnum)]
    strings = sections[shstrndx]
    need(strings[1] == 3 and strings[4] <= len(data) and strings[5] <= len(data) - strings[4], 'invalid section names')
    names = data[strings[4]:strings[4] + strings[5]]
    overlaps = []
    for i, s in enumerate(sections):
        name, typ, flags, addr, offset, size = s[:6]
        need(addr + size <= 0x100000000, 'section address overflow')
        if size > 0 and flags & 4 and addr < PC + 4 and PC < addr + size:
            overlaps.append((i, s))
    need(len(overlaps) == 1, 'expected exactly one executable section overlapping instruction')
    index, s = overlaps[0]
    name, typ, flags, addr, offset, size = s[:6]
    need(flags & 2 and typ == 1, 'section must be allocated SHT_PROGBITS (not NOBITS)')
    need(not flags & 0x800, 'compressed section unsupported')
    alignment = s[8]
    need(alignment == 0 or alignment & (alignment - 1) == 0, 'invalid section alignment')
    need(addr <= PC and PC + 4 <= addr + size, 'instruction crosses section boundary')
    need(offset <= len(data) and size <= len(data) - offset, 'section missing file bytes')
    need(name < len(names), 'invalid section name offset')
    end = names.find(b'\0', name)
    need(end >= 0, 'unterminated section name')
    section_name = names[name:end].decode('utf-8', errors='backslashreplace')
    raw = data[offset + PC - addr:offset + PC - addr + 4]
    word = int.from_bytes(raw, 'little')
    need(word & 0x7f == 0x6f, 'wrong opcode: expected JAL')
    rd = (word >> 7) & 31
    immediate = (((word >> 31) & 1) << 20 | ((word >> 12) & 0xff) << 12 |
                 ((word >> 20) & 1) << 11 | ((word >> 21) & 0x3ff) << 1)
    if immediate & (1 << 20):
        immediate -= 1 << 21
    target = (PC + immediate) & 0xffffffff
    need(rd == 1, 'wrong JAL rd: expected x1')
    need(target == EXPECTED_TARGET, 'wrong JAL immediate/target')
    return {'sha256': hashlib.sha256(data).hexdigest(), 'section_index': index,
            'section_name': section_name, 'section_address': f'0x{addr:x}',
            'pc': f'0x{PC:x}', 'raw_bytes': raw.hex(' '), 'rd': rd,
            'signed_offset': immediate, 'target': f'0x{target:x}'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('elf', type=Path, help='existing linked diagnostic ELF (read only)')
    args = parser.parse_args()
    try:
        result = audit(args.elf.read_bytes())
    except (OSError, AuditError) as exc:
        print(f'audit failed: {exc}', file=sys.stderr)
        return 1
    print(json.dumps({'elf': str(args.elf), **result}, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
