#!/usr/bin/env python3
"""Offline reference-address link diagnostic. Generated ELF is never executed."""
import argparse
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STRICT = ROOT / 'experiments/v4160-b0b0-combined-strict-link/verify.py'
STRICT_SHA = 'b064147def4b10a016108c834174720572708a9ac11941863c32502827cfb1c1'
# Explicit identities, never inferred from a hexadecimal name suffix.
EXTERNAL = frozenset('''tsl9_callback_external_9124 tsl9_callback_provider_entry_13d48 tsl9_callback_table_entry_90b0 tsl9_feature_external_82a8 tsl9_feature_external_f1c2 tsl9_output_builder_provider_d810 tsl9_record_dispatch_provider_1811a tsl9_record_helpers_provider_1a430 tsl9_record_helpers_provider_1a454 tsl9_record_helpers_provider_1a478 tsl9_record_helpers_provider_a3cc tsl9_record_helpers_provider_bd46 tsl9_record_helpers_provider_bd50 tsl9_record_helpers_provider_edf2 tsl9_record_helpers_provider_ee30 tsl9_record_helpers_provider_ee9a tsl9_record_helpers_provider_eee0 tsl9_rom_driver_external_9792'''.split())


def need(ok, message):
    if not ok:
        raise ValueError(message)


def witnesses(spec, image, base):
    undefined = spec['undefined']
    need(isinstance(undefined, list) and len(undefined) == 18 and set(undefined) == EXTERNAL, 'spec undefined inventory')
    addresses = {}
    for row in spec['controls'] + spec['PC_relative_pairs']:
        name, address = row['target'], row['target_PC']
        need(isinstance(name, str) and re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', name) is not None, 'unsafe target')
        need(type(address) is int and 0 <= address <= 0xffffffff, 'invalid target_PC')
        need(name not in addresses or addresses[name] == address, 'conflicting target_PC: ' + name)
        addresses[name] = address
    for region in spec['regions']:
        name, start = region['name'], region['start']
        need(name not in addresses or addresses[name] == start, 'target_PC conflicts with region: ' + name)
    need(EXTERNAL <= addresses.keys(), 'missing spec target_PC')
    result = {name: addresses[name] for name in EXTERNAL}
    need(len(set(result.values())) == 18, 'external addresses not one-to-one')
    result['destination'] = destination(image, base)
    need(len(set(result.values())) == 19, 'duplicate witness address')
    return result


def destination(image, base):
    off = 0xb0b0 - base
    need(off >= 0 and len(image[off:off+10]) == 10, 'b0b0 window missing')
    a = int.from_bytes(image[off:off+4], 'little')
    s = int.from_bytes(image[off+4:off+8], 'little')
    need(a & 0x7f == 0x17 and (a >> 7) & 31 == 15, 'b0b0 not AUIPC a5')
    need(s & 0x7f == 0x23 and (s >> 12) & 7 == 0 and (s >> 15) & 31 == 15 and (s >> 20) & 31 == 10, 'b0b0 not SB a0 via a5')
    need(image[off+8:off+10] == b'\x82\x80', 'b0b0 return mismatch')
    upper = a & 0xfffff000
    if upper & 0x80000000:
        upper -= 1 << 32
    low = ((s >> 25) << 5) | ((s >> 7) & 31)
    if low & 0x800:
        low -= 0x1000
    return (0xb0b0 + upper + low) & 0xffffffff


def check_inventory(strict, elf, expected):
    inventory = strict.undefined_inventory(elf)
    need(set(inventory) == set(expected), 'combined undefined inventory differs from witnesses')
    for s in elf.symbols:
        need(s['info'] >> 4 != 2, 'weak symbol: ' + s['name'])
        if s['index'] == 0 and s['name']:
            need(s['info'] == 0x10 and s['other'] == 0 and s['value'] == 0 and s['size'] == 0, 'undefined symbol shape: ' + s['name'])
    need(all(inventory[name] > 0 for name in inventory), 'unreferenced undefined symbol')


def defsym_args(witness):
    result = []
    for name, addr in sorted(witness.items()):
        need(re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', name) is not None, 'unsafe witness name')
        need(type(addr) is int and 0 <= addr <= 0xffffffff, 'invalid witness value')
        result.append('--defsym=%s=0x%x' % (name, addr))
    return result


def script_for(strict, regions):
    script = strict.script_for(regions)
    # The only extra input permitted is the checked zero-byte .text placeholder.
    script = script.replace('KEEP(*(.text.' + regions[0]['name'] + '))', 'KEEP(*(.text)) KEEP(*(.text.' + regions[0]['name'] + '))', 1)
    return 'PHDRS { diagnostic PT_NULL; }\n' + script.replace(') }\n', ') } :NONE\n')


def preflight_elf(raw):
    """Bound the parser's ELF32 metadata and reject ambiguous file extents first."""
    need(len(raw) >= 52 and raw[:7] == b'\x7fELF\x01\x01\x01', 'invalid ELF header')
    kind, machine, version = struct.unpack_from('<HHI', raw, 16)
    need(kind in (1, 2) and machine == 243 and version == 1, 'unexpected ELF type/machine/version')
    phoff, shoff = struct.unpack_from('<II', raw, 28)
    ehsize, phentsize, phnum, shentsize, shnum, shstrndx = struct.unpack_from('<HHHHHH', raw, 40)
    need(ehsize == 52 and shentsize == 40 and 0 < shnum < 0xff00,
         'invalid or extended ELF section table')
    need(shoff >= ehsize and shoff + shnum * shentsize <= len(raw), 'section header table out of bounds')
    need(phnum != 0xffff and (phnum == 0 or (phentsize == 32 and phoff >= ehsize
         and phoff + phnum * phentsize <= len(raw))), 'invalid program header table')
    sections = [struct.unpack_from('<10I', raw, shoff + i * shentsize) for i in range(shnum)]
    need(sections[0][1] == 0 and sections[0][5] == 0, 'invalid null section')
    need(0 < shstrndx < shnum, 'invalid section-name string table index')
    need(not any(s[1] == 11 for s in sections), 'SHT_DYNSYM forbidden')
    need(not any(s[1] == 19 for s in sections), 'SHT_RELR forbidden')
    symtabs = [s for s in sections if s[1] == 2]
    need(len(symtabs) == 1, 'expected exactly one symbol table')
    symtab = symtabs[0]
    need(symtab[9] == 16 and symtab[5] >= 16 and symtab[5] % 16 == 0,
         'invalid symbol table size/entry size')
    need(0 < symtab[6] < shnum, 'invalid symbol-name string table index')
    for index, label in ((shstrndx, 'section-name'), (symtab[6], 'symbol-name')):
        s = sections[index]
        need(s[1] == 3, label + ' table must be SHT_STRTAB')
        offset, size = s[4:6]
        need(size > 0 and offset <= len(raw) and size <= len(raw) - offset,
             label + ' string table out of bounds')
        need(raw[offset] == 0 and raw[offset + size - 1] == 0,
             label + ' string table lacks boundary NUL')
    spans = [(0, ehsize, 'ELF header'), (shoff, shoff + shnum * shentsize, 'section header table')]
    if phnum:
        spans.append((phoff, phoff + phnum * phentsize, 'program header table'))
    for index, s in enumerate(sections[1:], 1):
        if s[1] == 8:  # NOBITS is never accepted as either string table above.
            continue
        offset, size = s[4:6]
        need(offset <= len(raw) and size <= len(raw) - offset, 'section file extent out of bounds: %d' % index)
        if size:
            spans.append((offset, offset + size, 'section %d' % index))
    spans.sort()
    for left, right in zip(spans, spans[1:]):
        need(left[1] <= right[0], 'overlapping file extents: ' + left[2] + ' / ' + right[2])
    symoff, symsize = symtab[4:6]
    strings = sections[symtab[6]]
    stroff, strsize = strings[4:6]
    need(raw[symoff:symoff + 16] == bytes(16), 'symbol[0] must be the zero null symbol')
    for offset in range(symoff + 16, symoff + symsize, 16):
        name, value, size, info, other, index = struct.unpack_from('<IIIBBH', raw, offset)
        if index == 0:
            need(name < strsize and raw[stroff + name] != 0
                 and raw.find(b'\0', stroff + name, stroff + strsize) != -1,
                 'unnamed or invalid undefined symbol')
            need(value == 0 and size == 0 and other == 0 and info >> 4 in (1, 2)
                 and info & 15 in (0, 1, 2), 'invalid undefined symbol shape')


def parse_elf(reader, path):
    # Parse exactly the immutable bytes validated above, never reopen the file.
    raw = path.read_bytes()
    preflight_elf(raw)
    class Snapshot:
        def read_bytes(self):
            return raw
    return reader(Snapshot())


def check_headers(raw):
    need(len(raw) >= 52 and raw[:7] == b'\x7fELF\x01\x01\x01', 'invalid ELF header')
    entry, phoff = struct.unpack_from('<II', raw, 24)
    phentsize, phnum = struct.unpack_from('<HH', raw, 42)
    need(entry == 0, 'nonzero ELF entry')
    need(phnum == 0 or (phentsize == 32 and phoff >= 52 and phoff + phentsize * phnum <= len(raw)), 'invalid program headers')
    need(all(struct.unpack_from('<I', raw, phoff + i * phentsize)[0] != 1 for i in range(phnum)), 'PT_LOAD forbidden')


def check_file_layout(elf):
    """Conservatively reject all overlapping file-backed sections and metadata."""
    raw = elf.raw
    check_headers(raw)
    ehsize = struct.unpack_from('<H', raw, 40)[0]
    phoff, shoff = struct.unpack_from('<II', raw, 28)
    phentsize, phnum, shentsize, shnum = struct.unpack_from('<HHHH', raw, 42)
    need(ehsize == 52 and shentsize == 40 and shnum > 0 and shnum == len(elf.sections),
         'invalid ELF section table metadata')
    need(shoff >= ehsize and shoff + shnum * shentsize <= len(raw), 'section header table out of bounds')
    spans = [(0, ehsize, 'ELF header'), (shoff, shoff + shnum * shentsize, 'section header table')]
    if phnum:
        spans.append((phoff, phoff + phnum * phentsize, 'program header table'))
    for s in elf.sections:
        if s['index'] == 0:  # SHT_NULL has no section data or meaningful alignment.
            need(s['type'] == 0 and s['size'] == 0, 'invalid null section')
            continue
        align = s['alignment']
        need(type(align) is int and align > 0 and align & (align - 1) == 0
             and s['address'] % align == 0, 'invalid section alignment: ' + s['name'])
        if s['type'] == 8:  # SHT_NOBITS occupies no file bytes.
            continue
        offset, size = s['offset'], s['size']
        need(type(offset) is int and type(size) is int and offset >= 0 and size >= 0
             and offset <= len(raw) and size <= len(raw) - offset,
             'section file extent out of bounds: ' + s['name'])
        if size:
            spans.append((offset, offset + size, 'section ' + s['name']))
    spans.sort()
    for left, right in zip(spans, spans[1:]):
        need(left[1] <= right[0], 'overlapping file extents: ' + left[2] + ' / ' + right[2])


def final_report(elf, regions, image, base, witness):
    check_file_layout(elf)
    errors = []
    if elf.kind != 2 or elf.flags != 1: errors.append('ELF type/flags')
    if elf.relocations or any(s['type'] in (4, 9, 19) for s in elf.sections): errors.append('remaining REL/RELA/RELR relocations')
    if any(s['index'] == 0 and s['name'] for s in elf.symbols): errors.append('undefined symbols')
    if any(s['info'] >> 4 == 2 for s in elf.symbols): errors.append('weak symbols')
    for name, addr in witness.items():
        syms = [s for s in elf.symbols if s['name'] == name]
        if len(syms) != 1 or syms[0]['index'] != 0xfff1 or syms[0]['value'] != addr or syms[0]['info'] >> 4 != 1:
            errors.append('ABS witness: ' + name)
    sections = [s for s in elf.sections if s['flags'] & 2]
    names = [s['name'] for s in sections]
    expected_names = {'.text.' + r['name'] for r in regions}
    if len(names) != len(set(names)): errors.append('duplicate allocated section')
    if set(names) - expected_names: errors.append('extra allocated sections: ' + str(sorted(set(names) - expected_names)))
    totals = [0, 0, 0]
    for r in regions:
        name = '.text.' + r['name']
        found = [s for s in sections if s['name'] == name]
        expected = image[r['start']-base:r['end']-base]
        need(len(expected) == r['bytes'], 'reference slice missing')
        data = b''
        if len(found) == 1:
            s = found[0]
            if s['address'] != r['start'] or s['size'] != r['bytes'] or s['type'] != 1 or s['flags'] != 6:
                errors.append('section shape: ' + name)
            if s['address'] == r['start'] and s['type'] == 1:
                data = elf.data(s)
                need(len(data) == s['size'], 'truncated section data')
            syms = [x for x in elf.symbols if x['name'] == r['name']]
            if len(syms) != 1 or syms[0]['index'] != s['index'] or syms[0]['value'] != r['start'] or syms[0]['size'] != s['size'] or syms[0]['info'] != 0x12 or syms[0]['other'] != 0:
                errors.append('region symbol: ' + name)
            start, size = s['address'], s['size']
        else:
            errors.append('missing/duplicate section: ' + name)
            start, size = None, 0
        count = min(len(data), len(expected))
        matched = sum(data[i] == expected[i] for i in range(count))
        mismatched = count - matched
        missing = len(expected) - count
        totals = [a+b for a,b in zip(totals, (matched, mismatched, missing))]
        print('%s start=%s length=%d spec_start=0x%x spec_length=%d matched=%d mismatched=%d missing=%d' % (name, 'missing' if start is None else hex(start), size, r['start'], r['bytes'], matched, mismatched, missing), flush=True)
        if mismatched or missing: errors.append('byte mismatch/missing: ' + name)
    print('TOTAL matched=%d mismatched=%d missing=%d' % tuple(totals), flush=True)
    need(not errors, '; '.join(errors))
    return tuple(totals)


def run_mode(mode, root, env, q, strict, p, reader, flags, unit, src, split, leaf, names, regions, image, base, witness, clang, lld):
    folder = root / mode
    folder.mkdir()
    for name, data in (('original', src), ('split', split), ('leaf', leaf)):
        path = folder / (name + '.c')
        with path.open('xb') as f: f.write(data)
        need(path.read_bytes() == data, 'temporary source mismatch')
        strict.invoke(q, clang, q.CLANG_SHA, [*flags(unit, mode), *(q.EXTRA if name == 'leaf' else []), '-c', path, '-o', folder / (name + '.o')], folder, env)
        reader(folder / (name + '.o'))  # Gate each original compiler object before LLD sees it.
    for inputs, output in ((['original.o'], 'baseline.o'), (['split.o', 'leaf.o'], 'combined.o'), (['leaf.o'], 'leaf_partial.o')):
        strict.invoke(q, lld, q.LLD_SHA, ['-r', '--no-relax', *(folder / x for x in inputs), '-o', folder / output], folder, env)
    combined = reader(folder / 'combined.o')
    q.compare(p, reader(folder / 'baseline.o'), combined, reader(folder / 'leaf.o'), reader(folder / 'leaf_partial.o'), names)
    print(mode + ': partial selected facts match; 18 spec target_PC values are pinned-spec assumptions, not independently decoded', flush=True)
    strict.check_object(combined, regions)
    # Clang/LLD emit an empty .text input placeholder; it contributes no bytes.
    empty_alloc = [s for s in combined.sections if s['flags'] & 2 and s['size'] == 0]
    need(len(empty_alloc) <= 1 and all(s['name'] == '.text' and s['type'] == 1 and s['flags'] == 6 and s['address'] == 0 for s in empty_alloc), 'unexpected empty allocated input section')
    check_inventory(strict, combined, witness)
    script = folder / 'selected.ld'
    with script.open('x', encoding='ascii') as f: f.write(script_for(strict, regions))
    for name, value in sorted(witness.items()): print('%s witness %s=0x%x' % (mode, name, value), flush=True)
    result = strict.invoke(q, lld, q.LLD_SHA, ['--no-relax', '--error-limit=0', '-T', script, *defsym_args(witness), '-e', '0', folder / 'combined.o', '-o', folder / 'final.elf'], folder, env, True)
    print(mode + ': final linker exit ' + str(result.returncode), flush=True)
    print(mode + ': linker stdout:\n' + (result.stdout.decode('utf-8', 'replace') or '<empty>'), flush=True)
    print(mode + ': linker stderr:\n' + (result.stderr.decode('utf-8', 'replace') or '<empty>'), flush=True)
    need(result.returncode == 0, 'final linker failed')
    need(not result.stdout and not result.stderr, 'successful link emitted diagnostics')
    final_report(reader(folder / 'final.elf'), regions, image, base, witness)
    print(mode + ': all selected windows match; reference-only, not firmware equivalence', flush=True)


def run_modes(run_one):
    failed = False
    for mode in ('c', 'cpp'):
        try:
            run_one(mode)
        except (OSError, ValueError, KeyError, TypeError, IndexError, UnicodeError, struct.error, subprocess.TimeoutExpired) as exc:
            failed = True
            print(mode + ': FAIL: ' + str(exc), file=sys.stderr, flush=True)
    return failed


def run(clang, lld):
    # Bootstrap strict using only its exact checked bytes.
    import hashlib, types
    data = STRICT.read_bytes()
    need(hashlib.sha256(data).hexdigest() == STRICT_SHA, 'strict verifier SHA-256 mismatch')
    strict = types.ModuleType('strict'); strict.__file__ = str(STRICT)
    exec(compile(data, str(STRICT), 'exec'), strict.__dict__)
    q = strict.load(strict.PARTIAL, strict.PARTIAL_SHA, 'partial')
    layout = strict.load(strict.LAYOUT, strict.LAYOUT_SHA, 'layout')
    p = q.load_previous()
    q.tool(clang, q.CLANG_SHA); q.tool(lld, q.LLD_SHA)
    src = (ROOT / p.SOURCE).read_bytes()
    unit = p.manifest_check(layout.parse_spec(p.MANIFEST.read_bytes()), src, (ROOT / p.ORIGIN).read_bytes())
    split = p.split(src); leaf = q.checked(q.LEAF.read_bytes(), q.LEAF_SHA, 'leaf')
    spec_data, image = layout.SPEC_PATH.read_bytes(), layout.BIN_PATH.read_bytes()
    layout.verify(spec_data, src, image)
    spec = layout.parse_spec(spec_data)
    regions = layout.validate_windows(spec['regions'], image, layout.BASE)
    need(len(regions) == 68, 'expected 68 regions')
    names = set(layout.source_inventory(src, regions))
    witness = witnesses(spec, image, layout.BASE)
    flags = p.load_pinned(p.FLAGS_SCRIPT, p.FLAGS_SHA, 'flags').flags
    pinned_reader = p.load_pinned(p.PARSER, p.PARSER_SHA, 'reader').ELF
    reader = lambda path: parse_elf(pinned_reader, path)
    with tempfile.TemporaryDirectory(prefix='.reference-', dir=HERE) as tmp:
        root = Path(tmp)
        env = {k: os.environ[k] for k in ('SYSTEMROOT', 'WINDIR', 'PATH') if k in os.environ}
        env.update(TEMP=tmp, TMP=tmp, TMPDIR=tmp)
        failed = run_modes(lambda mode: run_mode(mode, root, env, q, strict, p, reader, flags, unit, src, split, leaf, names, regions, image, layout.BASE, witness, clang, lld))
    print('Temporary files cleaned; static reference witnesses only; no ABI or firmware equivalence.', flush=True)
    need(not failed, 'one or more modes failed')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--clang', required=True, type=Path); ap.add_argument('--lld', required=True, type=Path)
    args = ap.parse_args()
    try:
        run(args.clang, args.lld)
    except (OSError, ValueError, KeyError, TypeError, IndexError, UnicodeError, struct.error, subprocess.TimeoutExpired) as exc:
        print('FAIL: ' + str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
