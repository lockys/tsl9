"""Pure parser for the bounded llvm-readelf -rW RELA text format."""
import re

_SECTION = re.compile(r"Relocation section '([^'\s]+)' at offset 0x[0-9a-fA-F]+ contains ([0-9]+) entries?:")
_HEADER = re.compile(r'Offset\s+Info\s+Type\s+Symbol\s+Value\s+Symbol\s+Name\s*\+\s*Addend')
_RECORD = re.compile(r'([0-9a-fA-F]+)\s+([0-9a-fA-F]+)\s+(R_[A-Za-z0-9_]+)\s+([0-9a-fA-F]+)\s+(\S+)\s+([+-])\s+((?:0x)?[0-9a-fA-F]+)')

# ELF RISC-V relocation numbers supported by this bounded parser.
_TYPES = {'R_RISCV_32': 1, 'R_RISCV_64': 2}


def parse_relocations(text):
    """Return section counts and records, rejecting malformed or inconsistent input.

    Records contain section, offset, type, symbol, addend, full info and symbol
    value. The ELF32 symbol index is info >> 8. Addends are hexadecimal.
    Only symbol-bearing RELA records with supported types are accepted.
    """
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    records = []
    sections = {}
    i = 0
    while i < len(lines):
        section = _SECTION.fullmatch(lines[i])
        if not section or section[1] in sections:
            raise ValueError('invalid or duplicate relocation section')
        count = int(section[2])
        sections[section[1]] = count
        i += 1
        if i >= len(lines) or not _HEADER.fullmatch(lines[i]):
            raise ValueError('missing relocation column header')
        i += 1
        for _ in range(count):
            if i >= len(lines):
                raise ValueError('truncated relocation section')
            record = _RECORD.fullmatch(lines[i])
            if not record:
                raise ValueError('malformed relocation record')
            info = int(record[2], 16)
            if record[3] not in _TYPES or info & 0xff != _TYPES[record[3]]:
                raise ValueError('unknown or inconsistent relocation type')
            addend = int(record[7], 16) * (-1 if record[6] == '-' else 1)
            records.append((section[1], int(record[1], 16), record[3], record[5], addend,
                            info, int(record[4], 16)))
            i += 1
    if not sections:
        raise ValueError('no relocation sections')
    return sections, records


def matches_expected(text):
    """Require the complete captured output to contain exactly the expected record."""
    sections, records = parse_relocations(text)
    return (sections == {'.rela.data.probe': 1}
            and len(records) == 1
            and records[0][:5] == ('.rela.data.probe', 0, 'R_RISCV_32', 'external_symbol', 7))
