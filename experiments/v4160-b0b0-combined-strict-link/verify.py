#!/usr/bin/env python3
"""Offline selected-object strict-link diagnostic; never execute generated ELF."""
import argparse
from collections import Counter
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
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PARTIAL = ROOT / 'experiments/v4160-b0b0-partial-relink/verify.py'
PARTIAL_SHA = '06ab4325eedafdb07524d649e06fbe6a95297f2b78636b5f29b5502005f3f33f'
LAYOUT = ROOT / 'experiments/v4160-record-helper-layout-map/verify.py'
LAYOUT_SHA = '4099afa2be9ec699119c5e67a31bdd75b0cd6017642889c1848b778bb4183b5c'


def need(condition, message):
    if not condition:
        raise ValueError(message)


def load(path, digest, name):
    data = path.read_bytes()
    need(hashlib.sha256(data).hexdigest() == digest, name + ' SHA-256 mismatch')
    module = types.ModuleType(name)
    module.__file__ = str(path)
    exec(compile(data, str(path), 'exec'), module.__dict__)
    return module


def script_for(regions):
    lines = ['SECTIONS {']
    for r in regions:
        name = r['name']
        need(re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', name) is not None, 'unsafe section name')
        lines.append('  .text.%s 0x%x : { KEEP(*(.text.%s)) }' % (name, r['start'], name))
    return '\n'.join(lines + ['}', ''])


def check_object(elf, regions):
    need(elf.kind == 1 and elf.flags == 1, 'combined object must be RV32 RVC ET_REL')
    need(len(regions) == 68, 'expected 68 regions')
    byname = {r['name']: r for r in regions}
    need(len(byname) == len(regions), 'duplicate region name')
    ordered = sorted(regions, key=lambda r: r['start'])
    need(all(a['end'] <= b['start'] for a, b in zip(ordered, ordered[1:])), 'overlapping regions')
    secs = [s for s in elf.sections if s['flags'] & 2 and s['size']]
    need(len(secs) == 68 and len({s['name'] for s in secs}) == 68, 'allocated section inventory')
    need({s['name'] for s in secs} == {'.text.' + n for n in byname}, 'unexpected allocated section')
    for s in secs:
        r = byname[s['name'][6:]]
        align = s['alignment']
        need(type(align) is int and align > 0 and align & (align - 1) == 0 and r['start'] % align == 0,
             'invalid alignment: ' + s['name'])
        need(s['type'] == 1 and s['flags'] == 6 and s['size'] <= r['end'] - r['start'],
             'section type/flags/region bounds: ' + s['name'])
        syms = [x for x in elf.symbols if x['name'] == r['name']]
        need(len(syms) == 1, 'duplicate/missing region symbol: ' + r['name'])
        x = syms[0]
        need(x['index'] == s['index'] and x['value'] == 0 and x['size'] == s['size']
             and x['info'] == 0x12 and x['other'] == 0, 'region symbol shape: ' + r['name'])


def undefined_inventory(elf):
    symbols = [s for s in elf.symbols if s['index'] == 0 and s['name']]
    names = [s['name'] for s in symbols]
    need(len(names) == len(set(names)), 'duplicate named undefined symbols')
    counts = Counter({name: 0 for name in names})
    ids = {id(s) for s in elf.symbols}
    for rel in elf.relocations:
        sym = rel['symbol']
        need(id(sym) in ids, 'relocation symbol absent from symbol table')
        if sym['index'] == 0 and sym['name']:
            counts[sym['name']] += 1
    return counts


def reported_names(stderr):
    result = set()
    for line in stderr.splitlines():
        match = re.fullmatch(r'ld\.lld(?:\.exe)?: error: undefined symbol: (.+)', line)
        if match:
            result.add(match.group(1))
    return result


def analyze_stderr(stderr, inventory):
    """Check names and obvious formatting faults; reference-site completeness is unknown."""
    names = []
    need(stderr.endswith('\n'), 'truncated linker stderr')
    expecting_location = False
    references = 0
    for line in stderr.splitlines():
        match = re.fullmatch(r'ld\.lld(?:\.exe)?: error: undefined symbol: (.+)', line)
        if match:
            need(not expecting_location and (not names or references), 'truncated reference')
            names.append(match.group(1))
            references = 0
        elif names and line.startswith('>>> referenced by ') and not expecting_location:
            need(bool(line[len('>>> referenced by '):].strip()), 'empty reference source')
            expecting_location = True
        elif names and line.startswith('>>>               ') and expecting_location:
            need(bool(line[len('>>>               '):].strip()), 'empty reference location')
            expecting_location = False
            references += 1
        elif not line.strip() and not expecting_location:
            continue
        else:
            raise ValueError('extra or truncated linker diagnostic: ' + line)
    need(not expecting_location and (not names or references), 'truncated reference')
    need(names and len(names) == len(set(names)), 'missing or duplicate linker undefined diagnostics')
    need(set(names) == set(inventory), 'linker undefined names differ from object inventory')
    return names


def invoke(partial, path, digest, args, cwd, env, allow_failure=False):
    partial.tool(path, digest)
    try:
        result = subprocess.run([str(path), *map(str, args)], cwd=cwd, env=env,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120, check=False)
    finally:
        partial.tool(path, digest)
    if not allow_failure:
        need(result.returncode == 0, 'tool failed: ' + result.stderr.decode('utf-8', 'replace'))
    return result


def check_final(elf, regions):
    need(elf.kind == 2 and elf.flags == 1, 'unexpected final ELF type')
    need(not [s for s in elf.symbols if s['index'] == 0 and s['name']], 'final named undefined symbols')
    need(not elf.relocations, 'final relocations remain')
    sections = [s for s in elf.sections if s['flags'] & 2 and s['size']]
    need(len(sections) == 68 and len({s['name'] for s in sections}) == 68, 'final allocated sections')
    for r in regions:
        matching = [s for s in sections if s['name'] == '.text.' + r['name']]
        need(len(matching) == 1, 'missing final section: ' + r['name'])
        s = matching[0]
        need(s['address'] == r['start'] and s['size'] <= r['end'] - r['start'], 'final region bounds')
        sym = [x for x in elf.symbols if x['name'] == r['name']]
        need(len(sym) == 1 and sym[0]['index'] == s['index'] and sym[0]['value'] == r['start'],
             'final symbol address: ' + r['name'])


def run(clang, lld):
    q = load(PARTIAL, PARTIAL_SHA, 'partial_relink')
    layout = load(LAYOUT, LAYOUT_SHA, 'layout_map')
    p = q.load_previous()
    q.tool(clang, q.CLANG_SHA)
    q.tool(lld, q.LLD_SHA)
    src = (ROOT / p.SOURCE).read_bytes()
    unit = p.manifest_check(json.loads(p.MANIFEST.read_bytes()), src, (ROOT / p.ORIGIN).read_bytes())
    split = p.split(src)
    leaf = q.checked(q.LEAF.read_bytes(), q.LEAF_SHA, 'leaf')
    spec, image = layout.SPEC_PATH.read_bytes(), layout.BIN_PATH.read_bytes()
    layout.verify(spec, src, image)
    regions = layout.validate_windows(layout.parse_spec(spec)['regions'], image, layout.BASE)
    need(len(regions) == 68, 'expected exactly 68 spec regions')
    names = set(layout.source_inventory(src, regions))
    flags = p.load_pinned(p.FLAGS_SCRIPT, p.FLAGS_SHA, 'pinned_flags').flags
    reader = p.load_pinned(p.PARSER, p.PARSER_SHA, 'pinned_parser').ELF
    failed = False
    with tempfile.TemporaryDirectory(prefix='.strict-', dir=HERE) as tmp:
        root = Path(tmp)
        env = {k: os.environ[k] for k in ('SYSTEMROOT', 'WINDIR', 'PATH') if k in os.environ}
        env.update(TEMP=tmp, TMP=tmp, TMPDIR=tmp)
        for mode in ('c', 'cpp'):
            folder = root / mode
            folder.mkdir()
            for name, data in (('original', src), ('split', split), ('leaf', leaf)):
                path = folder / (name + '.c')
                path.write_bytes(data)
                need(path.read_bytes() == data, 'temporary source mismatch')
                invoke(q, clang, q.CLANG_SHA, [*flags(unit, mode), *(q.EXTRA if name == 'leaf' else []),
                       '-c', path, '-o', folder / (name + '.o')], folder, env)
            for inputs, output in ((['original.o'], 'baseline.o'), (['split.o', 'leaf.o'], 'combined.o'),
                                   (['leaf.o'], 'leaf_partial.o')):
                invoke(q, lld, q.LLD_SHA, ['-r', '--no-relax', *(folder / x for x in inputs),
                                           '-o', folder / output], folder, env)
            combined = reader(folder / 'combined.o')
            q.compare(p, reader(folder / 'baseline.o'), combined, reader(folder / 'leaf.o'),
                      reader(folder / 'leaf_partial.o'), names)
            print(mode + ': partial-link selected facts match', flush=True)
            check_object(combined, regions)
            inventory = undefined_inventory(combined)
            print(mode + ': combined named SHN_UNDEF relocation counts:', flush=True)
            for name, count in sorted(inventory.items()):
                print('  %s: %d' % (name, count), flush=True)
            script = folder / 'selected.ld'
            script.write_text(script_for(regions), encoding='ascii')
            result = invoke(q, lld, q.LLD_SHA, ['--no-relax', '--error-limit=0', '-T', script,
                            '-e', q.NAME, folder / 'combined.o', '-o', folder / 'final.elf'], folder, env, True)
            stdout = result.stdout.decode('utf-8', 'replace')
            stderr = result.stderr.decode('utf-8', 'replace')
            print(mode + ': strict linker exit %d' % result.returncode, flush=True)
            print(mode + ': linker stdout:\n' + (stdout or '<empty>'), flush=True)
            print(mode + ': linker stderr:\n' + (stderr or '<empty>'), flush=True)
            if result.returncode:
                failed = True  # A matching diagnostic cannot turn a failed link into success.
                print(mode + ': strict link failed; linker reference-site completeness is unknown', flush=True)
                reported = reported_names(stderr)
                print(mode + ': names in both inventories: ' + ', '.join(sorted(reported & set(inventory))), flush=True)
                print(mode + ': object-only names: ' + ', '.join(sorted(set(inventory) - reported)), flush=True)
                print(mode + ': linker-only names: ' + ', '.join(sorted(reported - set(inventory))), flush=True)
                try:
                    need(not stdout, 'unexpected linker stdout')
                    analyze_stderr(stderr, inventory)
                    print(mode + ': undefined names match only; reference-site completeness is unknown (counts are object relocations)', flush=True)
                except ValueError as exc:
                    print(mode + ': diagnostic mismatch: ' + str(exc), file=sys.stderr, flush=True)
            else:
                need(not stdout and not stderr, 'successful link emitted diagnostics')
                check_final(reader(folder / 'final.elf'), regions)
                print(mode + ': strict link succeeded; selected layout checked (not firmware completion)', flush=True)
    print('Temporary files cleaned; static selected-object diagnostic only; no ABI/firmware equivalence.', flush=True)
    need(not failed, 'one or more strict links failed; diagnostic observations do not change link status')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--clang', required=True, type=Path)
    ap.add_argument('--lld', required=True, type=Path)
    args = ap.parse_args()
    try:
        run(args.clang, args.lld)
    except (OSError, ValueError, KeyError, TypeError, IndexError, UnicodeError, subprocess.TimeoutExpired) as exc:
        print('FAIL: ' + str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
