#!/usr/bin/env python3
"""Offline, isolated A968 split probe. Fail closed; never execute target code."""
import argparse
import hashlib
import json
import runpy
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
SRC = 'src/native/receive/state_leaf_reads.c'
NAME = 'tsl9_state_leaf_entry_a968'
SECTION = '.text.' + NAME
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'

def require(ok, message):
    if not ok:
        raise ValueError(message)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def expect_value_error(message, fn):
    try:
        fn()
    except ValueError as exc:
        if str(exc) != message:
            raise ValueError('unexpected guard: ' + str(exc)) from exc
    else:
        raise ValueError('expected guard: ' + message)

def run(args, success=True):
    p = subprocess.run([str(x) for x in args], capture_output=True, text=True)
    if (p.returncode == 0) != success:
        raise ValueError('unexpected command status: ' + repr(args) + '\n' + p.stderr)
    return p

p = argparse.ArgumentParser()
p.add_argument('--tool-dir', type=Path, required=True)
p.add_argument('--reference', type=Path, required=True)
p.add_argument('--work', type=Path, required=True)
a = p.parse_args()
w = a.work.resolve()
require(w.parent == HERE and not w.exists(), 'work must be a new direct child')
ref = a.reference.read_bytes()
require(len(ref) == 76800 and digest(ref) == SHA, 'reference fingerprint')
support = runpy.run_path(str(ROOT / 'scripts/source-build-support.py'))
data = support['metadata']()
source = (ROOT / SRC).read_bytes()
entry = [x for x in data['files'] if x['destination'] == SRC]
require(len(entry) == 1 and digest(source) == entry[0]['sha256'], 'source fingerprint')
unit = [u for u in data['native_units'] if u['curated_unit'] == SRC]
require(len(unit) == 1, 'unit selection')
start = b'/* Original A968..A976 */'
end = b'/* Original A976..A99A */'
require(source.count(start) == source.count(end) == 1, 'source markers')
i, j = source.index(start), source.index(end)
require(i < j and source[i:j].count(NAME.encode()) == 1, 'source removal range')
w.mkdir()
# Exclusive creation prevents accidentally reusing a snapshot in this run.
leaf_source = (HERE / 'leaf.c').read_bytes()
with (w / 'leaf.c').open('xb') as snapshot:
    snapshot.write(leaf_source)
leaf_sha = digest(leaf_source)
(w / 'original.c').write_bytes(source)
(w / 'shared.c').write_bytes(source[:i] + source[j:])
(w / 'reference.bin').write_bytes(ref)
elf = runpy.run_path(str(ROOT / 'src/native/tx_candidate/postpass/elf32.py'))['ELF']
clang, ld = a.tool_dir / 'clang.exe', a.tool_dir / 'ld.lld.exe'
results = []
for mode in ('c', 'cpp'):
    flags = data['code_profiles'][unit[0]['profile']][mode]
    def compile_(src, obj, pic=False):
        require(digest((w / 'leaf.c').read_bytes()) == leaf_sha, 'leaf snapshot changed')
        run([clang, *flags, *(['-fpic'] if pic else []), '-c', src, '-o', obj])
        require(digest((w / 'leaf.c').read_bytes()) == leaf_sha, 'leaf snapshot changed')
    original, shared, leaf, merged = [w / (mode + '-' + x + '.o') for x in ('original', 'shared', 'leaf', 'merged')]
    compile_(w / 'original.c', original)
    compile_(w / 'shared.c', shared)
    compile_(w / 'leaf.c', leaf, True)
    run([ld, '-r', shared, leaf, '-o', merged])
    before, common, le, combined = map(elf, (original, shared, leaf, merged))
    def syms(e, name):
        return [s for s in e.symbols if s['name'] == name]
    def ss_section(e, name):
        matches = [s['index'] for s in e.sections if s['name'] == name]
        require(len(matches) == 1, 'leaf section missing or duplicated')
        return matches[0]
    def validate(e):
        ss = syms(e, NAME)
        require(len(ss) == 1 and 0 < ss[0]['index'] < 0xff00
                and ss[0]['index'] == ss_section(e, SECTION)
                and ss[0]['info'] & 15 == 2, 'leaf must have exactly one definition')
        ss = syms(e, 'state_byte')
        require(len(ss) == 1 and ss[0]['index'] == 0 and ss[0]['other'] & 3 == 2, 'hidden undefined state_byte')
        rs = [r for r in e.relocations if r['owner'] == SECTION]
        hi = [r for r in rs if r['type'] == 23 and r['symbol']['name'] == 'state_byte' and r['addend'] == 0]
        lo = [r for r in rs if r['type'] == 24 and r['addend'] == 0]
        require(len(hi) == len(lo) == 1 and lo[0]['symbol']['index'] == ss_section(e, SECTION) and lo[0]['symbol']['value'] == hi[0]['offset'], 'PIC PCREL HI/LO pair missing')
        require(any(r['owner'] == '.text.tsl9_state_leaf_entry_b082' and r['type'] == 17 and r['symbol']['name'] == NAME for r in e.relocations), 'caller relocation missing')
    validate(combined)
    leaf_symbol = syms(combined, NAME)[0]
    original_index = leaf_symbol['index']
    try:
        for bad_index in (0xfff2, 0xffff):
            leaf_symbol['index'] = bad_index
            expect_value_error('leaf must have exactly one definition', lambda: validate(combined))
    finally:
        leaf_symbol['index'] = original_index
    # Compare all semantic sections and relocations by name, excluding the replaced leaf.
    def sections(e):
        relevant = [s for s in e.sections if (s['flags'] & 2 or s['name'] in ('.comment', '.riscv.attributes', '.note.GNU-stack')) and s['name'] != SECTION]
        require(len({s['name'] for s in relevant}) == len(relevant), 'duplicate relevant section names')
        return {s['name']: (s['type'], s['flags'], s['alignment'], s['size'], b'' if s['type'] == 8 else e.data(s)) for s in relevant}
    def relocs(e):
        def symbol(s):
            index = s['index']
            if index == 0 or index >= 0xff00:
                section = ('special', index)
            else:
                require(index < len(e.sections), 'relocation symbol section index')
                name = e.sections[index]['name']
                require(sum(x['name'] == name for x in e.sections) == 1, 'ambiguous relocation symbol section')
                section = ('section', name)
            return (s['name'], section, s['value'], s['size'], s['info'], s['other'])
        return sorted((r['owner'], r['offset'], r['type'], r['addend'], symbol(r['symbol'])) for r in e.relocations if r['owner'] != SECTION)
    require(sections(before) == sections(combined), 'other section mismatch')
    require(relocs(before) == relocs(combined), 'other relocation mismatch')
    # Exercise anonymous symbols independently of the actual compiler's choices.
    from types import SimpleNamespace
    synthetic = SimpleNamespace(sections=[{'name': ''}, {'name': '.one'}, {'name': '.two'}],
                                relocations=[{'owner': '.other', 'offset': 0, 'type': 1, 'addend': 0,
                                              'symbol': {'name': '', 'index': 1, 'value': 0, 'size': 0, 'info': 3, 'other': 0}}])
    baseline = relocs(synthetic)
    for field, value in (('index', 2), ('value', 1), ('info', 19), ('other', 2)):
        synthetic.relocations[0]['symbol'][field] = value
        expect_value_error('other relocation mismatch', lambda: require(baseline == relocs(synthetic), 'other relocation mismatch'))
        synthetic.relocations[0]['symbol'][field] = {'index': 1, 'value': 0, 'info': 3, 'other': 0}[field]
    def link(address, dest, obj=merged):
        run([ld, '--no-relax', '--gc-sections', '-Ttext=0xa968', '-e', NAME, '--defsym=state_byte='+hex(address), obj, '-o', dest])
    def witness_address(e):
        s = syms(e, 'state_byte')
        require(len(s) == 1 and s[0]['index'] == 0xfff1 and s[0]['value'] == 0x2000bed1, 'witness address')
    def witness_bytes(e):
        f = syms(e, NAME)
        require(len(f) == 1 and f[0]['value'] == 0xa968 and e.function_bytes(f[0]) == ref[0xa968 - 0x8000:0xa976 - 0x8000], '14-byte original witness mismatch')
    def witness(path):
        e = elf(path)
        witness_address(e)
        witness_bytes(e)
    positive = w / (mode + '-witness.elf')
    link(0x2000bed1, positive)
    witness(positive)
    wrong = w / (mode + '-wrong.elf')
    link(0x2000bed2, wrong)
    wrong_elf = elf(wrong)
    wrong_bytes = wrong_elf.function_bytes(syms(wrong_elf, NAME)[0])
    require(len(wrong_bytes) == 14 and wrong_bytes != ref[0xa968 - 0x8000:0xa976 - 0x8000], 'wrong address bytes did not differ')
    expect_value_error('witness address', lambda: witness_address(wrong_elf))
    expect_value_error('14-byte original witness mismatch', lambda: witness_bytes(wrong_elf))
    duplicate = run([ld, '-r', original, leaf, '-o', w / (mode + '-duplicate.o')], success=False)
    require('duplicate symbol' in duplicate.stderr and NAME in duplicate.stderr, 'unexpected duplicate failure')
    missing = run([ld, '--no-relax', '--gc-sections', '-Ttext=0xa968', '-e', NAME, merged, '-o', w / (mode + '-missing-extern.elf')], success=False)
    require('undefined hidden symbol: state_byte' in missing.stderr, 'unexpected missing extern failure')
    expect_value_error('leaf must have exactly one definition', lambda: validate(common))
    no_pic = w / (mode + '-no-pic.o')
    compile_(w / 'leaf.c', no_pic)
    no_pic_merged = w / (mode + '-no-pic-merged.o')
    run([ld, '-r', shared, no_pic, '-o', no_pic_merged])
    expect_value_error('PIC PCREL HI/LO pair missing', lambda: validate(elf(no_pic_merged)))
    results.append({'mode': mode, 'passed': True, 'source_sha256': digest(source), 'leaf_sha256': leaf_sha, 'reference_sha256': digest(ref), 'witness_hex': elf(positive).function_bytes(syms(elf(positive), NAME)[0]).hex(), 'wrong_address_hex': wrong_bytes.hex(), 'negative_controls': ['anonymous-relocation-section-value-info-visibility', 'wrong-address-symbol', 'wrong-address-bytes', 'duplicate-definition', 'missing-leaf', 'missing-extern', 'no-pic']})
(w / 'results.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
print(json.dumps(results, indent=2))
