#!/usr/bin/env python3
"""Offline link witness; no target execution."""
import argparse
import contextlib
import io
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import types

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
SOURCE = 'src/native/startup/reset_data.c'
ORIGIN = 'experiments/tsl9-runtime-reset-clock/src/reset_data.c'
DATA_SHA = '02aad93670679ef0c8c472dc998e3d41963ba33d280a5ec6baa336a3173ed1ec'
LEAF_SHA = '290336e8361500a563b725efed97714de0b293587fb79a3a2a762f2cc214d1ba'
BIN_SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
CLANG_SHA = '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6'
LLD_SHA = 'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f'
STDINT_SHA = '7ce5540d5fb6e8da9760928e76cbdd5ebef329d701ad598d30d8e6f9d5d78b34'
PARSER_SHA = '00a231e3bbd881a9961c12fefd15565364cd813250a46a7b20851a6b9f3a2141'
CARRIER = 'tsl9_runtime_reset_ram'
RAMSEC = '.bss.tsl9_reset_ram'
LEAF_FLAGS = ['--target=riscv32-unknown-elf', '-march=rv32imac_zicsr', '-mabi=ilp32', '-mno-relax', '-mcmodel=medany', '-fno-pic', '-ffreestanding', '-fno-stack-protector', '-Oz', '-std=c11'] + ['-ffixed-x%d' % n for n in range(11, 15)]


def need(ok, message):
    if not ok:
        raise ValueError(message)


def pin(path, digest, size=None):
    data = path.read_bytes()
    need((size is None or len(data) == size) and hashlib.sha256(data).hexdigest() == digest, 'identity: ' + str(path))
    return data


def one(items, message):
    need(len(items) == 1, message)
    return items[0]


def inputs():
    a = json.loads(pin(ROOT / 'src/source-manifest.json', '30e7076ed9fa896f5745024ab6fa0a9f016124a2dd11ae12fe566e2107f06479'))
    b = json.loads(pin(ROOT / 'src/source-build-manifest.json', '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739'))
    need(a['schema'] == 'TSL9-curated-source-v1' and b['schema'] == 'tsl9-source-build-v1', 'manifest schema')
    f = one([x for x in a['files'] if x.get('destination') == SOURCE], 'source file entry')
    need(f == dict(origin=ORIGIN, destination=SOURCE, replacements=[], origin_sha256=DATA_SHA, sha256=DATA_SHA), 'source manifest identity')
    u = one([x for x in a['native_units'] if x.get('curated_unit') == SOURCE], 'source unit entry')
    need((u['name'], u['profile'], u['origin_unit'], u['origin_unit_sha256']) == ('startup-data', 'runtime-reset', ORIGIN, DATA_SHA), 'source unit identity')
    f = one([x for x in b['files'] if x.get('destination') == SOURCE], 'build file entry')
    need(f == {'destination': SOURCE, 'sha256': DATA_SHA}, 'build file identity')
    u = one([x for x in b['native_units'] if x.get('curated_unit') == SOURCE], 'build unit entry')
    need(u == {'curated_unit': SOURCE, 'name': 'startup-data', 'profile': 'runtime-reset'}, 'build unit identity')
    data = pin(ROOT / SOURCE, DATA_SHA)
    need(data == pin(ROOT / ORIGIN, DATA_SHA), 'origin differs')
    leaf = pin(ROOT / 'experiments/v4160-b0b0-symbolic-c/leaf.c', LEAF_SHA)
    image = pin(ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin', BIN_SHA, 76800)
    expected = image[0x30b0:0x30ba]
    need(expected == bytes.fromhex('97170020a38da7e28280'), 'BIN window')
    parser_bytes = pin(ROOT / 'analysis/v4160-irq-native-2026-10-21/compiler-review/elf32.py', PARSER_SHA)
    mod = types.ModuleType('pinned_elf32')
    exec(compile(parser_bytes, 'pinned_elf32', 'exec'), mod.__dict__)
    return data, leaf, expected, b['code_profiles']['runtime-reset'], mod.ELF


def invoke(tool, sha, args, cwd, env, success=True):
    need(tool.is_absolute() and tool.is_file(), 'absolute tool required')
    pin(tool, sha)
    result = subprocess.run([str(tool), *map(str, args)], cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120, check=False)
    pin(tool, sha)
    if success:
        need(result.returncode == 0, 'tool failure: ' + result.stderr.decode('utf-8', 'replace'))
    else:
        need(result.returncode != 0, 'unexpected tool success')
    return result


def elf_header(e, kind):
    need(len(e.raw) >= 52 and e.kind == kind and e.flags == 1, 'ELF identity')
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', e.raw)
    need(h[3] == 1 and h[4] == (0xb0b0 if kind == 2 else 0) and h[8] == 52 and h[11] == 40, 'ELF header')
    need(len({s['name'] for s in e.sections}) == len(e.sections), 'duplicate sections')
    need(h[10] == 0 or (h[9] == 32 and h[5] + h[9]*h[10] <= len(e.raw)), 'program headers bounds')
    need(all(struct.unpack_from('<I', e.raw, h[5] + i*32)[0] != 1 for i in range(h[10])), 'PT_LOAD forbidden')


def sym(e, name):
    return one([s for s in e.symbols if s['name'] == name], 'symbol: ' + name)


def carrier(e, extracted=False):
    elf_header(e, 1)
    s = sym(e, CARRIER)
    need(0 < s['index'] < len(e.sections), 'carrier section index')
    sec = e.sections[s['index']]
    need((s['info'], s['other'], s['value'], s['size']) == (0x11, 0, 0, 8790*4), 'carrier symbol metadata')
    need((sec['name'], sec['type'], sec['flags'], sec['size'], sec['alignment']) == (RAMSEC, 8, 3, 8790*4, 4), 'carrier section metadata')
    if extracted:
        need([s['name'] for s in e.sections if s['flags'] & 2 and s['size']] == [RAMSEC], 'GC carrier extraction')
    return sec


def initializer(e):
    s = sym(e, 'tsl9_runtime_reset_initializer')
    need(0 < s['index'] < len(e.sections), 'initializer index')
    sec = e.sections[s['index']]
    need((s['info'], s['other'], s['value'], s['size']) == (0x11, 0, 0, 128), 'initializer symbol')
    need((sec['name'], sec['type'], sec['flags'], sec['size'], sec['alignment']) == ('.rodata.tsl9_reset_initializer', 1, 2, 128, 4), 'initializer section')
    values = (2, 0x4000c, 1, 0x1ab38, 2, 0x40012, 1, 0x1ab42,
              2, 0x1ab44, 2, 0x20004088, 2, 0x40018, 3, 0x20004080,
              0, 0, 0x04030201, 0x09080706, 0x10000, 0x2000c29c, 0x2000c30c, 0x2000c40c,
              0x2000c494, 0x2000c594, 0x2000c694, 0x05b8d800, 0x018900a9, 0x68c, 0x037a03ea, 0x3a1)
    need(e.data(sec) == struct.pack('<32I', *values), 'initializer bytes')
    need(not [r for r in e.relocations if r['owner'] == sec['name']], 'initializer relocations')


def leaf_relocations(e, section_anchor=False):
    elf_header(e, 1)
    dest = sym(e, 'destination')
    need((dest['index'], dest['value'], dest['size'], dest['info'], dest['other']) == (0, 0, 0, 0x10, 0), 'undefined destination')
    target = sym(e, 'candidate')
    need(0 < target['index'] < len(e.sections), 'candidate section index')
    sec = e.sections[target['index']]
    need((target['info'], target['other'], target['value'], target['size']) == (0x12, 0, 0, 10), 'candidate symbol')
    need((sec['name'], sec['type'], sec['flags'], sec['address'], sec['size'], sec['alignment']) == ('.text', 1, 6, 0, 10, 2), 'candidate section metadata')
    need(sec['link'] == 0 and sec['info'] == 0 and sec['entry_size'] == 0, 'candidate section extra metadata')
    r = [r for r in e.relocations if r['owner'] == sec['name']]
    need(len(e.relocations) == len(r) == 2, 'complete leaf relocations')
    relsec = one([s for s in e.sections if s['type'] in (4, 9)], 'single relocation section')
    need((relsec['type'], relsec['info'], relsec['size'], relsec['entry_size'], relsec['flags'], relsec['alignment']) == (4, sec['index'], 24, 12, 0x40, 4), 'leaf relocation section metadata')
    hi = one([x for x in r if x['type'] == 23], 'HI relocation')
    lo = one([x for x in r if x['type'] == 25], 'LO relocation')
    need(len(r) == 2 and (hi['offset'], hi['addend'], hi['symbol']) == (0, 0, dest), 'HI metadata')
    a = lo['symbol']
    need((lo['offset'], lo['addend']) == (4, 0) and a['index'] == target['index'] and a['value'] == 0 and a['size'] == 0 and a['other'] == 0 and a['info'] in (0, 3), 'LO anchor metadata')
    if section_anchor:
        need(a['info'] == 3 and a['name'] == '', 'LO must reference section symbol')
    else:
        need(a['info'] == 0 and a['name'] == '.Lpcrel_hi0', 'LO must reference original HI anchor')


def convert_anchor(e):
    # Produce an explicit equivalent section-symbol fixture, without changing input files.
    leaf_relocations(e)
    table = one([s for s in e.sections if s['type'] == 2], 'single symtab')
    entries = e.symbol_tables[table['index']]
    index = one([i for i, s in enumerate(entries) if s['name'] == '.Lpcrel_hi0'], 'unique HI anchor')
    raw = bytearray(e.raw)
    pos = table['offset'] + index * 16
    struct.pack_into('<I', raw, pos, 0)
    raw[pos + 12] = 3  # STB_LOCAL | STT_SECTION; owner and value stay intact.
    return raw


def symbol_position(e, name):
    table = one([s for s in e.sections if s['type'] == 2], 'single symtab')
    i = one([i for i, s in enumerate(e.symbol_tables[table['index']]) if s['name'] == name], 'symbol position')
    return table['offset'] + 16*i


def leaf_mutations(ELF, directory):
    e = ELF(directory/'leaf.o')
    target = e.sections[sym(e, 'candidate')['index']]
    shoff = struct.unpack_from('<I', e.raw, 32)[0]
    rel = one([s for s in e.sections if s['type'] == 4], 'relocation section')
    # Distinct raw mutations, including moving all relocations away from candidate.
    changes = [(symbol_position(e, 'candidate') + 14, '<H', 0xffff, 'candidate section index'),
               (shoff + target['index']*40 + 4, '<I', 8, 'candidate section metadata'),
               (shoff + target['index']*40 + 20, '<I', 9, 'candidate section metadata'),
               (shoff + target['index']*40 + 8, '<I', 3, 'candidate section metadata'),
               (shoff + rel['index']*40 + 28, '<I', 0, 'complete leaf relocations'),
               (rel['offset'] + 4, '<I', (struct.unpack_from('<I', e.raw, rel['offset']+4)[0] & ~255) | 22, 'HI relocation')]
    for pos, fmt, value, reason in changes:
        raw = bytearray(e.raw)
        struct.pack_into(fmt, raw, pos, value)
        path = directory/'leaf-mutation.o'
        path.write_bytes(raw)
        try:
            leaf_relocations(ELF(path))
        except ValueError as exc:
            need(str(exc) == reason, 'leaf mutation rejected for unrelated reason: ' + str(exc))
        else:
            raise ValueError('leaf mutation accepted: ' + reason)
    # Turn an unrelated raw section into a second valid RELA section.
    other = one([s for s in e.sections if s['name'] == '.comment'], 'comment section')
    raw = bytearray(e.raw)
    src = shoff + rel['index']*40
    dst = shoff + other['index']*40
    raw[dst+4:dst+40] = raw[src+4:src+40]
    struct.pack_into('<I', raw, dst+28, other['index'])
    path = directory/'extra-relocation.o'
    path.write_bytes(raw)
    try:
        leaf_relocations(ELF(path))
    except ValueError as exc:
        need(str(exc) == 'complete leaf relocations', 'extra relocation rejected for unrelated reason: ' + str(exc))
    else:
        raise ValueError('extra relocation accepted')


def destination_mutations(ELF, directory, expected):
    e = ELF(directory/'final.elf')
    ram = one([s for s in e.sections if s['name'] == '.ram'], 'ram')
    pos = symbol_position(e, 'destination') + 4
    for offset in (0, ram['size']-1, ram['size'], -1):
        raw = bytearray(e.raw)
        struct.pack_into('<I', raw, pos, ram['address'] + offset)
        path = directory/'boundary.elf'
        path.write_bytes(raw)
        if 0 <= offset < ram['size']:
            final(ELF(path), expected, offset)
        else:
            try:
                final(ELF(path), expected, offset)
            except ValueError as exc:
                need(str(exc) == 'destination outside RAM section', 'boundary rejected for unrelated reason')
            else:
                raise ValueError('out-of-range destination accepted')


def destination_range(ram, destination):
    need(ram['address'] <= destination < ram['address'] + ram['size'], 'destination outside RAM section')


def final(e, expected, offset=0x7eeb, section_anchor=True):
    elf_header(e, 2)
    text = one([s for s in e.sections if s['name'] == '.text'], 'final text')
    ram = one([s for s in e.sections if s['name'] == '.ram'], 'final ram')
    need({s['name'] for s in e.sections if s['flags'] & 2 and s['size']} == {'.text', '.ram'}, 'unexpected allocated section')
    need((text['type'], text['flags'], text['address'], text['size']) == (1, 6, 0xb0b0, 10), 'text metadata')
    need(e.data(text) == expected, 'exact BIN mismatch')
    need((ram['type'], ram['flags'], ram['address'], ram['size']) == (8, 3, 0x20004000, 8790*4), 'RAM metadata')
    s = sym(e, CARRIER)
    need((s['index'], s['info'], s['other'], s['value'], s['size']) == (ram['index'], 0x11, 0, 0x20004000, 8790*4), 'final carrier')
    d = sym(e, 'destination')
    destination_range(ram, d['value'])
    need((d['index'], d['value'], d['size'], d['info'], d['other']) == (ram['index'], 0x20004000 + offset, 0, 0x10, 0), 'destination must be section-relative')
    c = sym(e, 'candidate')
    need((c['index'], c['value'], c['size'], c['info'], c['other']) == (text['index'], 0xb0b0, 10, 0x12, 0), 'final candidate')
    need(not [s for s in e.symbols if s['index'] == 0 and s['name']], 'undefined final symbol')
    rels = [r for r in e.relocations if r['owner'] == '.text']
    hi = one([r for r in rels if r['type'] == 23], 'final HI')
    lo = one([r for r in rels if r['type'] == 25], 'final LO')
    anchor = lo['symbol']
    need(len(e.relocations) == len(rels) == 2 and (hi['offset'], hi['addend'], hi['symbol']) == (0xb0b0, 0, d), 'final HI metadata')
    anchor_kind = (3, '') if section_anchor else (0, '.Lpcrel_hi0')
    need((lo['offset'], lo['addend'], anchor['index'], anchor['value'], anchor['size'], anchor['info'], anchor['other'], anchor['name']) == (0xb0b4, 0, text['index'], 0xb0b0, 0, *anchor_kind[:1], 0, anchor_kind[1]), 'final LO anchor metadata')


def script(offset=0x7eeb, alias='tsl9_runtime_reset_ram'):
    return ('PHDRS { empty PT_NULL; }\nSECTIONS { .text 0xb0b0 : { *(.text .text.*) } :NONE '
            '.ram 0x20004000 (NOLOAD) : { *(.bss.tsl9_reset_ram) destination = ' + alias + ' + ' + hex(offset) + '; } :NONE }\n')


def run(clang, lld):
    data, leaf, expected, profiles, ELF = inputs()
    for t, sha in ((clang, CLANG_SHA), (lld, LLD_SHA)):
        need(t.is_absolute() and t.is_file(), 'absolute tool required')
        pin(t, sha)
    with tempfile.TemporaryDirectory(prefix='.work-', dir=HERE) as tmp:
        root = Path(tmp)
        resource = clang.parent.parent / 'lib' / 'clang' / '18' / 'include' / 'stdint.h'
        header = pin(resource, STDINT_SHA)
        include = root / 'include'
        include.mkdir()
        (include / 'stdint.h').write_bytes(header)
        env = {k: os.environ[k] for k in ('SYSTEMROOT', 'WINDIR', 'PATH') if k in os.environ}
        env.update(TEMP=tmp, TMP=tmp, TMPDIR=tmp)
        for mode in ('c', 'cpp'):
            d = root / mode
            d.mkdir()
            (d/'data.c').write_bytes(data); (d/'leaf.c').write_bytes(leaf)
            include_flags = ['-nostdinc', '-isystem', include, '-H']
            for flags, name in ((LEAF_FLAGS, 'leaf'), (profiles[mode], 'data')):
                result = invoke(clang, CLANG_SHA, [*flags, *include_flags, '-c', d/(name+'.c'), '-o', d/(name+'.o')], d, env)
                trace = result.stderr.decode('utf-8', 'replace').splitlines()
                need(len(trace) == 1 and trace[0].startswith('. ') and Path(trace[0][2:]).resolve() == (include/'stdint.h').resolve(), 'unexpected include trace: ' + repr(trace))
                pin(include/'stdint.h', STDINT_SHA)
            leaf_relocations(ELF(d/'leaf.o'))
            data_elf = ELF(d/'data.o')
            carrier(data_elf)
            initializer(data_elf)
            initsec = data_elf.sections[sym(data_elf, 'tsl9_runtime_reset_initializer')['index']]
            raw = bytearray(data_elf.raw)
            raw[initsec['offset']] ^= 1
            (d/'initializer-mutation.o').write_bytes(raw)
            try:
                initializer(ELF(d/'initializer-mutation.o'))
            except ValueError as exc:
                need(str(exc) == 'initializer bytes', 'initializer mutation rejected for unrelated reason')
            else:
                raise ValueError('initializer mutation accepted')
            leaf_mutations(ELF, d)
            invoke(lld, LLD_SHA, ['-r', '--gc-sections', '--no-relax', '-u', CARRIER, d/'data.o', '-o', d/'carrier.o'], d, env)
            carrier(ELF(d/'carrier.o'), extracted=True)
            invoke(lld, LLD_SHA, ['-r', '-x', '--no-relax', d/'leaf.o', d/'carrier.o', '-o', d/'joined.o'], d, env)
            joined = ELF(d/'joined.o')
            (d/'section-anchor.o').write_bytes(convert_anchor(joined))
            leaf_relocations(ELF(d/'section-anchor.o'), section_anchor=True)
            (d/'link.ld').write_text(script(), encoding='ascii')
            # Preserve and actually attempt the unmodified named-anchor form as well.
            invoke(lld, LLD_SHA, ['--emit-relocs', '--no-relax', '-T', d/'link.ld', '-e', 'candidate', d/'joined.o', '-o', d/'original.elf'], d, env)
            final(ELF(d/'original.elf'), expected, section_anchor=False)
            invoke(lld, LLD_SHA, ['--emit-relocs', '--no-relax', '-T', d/'link.ld', '-e', 'candidate', d/'section-anchor.o', '-o', d/'final.elf'], d, env)
            final(ELF(d/'final.elf'), expected)
            destination_mutations(ELF, d, expected)
            # Each negative exercises a separate, real link/check path.
            (d/'wrong.ld').write_text(script(0x7eec), encoding='ascii')
            invoke(lld, LLD_SHA, ['--emit-relocs', '--no-relax', '-T', d/'wrong.ld', '-e', 'candidate', d/'section-anchor.o', '-o', d/'wrong.elf'], d, env)
            try:
                final(ELF(d/'wrong.elf'), expected)
            except ValueError as exc:
                need(str(exc) == 'exact BIN mismatch', 'wrong offset rejected for unrelated reason')
            else:
                raise ValueError('wrong offset accepted')
            (d/'bad.ld').write_text(script(alias='missing_carrier'), encoding='ascii')
            bad = invoke(lld, LLD_SHA, ['--no-relax', '-T', d/'bad.ld', '-e', 'candidate', d/'joined.o', '-o', d/'bad.elf'], d, env, False)
            need(b'missing_carrier' in bad.stderr, 'bad alias diagnostic')
            missing = invoke(lld, LLD_SHA, ['--no-relax', '-T', d/'link.ld', '-e', 'candidate', d/'leaf.o', '-o', d/'missing.elf'], d, env, False)
            need(CARRIER.encode() in missing.stderr, 'missing provider diagnostic')
            duplicate = invoke(lld, LLD_SHA, ['-r', d/'carrier.o', d/'carrier.o', '-o', d/'duplicate.o'], d, env, False)
            need(b'duplicate symbol' in duplicate.stderr and CARRIER.encode() in duplicate.stderr, 'duplicate provider diagnostic')
            e = ELF(d/'final.elf'); text = one([s for s in e.sections if s['name'] == '.text'], 'text')
            raw = bytearray(e.raw); raw[text['offset']] ^= 1
            (d/'mutated.elf').write_bytes(raw)
            try:
                final(ELF(d/'mutated.elf'), expected)
            except ValueError as exc:
                need(str(exc) == 'exact BIN mismatch', 'raw mutation rejected for unrelated reason')
            else:
                raise ValueError('raw ELF mutation accepted')
    return ['有限 C/C++ 編譯、連結與負例完成；TYPE25 section-symbol 為修改 fixture。',
            'INCOMPLETE_FAIL_CLOSED: 有限靜態連結不構成 formal ABI 或目標執行證據。']


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--clang', type=Path, required=True); p.add_argument('--lld', type=Path, required=True)
    args = p.parse_args(argv)
    try:
        # No intermediate stdout/stderr escapes on a late failure.
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            lines = run(args.clang, args.lld)
        print('\n'.join(lines))
        return 1
    except (OSError, ValueError, KeyError, IndexError, TypeError, struct.error, subprocess.SubprocessError) as exc:
        print('INCOMPLETE_FAIL_CLOSED: ' + str(exc), file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
