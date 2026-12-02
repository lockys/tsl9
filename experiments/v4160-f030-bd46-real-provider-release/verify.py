#!/usr/bin/env python3
"""Rebuild two selected original-address sections; never run target code."""
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import types

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
INPUT_PATHS = {
    'firmware.bin': 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin',
    'spec-v1.json': 'experiments/tsl9-record-helpers/spec-v1.json',
    'source-build-manifest.json': 'src/source-build-manifest.json',
    'record_helpers.c': 'src/native/receive/record_helpers.c',
    'record_continuations.c': 'src/native/receive/record_continuations.c',
    'elf32.py': 'analysis/v4160-irq-native-2026-10-21/compiler-review/elf32.py',
}
PINS = {
    'firmware.bin': '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
    'spec-v1.json': 'f658349a73f7b246cbb037fc32185afbd12773cf2fa1f924eafbf6687a081d44',
    'source-build-manifest.json': '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739',
    'record_helpers.c': 'deebd11bf4d9f852eade96fb581004ae2edbbbc14e3fbd11c5811bcd64e9e2f6',
    'record_continuations.c': '8f3e6bf141c89a8236e9eb075aa7d6af604c58e7ff8aec5b382462dd5a52d85e',
    'elf32.py': '00a231e3bbd881a9961c12fefd15565364cd813250a46a7b20851a6b9f3a2141',
}
TOOLS = {'clang.exe': '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6',
         'ld.lld.exe': 'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f',
         'stdint.h': '7ce5540d5fb6e8da9760928e76cbdd5ebef329d701ad598d30d8e6f9d5d78b34'}
CALLER = 'tsl9_record_helpers_block_f030'
PROVIDER = 'tsl9_record_helpers_provider_bd46'


def need(ok, message):
    if not ok:
        raise ValueError(message)


def checked(path, digest):
    b = path.read_bytes()
    need(hashlib.sha256(b).hexdigest() == digest, 'SHA-256 mismatch: ' + path.name)
    return b


def tool(path, args, cwd, success=True):
    checked(path, TOOLS[path.name])
    env = {k: os.environ[k] for k in ('SYSTEMROOT', 'WINDIR', 'PATH') if k in os.environ}
    env.update(TEMP=str(cwd), TMP=str(cwd), TMPDIR=str(cwd))
    p = subprocess.run([str(path), *map(str, args)], cwd=cwd, env=env,
                       stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
    checked(path, TOOLS[path.name])
    need((p.returncode == 0) == success, 'unexpected tool exit: ' + path.name)
    return p


def sym(e, name):
    s = [x for x in e.symbols if x['name'] == name]
    need(len(s) == 1, 'symbol count: ' + name)
    return s[0]


def caller_relocation(e):
    need(e.kind == 1 and e.flags == 1, 'caller ET_REL profile')
    s = sym(e, CALLER)
    need(s['info'] == 0x12 and s['size'] == 8 and s['value'] == 0 and 0 < s['index'] < len(e.sections), 'caller definition')
    section = e.sections[s['index']]
    owner = section['name']
    need(owner == '.text.' + CALLER and (section['type'], section['flags'], section['size']) == (1, 6, 8), 'caller section')
    need(sum(x['name'] == owner for x in e.sections) == 1, 'duplicate caller section')
    rs = [r for r in e.relocations if r['owner'] == owner]
    need(len(rs) == 1 and (rs[0]['offset'], rs[0]['type'], rs[0]['addend'], rs[0]['symbol']['name'], rs[0]['symbol']['index']) == (4, 17, 0, PROVIDER, 0), 'caller JAL relocation')
    target = rs[0]['symbol']
    need((target['info'], target['other'], target['value'], target['size']) == (0x10, 0, 0, 0), 'caller provider symbol metadata')
    return owner


def provider_definition(e):
    need(e.kind == 1 and e.flags == 1, 'provider ET_REL profile')
    s = sym(e, PROVIDER)
    need(s['info'] == 0x12 and s['size'] == 10 and s['value'] == 0 and 0 < s['index'] < len(e.sections), 'provider not a real definition')
    sec = e.sections[s['index']]
    need(sec['name'] == '.text.' + PROVIDER and sec['type'] == 1 and sec['flags'] == 6 and sec['size'] == 10, 'provider input section')
    need(sum(x['name'] == sec['name'] for x in e.sections) == 1, 'duplicate provider section')
    need(not [r for r in e.relocations if r['owner'] == sec['name']], 'unexpected provider relocation')


def check_final(e, image):
    need(e.kind == 2 and e.flags == 1, 'not RV32 final ELF')
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', e.raw)
    need(h[3] == 1 and h[8] == 52, 'final ELF header version/size')
    need(e.raw[h[6]:h[6] + 40] == bytes(40), 'final ELF section zero')
    need(e.sections[h[13]]['type'] == 3, 'final ELF section-name string table')
    undefined = [s for s in e.symbols if s['name'] and s['index'] == 0]
    need(not undefined, 'named undefined symbol: ' + repr(undefined))
    absolute = [s for s in e.symbols if s['index'] == 0xfff1 and s['info'] != 4]
    need(not absolute, 'non-file ABS symbol: ' + repr(absolute))
    need(not [s for s in e.sections if s['type'] in (4, 6, 9, 11, 19)], 'final dynamic/relocation section')
    names = [s['name'] for s in e.sections]
    need(len(names) == len(set(names)) and set(names) == {'', '.caller', '.provider', '.comment', '.riscv.attributes', '.symtab', '.strtab', '.shstrtab'}, 'final section inventory')
    need(len([s for s in e.sections if s['type'] == 2]) == 1, 'symbol table inventory')
    table = e.byname['.symtab']
    need(table['type'] == 2 and table['link'] < len(e.sections) and e.sections[table['link']]['type'] == 3, 'final ELF symbol string table')
    need(not [s for s in e.sections if (s['flags'] & 4) and not (s['flags'] & 2)], 'non-alloc executable section')
    need(h[4] == 0xf030, 'final ELF entry')
    need(h[9] == 32 and h[5] + h[9]*h[10] <= len(e.raw), 'program header bounds')
    need(all(struct.unpack_from('<I', e.raw, h[5]+32*i)[0] != 1 for i in range(h[10])), 'PT_LOAD')
    alloc = [s for s in e.sections if s['flags'] & 2]
    need({s['name'] for s in alloc} == {'.caller', '.provider'} and len(alloc) == 2, 'retained alloc inventory')
    rows = []
    for name, section, addr, size in ((CALLER, '.caller', 0xf030, 8), (PROVIDER, '.provider', 0xbd46, 10)):
        sec = e.byname[section]
        need((sec['type'], sec['flags'], sec['address'], sec['size']) == (1, 6, addr, size), 'section layout: ' + section)
        s = sym(e, name)
        need((s['info'], s['index'], s['value'], s['size']) == (0x12, sec['index'], addr, size), 'final function: ' + name)
        b = e.data(sec)
        need(b == image[addr-0x8000:addr-0x8000+size], 'BIN byte mismatch: ' + section)
        rows.append({'section': section, 'address': addr, 'bytes': b.hex(), 'matched': len(b)})
    # Decode the resolved JAL rather than just relying on the pinned bytes.
    word = struct.unpack_from('<I', e.data(e.byname['.caller']), 4)[0]
    imm = ((word >> 31) << 20) | (((word >> 21) & 1023) << 1) | (((word >> 20) & 1) << 11) | (((word >> 12) & 255) << 12)
    if imm & (1 << 20): imm -= 1 << 21
    need(word & 0xfff == 0x0ef and 0xf034 + imm == 0xbd46, 'resolved JAL target')
    return rows


def mutated_final_symbol(e, path, name, info, index):
    # Relocate a copy of the real final symtab to EOF and insert one entry.
    # Local FILE entries precede globals and adjust sh_info; no original entry changes.
    sec = e.byname['.symtab']
    strings = e.data(e.sections[sec['link']])
    name_offset = strings.find(name.encode() + b'\0') if name else 0
    need(name_offset >= 0, 'mutation name missing')
    entry = struct.pack('<IIIBBH', name_offset, 0, 0, info, 0, index)
    table = e.data(sec)
    local = info >> 4 == 0
    pos = sec['info'] * 16 if local else len(table)
    table = table[:pos] + entry + table[pos:]
    raw = bytearray(e.raw)
    raw.extend(b'\0' * (-len(raw) % 4))
    offset = len(raw); raw.extend(table)
    shoff = struct.unpack_from('<I', raw, 32)[0]
    header = shoff + sec['index'] * 40
    struct.pack_into('<II', raw, header + 16, offset, len(table))
    if local:
        struct.pack_into('<I', raw, header + 28, sec['info'] + 1)
    path.write_bytes(raw)


def script(provider_addr=0xbd46):
    return ('PHDRS { none PT_NULL; }\nSECTIONS { .provider 0x%x : { *(.text.%s) } :NONE .caller 0xf030 : { *(.text.%s) } :NONE }\n' % (provider_addr, PROVIDER, CALLER))


def must_reject(fn, label):
    try:
        fn()
    except (ValueError, KeyError, struct.error):
        return
    raise ValueError('negative accepted: ' + label)


def run():
    raw = {name: checked(ROOT / INPUT_PATHS[name], digest) for name, digest in PINS.items()}
    manifest = json.loads(raw['source-build-manifest.json'])
    spec = json.loads(raw['spec-v1.json'])
    image = raw['firmware.bin']
    need(len(image) == 76800, 'BIN length')
    units = {u['curated_unit']: u for u in manifest['native_units']}
    files = {f['destination']: f['sha256'] for f in manifest['files']}
    for name in ('record_helpers.c', 'record_continuations.c'):
        path = 'src/native/receive/' + name
        need(units[path]['profile'] == 'queue-consumer-a0-a5' and files[path] == PINS[name], 'manifest source/profile')
    regions = [x for x in spec['regions'] if x['name'] == CALLER]
    need(len(regions) == 1 and (regions[0]['start'], regions[0]['end']) == (0xf030, 0xf038), 'spec caller range')
    refs = [x for x in spec['controls'] if x['owner'] == CALLER]
    need(len(refs) == 1 and (refs[0]['offset'], refs[0]['PC'], refs[0]['type'], refs[0]['target'], refs[0]['target_PC']) == (4, 0xf034, 17, PROVIDER, 0xbd46), 'spec edge')
    need(spec['profile'] == 'queue-consumer-a0-a5' and spec['flags'] == manifest['code_profiles']['queue-consumer-a0-a5'], 'spec profile')
    mod = types.ModuleType('elf32'); exec(compile(raw['elf32.py'], 'elf32.py', 'exec'), mod.__dict__)
    ELF = mod.ELF
    root = Path(os.environ['TSL9_NDK_BIN']).resolve()
    clang, lld = root / 'clang.exe', root / 'ld.lld.exe'
    header = root.parent / 'lib/clang/18/include/stdint.h'
    hdr = checked(header, TOOLS['stdint.h'])
    out = []
    with tempfile.TemporaryDirectory(prefix='f030-bd46-') as temp:
        d = Path(temp); inc = d / 'include'; inc.mkdir(); (inc / 'stdint.h').write_bytes(hdr)
        for mode in ('c', 'cpp'):
            for label, source in [('caller', 'record_helpers.c'), ('provider', 'record_continuations.c')]:
                source_path = d / (label + '.c'); source_path.write_bytes(raw[source])
                flags = manifest['code_profiles']['queue-consumer-a0-a5'][mode]
                p = tool(clang, ['--no-default-config', *flags, '-nostdinc', '-isystem', inc, '-H', '-c', source_path, '-o', d / (label+'.o')], d)
                lines = p.stderr.decode('utf8', 'replace').splitlines()
                need(len(lines) == 1 and lines[0].startswith('. ') and Path(lines[0][2:]).resolve() == (inc/'stdint.h').resolve(), 'include trace')
                checked(inc/'stdint.h', TOOLS['stdint.h']); checked(header, TOOLS['stdint.h'])
            caller = ELF(d/'caller.o'); provider = ELF(d/'provider.o')
            owner = caller_relocation(caller); provider_definition(provider)
            # Modify the actual RELA entry of the actual compiled object.
            relsec = [s for s in caller.sections if s['type'] == 4 and s['info'] == sym(caller, CALLER)['index']]
            need(len(relsec) == 1 and relsec[0]['size'] == 12, 'caller relocation section')
            mutated = bytearray(caller.raw); pos = relsec[0]['offset'] + 4
            info = struct.unpack_from('<I', mutated, pos)[0]; struct.pack_into('<I', mutated, pos, (info & ~255) | 255)
            (d/'mutated.o').write_bytes(mutated)
            must_reject(lambda: caller_relocation(ELF(d/'mutated.o')), 'real ET_REL relocation mutation')
            # Mutate the actual caller symbol's st_value and its section flags separately.
            symtabs = [s for s in caller.sections if s['type'] == 2 and
                       any(x['name'] == CALLER for x in caller.symbol_tables[s['index']])]
            need(len(symtabs) == 1, 'caller symbol table')
            table = symtabs[0]
            symbol_index = next(i for i, x in enumerate(caller.symbol_tables[table['index']]) if x['name'] == CALLER)
            for label, offset, value, expected in (
                ('symbol-value', table['offset'] + 16 * symbol_index + 4, 2, 'caller definition'),
                ('section-flags', struct.unpack_from('<I', caller.raw, 32)[0] + sym(caller, CALLER)['index'] * 40 + 8, 2, 'caller section'),
            ):
                changed_obj = bytearray(caller.raw)
                struct.pack_into('<I', changed_obj, offset, value)
                (d/'changed-caller.o').write_bytes(changed_obj)
                parsed_obj = ELF(d/'changed-caller.o')
                if label == 'symbol-value':
                    need(sym(parsed_obj, CALLER)['value'] == value, 'caller symbol mutation')
                else:
                    need(parsed_obj.sections[sym(parsed_obj, CALLER)['index']]['flags'] == value, 'caller section mutation')
                try:
                    caller_relocation(parsed_obj)
                except ValueError as exc:
                    need(str(exc) == expected, 'wrong rejection: ' + label)
                else:
                    raise ValueError('negative accepted: ' + label)
            # Change the actual relocation target from global to weak undefined.
            target_idx = info >> 8
            weak = bytearray(caller.raw)
            weak_offset = caller.sections[relsec[0]['link']]['offset'] + target_idx * 16 + 12
            need(weak[weak_offset] == 0x10, 'caller provider original metadata')
            weak[weak_offset] = 0x20
            (d/'weak-caller.o').write_bytes(weak)
            parsed_weak = ELF(d/'weak-caller.o')
            weak_refs = [r for r in parsed_weak.relocations if r['owner'] == owner]
            need(len(weak_refs) == 1 and weak_refs[0]['symbol']['info'] == 0x20, 'weak mutation')
            try:
                caller_relocation(parsed_weak)
            except ValueError as exc:
                need(str(exc) == 'caller provider symbol metadata', 'wrong rejection: weak provider')
            else:
                raise ValueError('negative accepted: weak provider')
            duplicate = bytearray(caller.raw)
            shoff_obj = struct.unpack_from('<I', duplicate, 32)[0]
            caller_section = caller.sections[sym(caller, CALLER)['index']]
            other_section = caller.byname['.comment']
            struct.pack_into('<I', duplicate, shoff_obj + other_section['index'] * 40, caller_section['name_offset'])
            (d/'duplicate-caller.o').write_bytes(duplicate)
            parsed_duplicate = ELF(d/'duplicate-caller.o')
            need(sum(s['name'] == owner for s in parsed_duplicate.sections) == 2, 'duplicate caller mutation')
            try:
                caller_relocation(parsed_duplicate)
            except ValueError as exc:
                need(str(exc) == 'duplicate caller section', 'wrong rejection: duplicate caller')
            else:
                raise ValueError('negative accepted: duplicate caller')
            ld = d/'selected.ld'; ld.write_text(script(), encoding='ascii')
            common = ['--gc-sections', '--no-relax', '--discard-all', '-T', ld, '-e', CALLER]
            missing = tool(lld, [*common, d/'caller.o', '-o', d/'missing.elf'], d, False)
            need(b'undefined symbol' in missing.stderr and PROVIDER.encode() in missing.stderr, 'missing provider diagnostic')
            tool(lld, [*common, d/'caller.o', d/'provider.o', '-o', d/'final.elf'], d)
            final = ELF(d/'final.elf'); rows = check_final(final, image)
            final_header = struct.unpack_from('<16sHHIIIIIHHHHHH', final.raw)
            # Mutations are parsed first; rejection must come from this verifier's
            # structural guard, not merely from the shared bounded parser.
            for label, offset, encoding, value, expected in (
                ('header-version', 20, '<I', 0, 'final ELF header version/size'),
                ('header-size', 40, '<H', 0, 'final ELF header version/size'),
                ('section-zero', final_header[6] + 8, '<I', 1, 'final ELF section zero'),
                ('section-names-type', final_header[6] + final_header[13] * 40 + 4, '<I', 1, 'final ELF section-name string table'),
                ('symbol-strings-type', final_header[6] + final.byname['.symtab']['link'] * 40 + 4, '<I', 1, 'final ELF symbol string table'),
            ):
                changed_structure = bytearray(final.raw)
                struct.pack_into(encoding, changed_structure, offset, value)
                (d/'changed-structure.elf').write_bytes(changed_structure)
                parsed_structure = ELF(d/'changed-structure.elf')
                need(struct.unpack_from(encoding, parsed_structure.raw, offset)[0] == value, 'structure mutation: ' + label)
                try:
                    check_final(parsed_structure, image)
                except ValueError as exc:
                    need(str(exc) == expected, 'wrong rejection: ' + label)
                else:
                    raise ValueError('negative accepted: ' + label)
            for entry in (0, 0xbd46):
                changed_entry = bytearray(final.raw)
                struct.pack_into('<I', changed_entry, 24, entry)
                (d/'wrong-entry.elf').write_bytes(changed_entry)
                parsed_entry = ELF(d/'wrong-entry.elf')
                need(struct.unpack_from('<I', parsed_entry.raw, 24)[0] == entry, 'entry mutation')
                try:
                    check_final(parsed_entry, image)
                except ValueError as exc:
                    need(str(exc) == 'final ELF entry', 'wrong rejection: entry')
                else:
                    raise ValueError('negative accepted: entry')
            dynamic = bytearray(final.raw)
            shoff = struct.unpack_from('<I', dynamic, 32)[0]
            struct.pack_into('<I', dynamic, shoff + final.byname['.comment']['index'] * 40 + 4, 6)
            (d/'dynamic.elf').write_bytes(dynamic)
            must_reject(lambda: check_final(ELF(d/'dynamic.elf'), image), 'real-final-SHT_DYNAMIC')
            wrong_section = bytearray(final.raw)
            struct.pack_into('<I', wrong_section, shoff + final.byname['.provider']['index'] * 40 + 12, 0xbd48)
            (d/'wrong-section.elf').write_bytes(wrong_section)
            try:
                check_final(ELF(d/'wrong-section.elf'), image)
            except ValueError as exc:
                need(str(exc) == 'section layout: .provider', 'wrong rejection: provider address')
            else:
                raise ValueError('negative accepted: provider section address')
            # Append actual ELF32 symbol records to the linked final ELF, then parse
            # them afresh. A substring of an existing string avoids duplicate names.
            extra_name = CALLER[1:]
            for label, name, info, index, error in (
                ('empty-ABS', '', 0x10, 0xfff1, 'non-file ABS symbol:'),
                ('named-ABS', extra_name, 0x10, 0xfff1, 'non-file ABS symbol:'),
                ('named-undefined', extra_name, 0x10, 0, 'named undefined symbol:'),
                ('global-FILE-ABS', extra_name, 0x14, 0xfff1, 'non-file ABS symbol:'),
                ('FILE-ABS', extra_name, 4, 0xfff1, None),
            ):
                mutated_final_symbol(final, d/'symbol.elf', name, info, index)
                changed = ELF(d/'symbol.elf')
                need(len(changed.symbols) == len(final.symbols) + 1 and
                     sum(s['name'] == name and s['info'] == info and s['index'] == index for s in changed.symbols) == 1,
                     'final symbol mutation: ' + label)
                if error is None:
                    need(check_final(changed, image) == rows, 'FILE ABS positive')
                else:
                    try:
                        check_final(changed, image)
                    except ValueError as exc:
                        need(str(exc).startswith(error), 'wrong rejection: ' + label)
                    else:
                        raise ValueError('negative accepted: ' + label)
            # Keep byte comparison satisfied while changing the actual JAL target.
            changed_jal = bytearray(final.raw)
            caller_offset = final.byname['.caller']['offset'] + 6
            changed_jal[caller_offset] ^= 0x20
            (d/'changed-jal.elf').write_bytes(changed_jal)
            parsed_jal = ELF(d/'changed-jal.elf')
            changed_image = bytearray(image); changed_image[0xf036 - 0x8000] ^= 0x20
            need(parsed_jal.data(parsed_jal.byname['.caller']) == changed_image[0xf030-0x8000:0xf038-0x8000], 'JAL mutation')
            try:
                check_final(parsed_jal, changed_image)
            except ValueError as exc:
                need(str(exc) == 'resolved JAL target', 'wrong rejection: JAL')
            else:
                raise ValueError('negative accepted: JAL')
            hdr = struct.unpack_from('<16sHHIIIIIHHHHHH', final.raw)
            need(hdr[10] > 0, 'no program header for mutation')
            changed_ph = bytearray(final.raw); struct.pack_into('<I', changed_ph, hdr[5], 1)
            (d/'load.elf').write_bytes(changed_ph)
            parsed_ph = ELF(d/'load.elf')
            need(struct.unpack_from('<I', parsed_ph.raw, hdr[5])[0] == 1, 'PT_LOAD mutation')
            try:
                check_final(parsed_ph, image)
            except ValueError as exc:
                need(str(exc) == 'PT_LOAD', 'wrong rejection: PT_LOAD')
            else:
                raise ValueError('negative accepted: PT_LOAD')
            corrupt = bytearray(image); corrupt[0x7030] ^= 1
            must_reject(lambda: check_final(final, corrupt), 'byte')
            ld.write_text(script(0xbd48), encoding='ascii')
            tool(lld, [*common, d/'caller.o', d/'provider.o', '-o', d/'wrong.elf'], d)
            must_reject(lambda: check_final(ELF(d/'wrong.elf'), image), 'address')
            out.append({'mode': mode, 'sections': rows, 'caller_relocation': 'R_RISCV_JAL +4 -> '+PROVIDER,
                        'final_sections': [{'name': s['name'], 'type': s['type'], 'flags': s['flags'], 'address': s['address'], 'size': s['size']} for s in final.sections],
                        'negatives': ['missing-provider nonzero', 'wrong-address', 'BIN-byte', 'real-ET_REL-relocation',
                                      'real-final-empty-ABS', 'real-final-named-ABS', 'real-final-named-undefined', 'real-final-SHT_DYNAMIC',
                                      'real-final-provider-section-address', 'real-final-entry-zero', 'real-final-entry-provider',
                                      'real-caller-symbol-value', 'real-caller-section-flags', 'real-final-global-FILE-ABS',
                                      'real-final-jal-target', 'real-final-PT_LOAD', 'real-caller-duplicate-section',
                                      'real-caller-weak-provider', 'real-final-header-version', 'real-final-header-size',
                                      'real-final-section-zero', 'real-final-section-names-type', 'real-final-symbol-strings-type'],
                        'positives': ['real-final-FILE-ABS']})
    return out


def main():
    if sys.argv[1:]:
        print('FAIL: no arguments supported', file=sys.stderr)
        return 1
    try:
        result = run()
        print(json.dumps({'passed': True, 'extra_clang_flags': ['--no-default-config', '-nostdinc', '-isystem', '<temporary include>', '-H'], 'modes': result}, indent=2))
        return 0
    except Exception as exc:
        # Do not print subprocess arguments, temp paths, or configured tool paths.
        print('FAIL: ' + (str(exc) if isinstance(exc, ValueError) else type(exc).__name__), file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
