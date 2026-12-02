#!/usr/bin/env python3
"""Offline, temporary ET_REL comparison; never link or execute the output."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import types

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
SOURCE = 'src/native/receive/record_helpers.c'
ORIGIN = 'experiments/tsl9-record-helpers/src/record_helpers.v1.c'
MANIFEST = ROOT / 'src/source-manifest.json'
PARSER = ROOT / 'analysis/v4160-irq-native-2026-10-21/compiler-review/elf32.py'
FLAGS_SCRIPT = ROOT / 'scripts/verify-curated-source.py'
RELA_GUARD = ROOT / 'experiments/v4160-b0b0-rela-order-guard/guard.py'
RELA_GUARD_SHA = 'b21ed6d1909b2cd5b51642fdf3449f5b9ae59a20891ac1f8c28f08eb080045d8'
SOURCE_SHA = 'deebd11bf4d9f852eade96fb581004ae2edbbbc14e3fbd11c5811bcd64e9e2f6'
PARSER_SHA = '00a231e3bbd881a9961c12fefd15565364cd813250a46a7b20851a6b9f3a2141'
FLAGS_SHA = '1b07fcc89584794389b87c1721e9669285cd5948f9cfbe8be979cf071e7b3832'
CLANG_SHA = '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6'
NAME = 'tsl9_record_dispatch_provider_b0b0'
SECTION = '.text.' + NAME
BLOCK = b'''REGION void tsl9_record_dispatch_provider_b0b0(void)
{
    REGS;
    PORT(".option push\\n.option norvc\\nauipc a5, 0x20001\\n.option pop\\n");
    *(volatile uint8_t *)(uintptr_t)(a5 + UINT32_C(0xfffffe3b)) = (uint8_t)a0; LIVE;
    PORT(".option push\\n.option rvc\\nret\\n.option pop\\n");
    __builtin_unreachable();
}
'''


def need(condition, message):
    if not condition:
        raise ValueError(message)


def checked(data, digest, label):
    need(hashlib.sha256(data).hexdigest() == digest, label + ' SHA-256 mismatch')
    return data


def split(source):
    need(source.count(BLOCK) == 1, 'expected exactly one complete B0B0 function')
    need(source.count(b'REGION void ' + NAME.encode() + b'(void)') == 1,
         'ambiguous B0B0 declaration')
    return source.replace(BLOCK, b'', 1)


def manifest_check(manifest, source, origin):
    need(manifest.get('schema') == 'TSL9-curated-source-v1', 'manifest schema')
    items = [x for x in manifest['files'] if x.get('destination') == SOURCE]
    units = [x for x in manifest['native_units'] if x.get('name') == 'record-helpers']
    need(len(items) == len(units) == 1, 'unique manifest entries')
    item, unit = items[0], units[0]
    need(item.get('origin') == ORIGIN and item.get('sha256') == SOURCE_SHA
         and item.get('origin_sha256') == SOURCE_SHA and item.get('replacements') == [], 'manifest file identity')
    need(unit.get('origin_unit') == ORIGIN and unit.get('curated_unit') == SOURCE
         and unit.get('origin_unit_sha256') == SOURCE_SHA
         and unit.get('profile') == 'queue-consumer-a0-a5', 'manifest unit identity')
    checked(source, SOURCE_SHA, 'curated unit')
    checked(origin, SOURCE_SHA, 'origin unit')
    need(source == origin, 'origin and curated bytes differ')
    return unit


def load_pinned(path, digest, name):
    # Execute only bytes just hashed, not a second file read or cached .pyc.
    data = checked(path.read_bytes(), digest, name)
    module = types.ModuleType(name)
    module.__file__ = str(path)
    exec(compile(data, str(path), 'exec'), module.__dict__)
    return module


def mapping_kind(symbol):
    match = re.fullmatch(r'\$([xd])\.[0-9]+', symbol['name'])
    if match and symbol['info'] == 0 and symbol['size'] == 0:
        return match.group(1)
    return None


def facts(elf, expected_names, target_present):
    need(elf.kind == 1 and elf.flags == 1, 'expected RV32 RVC ET_REL')
    need(all(s['name'] for s in elf.sections if s['index'] != 0), 'unnamed non-null section')
    named = [s['name'] for s in elf.sections if s['name']]
    need(len(named) == len(set(named)), 'ambiguous section names')
    guard = load_pinned(RELA_GUARD, RELA_GUARD_SHA, 'pinned_rela_guard')
    guard.check_owners(elf)
    sections = {s['name']: s for s in elf.sections}
    need((SECTION in sections) == target_present, 'target section presence')
    target_index = sections[SECTION]['index'] if target_present else None
    functions = [s for s in elf.symbols if s['info'] & 15 == 2 and s['index'] not in (0, 0xfff1)]
    names = [s['name'] for s in functions]
    need(len(names) == len(set(names)) and set(names) == expected_names, 'function symbol inventory')
    need(all(s['info'] >> 4 == 1 and s['other'] == 0 and s['size'] > 0 for s in functions), 'function binding/visibility/size')
    if target_present:
        target = next(s for s in functions if s['name'] == NAME)
        section = sections[SECTION]
        need(target['index'] == target_index and target['value'] == 0
             and target['size'] == section['size'] and section['type'] == 1
             and section['flags'] == 6 and section['alignment'] == 2, 'isolated target section')
    retained = {}
    for s in elf.sections:
        if s['flags'] & 2 and s['name'] != SECTION:
            need(s['name'] and s['type'] in (1, 8), 'unexpected allocated section')
            retained[s['name']] = (s['type'], s['flags'], s['alignment'], s['size'],
                                    None if s['type'] == 8 else elf.data(s))
    need(retained, 'no retained allocated sections')
    funcs = {}
    for s in functions:
        if s['name'] != NAME:
            need(0 < s['index'] < len(elf.sections), 'invalid function owner')
            funcs[s['name']] = (s['info'], s['other'], s['value'], s['size'],
                                elf.sections[s['index']]['name'], elf.function_bytes(s))
    relocations, target_relocs = guard.relocation_facts(elf, SECTION, target_index, NAME, mapping_kind)
    # Only unreferenced, well-formed mapping labels lose their numeric suffix.
    # Other named local symbols stay raw; section/file symbols are bookkeeping.
    locals_ = []
    globals_ = []
    for s in elf.symbols:
        index = s['index']
        if index == target_index and target_present:
            need(s is target or (s['info'] >> 4 == 0 and s['info'] & 15 in (0, 3)
                                 and s['name'] != NAME), 'unexpected target section symbol or alias')
            continue
        if s['name'] == NAME:
            raise ValueError('residual target symbol')
        owner = elf.sections[index]['name'] if 0 < index < len(elf.sections) else index
        entry = (s['name'], s['value'], s['size'], s['info'], s['other'], owner)
        if s['info'] >> 4:
            globals_.append(entry)
        elif s['name'] and s['info'] & 15 not in (3, 4):
            kind = mapping_kind(s)
            if kind is None:
                locals_.append(('raw', *entry))
            else:
                need(0 < index < len(elf.sections), 'invalid mapping symbol owner')
                size = elf.sections[index]['size']
                need(size > 0 and 0 <= s['value'] <= size, 'invalid mapping symbol value')
                locals_.append(('mapping', kind, owner, s['value'], s['info'], s['other']))
    # Preserve the parser's complete retained RELA order, including duplicates
    # and each record's paired symbol metadata; even cross-site moves matter.
    return (funcs, retained, relocations, sorted(locals_), sorted(globals_)), target_relocs


def compare(original, split_object, original_names):
    need(NAME in original_names, 'missing source target name')
    left, removed_relocs = facts(original, original_names, True)
    right, _ = facts(split_object, original_names - {NAME}, False)
    need(left == right, 'retained functions, allocated sections, RELA or raw symbols differ')
    return removed_relocs


def run(clang):
    need(clang.is_absolute() and clang.is_file(), 'clang must be an absolute file path')
    checked(clang.read_bytes(), CLANG_SHA, 'clang')
    source = (ROOT / SOURCE).read_bytes()
    origin = (ROOT / ORIGIN).read_bytes()
    unit = manifest_check(json.loads(MANIFEST.read_bytes()), source, origin)
    result = split(source)
    names = re.findall(rb'^REGION void (\w+)\(void\)$', source, re.MULTILINE)
    need(len(names) == len(set(names)) and NAME.encode() in names, 'source REGION inventory')
    names = {n.decode('ascii') for n in names}
    flags = load_pinned(FLAGS_SCRIPT, FLAGS_SHA, 'pinned_curated_flags').flags
    reader = load_pinned(PARSER, PARSER_SHA, 'pinned_elf_reader').ELF
    with tempfile.TemporaryDirectory(prefix='b0b0-split-') as tmp:
        root = Path(tmp)
        env = {key: os.environ[key] for key in ('SYSTEMROOT', 'WINDIR', 'PATH') if key in os.environ}
        env.update(TEMP=tmp, TMP=tmp, TMPDIR=tmp)
        all_names = []
        for mode in ('c', 'cpp'):
            pair = []
            for variant, content in (('original', source), ('split', result)):
                folder = root / mode / variant
                folder.mkdir(parents=True)
                src, obj = folder / 'record_helpers.c', folder / 'unit.o'
                src.write_bytes(content)
                need(src.read_bytes() == content, 'temporary copy mismatch')
                checked(clang.read_bytes(), CLANG_SHA, 'clang immediately before compile')
                cmd = [str(clang), *flags(unit, mode), '-c', str(src), '-o', str(obj)]
                proc = subprocess.run(cmd, cwd=folder, env=env, stdout=subprocess.PIPE,
                                      stderr=subprocess.PIPE, timeout=120, check=False)
                need(proc.returncode == 0 and obj.is_file(), 'compiler failed: ' + proc.stderr.decode('utf-8', 'replace'))
                checked(clang.read_bytes(), CLANG_SHA, 'clang immediately after compile')
                pair.append(reader(obj))
            removed = compare(pair[0], pair[1], names)
            all_names.append({s['name'] for s in pair[0].symbols if s['info'] & 15 == 2 and s['index'] not in (0, 0xfff1)})
            print(mode + ': retained facts match; removed-section RELA: ' + repr(removed))
        need(all_names[0] == all_names[1], 'C/C++ function symbol inventories differ')
    print('ET_REL facts only; no link, execution, loader simulation, ABI or integration equivalence')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--clang', required=True, type=Path, help='absolute path to pinned clang executable')
    args = parser.parse_args()
    try:
        run(args.clang)
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired) as error:
        print('FAIL: ' + str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
