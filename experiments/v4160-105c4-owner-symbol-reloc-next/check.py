#!/usr/bin/env python3
"""Snapshot envelope check only. No symbol or relocation equivalence is asserted."""
import hashlib
import pathlib
import struct
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
PREVIOUS = ROOT / 'experiments/v4160-105c4-owner-delta-diagnostic-next'
PINS = {
    'c-original.o': 'a58879219bfd653f73d11e11ddf24feab5ab14929ddc7b83a86534a9069fe62a',
    'c-split.o': '811fb1f953d6ae54b7d1bc2e589cd1f53988b9031eed1494f71a8ccfa32d7fd5',
    'cpp-original.o': 'a58879219bfd653f73d11e11ddf24feab5ab14929ddc7b83a86534a9069fe62a',
    'cpp-split.o': '811fb1f953d6ae54b7d1bc2e589cd1f53988b9031eed1494f71a8ccfa32d7fd5',
}

MAX_SNAPSHOT_BYTES = 1024 * 1024
MAX_SYMBOLS = 100_000
MAX_RELOCATIONS = 100_000
MAX_NAME_BYTES = 4 * 1024 * 1024
MAX_STRING_TABLE_BYTES = 4 * 1024 * 1024
MAX_NAME_SCAN_BYTES = 8 * 1024 * 1024

class Invalid(ValueError):
    pass

def need(condition, message):
    if not condition:
        raise Invalid(message)

def check_envelope(data):
    need(len(data) >= 52, 'truncated ELF header')
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
    need(h[0][:7] == b'\x7fELF\x01\x01\x01' and h[1:4] == (1, 243, 1), 'unsupported ELF')
    need(h[8] == 52 and h[9] == 0 and h[10] == 0, 'unsupported header or program headers')
    off, size, count, names = h[6], h[11], h[12], h[13]
    need(size == 40 and 0 < count < 0xff00 and 0 < names < count, 'unsupported section table')
    need(off <= len(data) and count <= (len(data) - off) // size, 'section table out of bounds')
    sections = [struct.unpack_from('<10I', data, off + i * size) for i in range(count)]
    need(sections[0] == (0,) * 10 and sections[names][1] == 3, 'invalid section headers')
    for s in sections[1:]:
        alignment = s[8]
        need(alignment == 0 or alignment & (alignment - 1) == 0, 'invalid section alignment')
        need(alignment <= 1 or s[4] % alignment == 0, 'misaligned section offset')
        need(alignment <= 1 or s[3] % alignment == 0, 'misaligned section address')
        # SHT_NOBITS occupies no bytes in the file.
        if s[1] != 8:
            need(s[4] <= len(data) and s[5] <= len(data) - s[4], 'section out of bounds')
    return count

def decode(data):
    """Decode bounded records, preserving indexes and duplicates; never compare objects."""
    count = check_envelope(data)
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
    sections = [struct.unpack_from('<10I', data, h[6] + 40 * i) for i in range(count)]

    string_tables = {}
    string_table_bytes = 0

    def string_table(index):
        nonlocal string_table_bytes
        need(0 < index < count and sections[index][1] == 3, 'invalid string table link')
        if index not in string_tables:
            s = sections[index]
            start, size = s[4], s[5]
            need(size <= MAX_STRING_TABLE_BYTES - string_table_bytes, 'string table byte limit exceeded')
            need(size and data[start] == 0 and data[start + size - 1] == 0, 'malformed string table')
            string_table_bytes += size
            string_tables[index] = (start, size)
        return string_tables[index]

    name_bytes = 0
    scan_bytes = 0

    def name(table, index):
        nonlocal name_bytes, scan_bytes
        start, size = table
        need(index < size, 'name index out of bounds')
        remaining = min(MAX_NAME_BYTES - name_bytes + 1, MAX_NAME_SCAN_BYTES - scan_bytes)
        start += index
        end = data.find(b'\0', start, min(start + size - index, start + remaining))
        need(end != -1, 'unterminated name or name byte limit exceeded')
        scan_bytes += end - start + 1
        name_bytes += end - start
        try:
            return data[start:end].decode('utf-8')
        except UnicodeDecodeError as exc:
            raise Invalid('invalid UTF-8 name') from exc

    names = string_table(h[13])
    section_names = [name(names, s[0]) for s in sections]
    symbols = []
    tables = {}
    for i, s in enumerate(sections):
        need(s[1] != 9, f'section {i}: unsupported SHT_REL')
        need(s[1] != 18, f'section {i}: unsupported SHT_SYMTAB_SHNDX')
        if s[1] != 2:
            continue
        need(s[9] == 16 and s[5] % 16 == 0 and s[5] >= 16, f'symtab {i}: invalid entry size')
        strings = string_table(s[6])
        n = s[5] // 16
        need(n <= MAX_SYMBOLS - len(symbols), 'aggregate symbol limit exceeded')
        need(1 <= s[7] <= n, f'symtab {i}: invalid local boundary')
        records = []
        for j in range(n):
            raw = struct.unpack_from('<IIIBBH', data, s[4] + j * 16)
            no, value, size, info, other, shndx = raw
            need(j != 0 or raw == (0, 0, 0, 0, 0, 0), f'symtab {i}: invalid null symbol')
            need((info >> 4 == 0) == (j < s[7]), f'symtab {i}: invalid local boundary')
            need(shndx != 0xffff, f'symtab {i}: unsupported SHN_XINDEX')
            need(shndx in (0, 0xfff1, 0xfff2) or 0 < shndx < count,
                 f'symtab {i}: invalid symbol section index')
            record = {'table': i, 'index': j, 'name': name(strings, no),
                      'type': info & 15, 'binding': info >> 4, 'other': other,
                      'section': shndx, 'value': value, 'size': size}
            records.append(record)
            symbols.append(record)
        tables[i] = records

    relocs = []
    for i, s in enumerate(sections):
        if s[1] != 4:
            continue
        need(s[9] == 12 and s[5] % 12 == 0, f'rela {i}: invalid entry size')
        need(s[6] in tables, f'rela {i}: invalid symtab link')
        source = s[7]
        need(0 < source < count and sections[source][1] in (1, 8), f'rela {i}: invalid source')
        n = s[5] // 12
        need(n <= MAX_RELOCATIONS - len(relocs), 'aggregate relocation limit exceeded')
        for j in range(n):
            offset, info, addend = struct.unpack_from('<IIi', data, s[4] + j * 12)
            target = info >> 8
            need(offset < sections[source][5], f'rela {i}: source offset out of bounds')
            need(target < len(tables[s[6]]), f'rela {i}: target index out of bounds')
            relocs.append({'section': i, 'index': j, 'source': source,
                           'source_name': section_names[source], 'offset': offset,
                           'type': info & 255, 'target_table': s[6],
                           'target_index': target, 'target': tables[s[6]][target],
                           'addend': addend})
    return {'section_names': section_names, 'symbols': symbols, 'relocations': relocs}

def main():
    try:
        for name, expected in PINS.items():
            try:
                with (PREVIOUS / name).open('rb') as stream:
                    data = stream.read(MAX_SNAPSHOT_BYTES + 1)
            except OSError as exc:
                raise Invalid(f'{name}: file access error ({type(exc).__name__})') from None
            need(len(data) <= MAX_SNAPSHOT_BYTES, f'{name}: snapshot byte limit exceeded')
            need(hashlib.sha256(data).hexdigest() == expected, f'{name}: snapshot hash mismatch')
            result = decode(data)
            print(f"{name}: {len(result['section_names'])} sections, {len(result['symbols'])} symbols, {len(result['relocations'])} RELA entries")
        print('Diagnostics only; no equivalence claim.')
        return 0
    except (Invalid, struct.error) as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        return 1

if __name__ == '__main__':
    sys.exit(main())
