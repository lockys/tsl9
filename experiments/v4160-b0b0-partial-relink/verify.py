#!/usr/bin/env python3
"""Explicitly authorized offline compile/link replay; ELF files are data, never run."""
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
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PREVIOUS = ROOT / 'experiments/v4160-b0b0-record-unit-split/verify.py'
PREVIOUS_SHA = 'f7675ad917980ed87cc69ba3c19e486d55698d23d4b86f854078803df8a4adb2'
COMMENT_GUARD = ROOT / 'experiments/v4160-b0b0-comment-guard/guard.py'
COMMENT_GUARD_SHA = '1ed50f0219e7784df57dae3c5d180bf788a83c5bb5cf680c047bd8ae66ab610c'
LEAF = ROOT / 'experiments/v4160-b0b0-profile-compat/leaf.c'
LEAF_SHA = '87e2f32124ff79e6e034845c0edb9ed33dc9b3dc96a491cf46eab279433a8884'
CLANG_SHA = '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6'
LLD_SHA = 'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f'
IMAGE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
IMAGE_SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
NAME = 'tsl9_record_dispatch_provider_b0b0'
SECTION = '.text.' + NAME
EXTRA = ['-mcmodel=medany', '-fno-pic'] + ['-ffixed-x%d' % n for n in range(11, 15)]
SCRIPT = 'SECTIONS { .text 0xb0b0 : { KEEP(*(' + SECTION + ')) } }\n'


def need(ok, message):
    if not ok:
        raise ValueError(message)


def checked(data, digest, label):
    need(hashlib.sha256(data).hexdigest() == digest, label + ' SHA-256 mismatch')
    return data


def load_previous():
    data = checked(PREVIOUS.read_bytes(), PREVIOUS_SHA, 'previous verifier')
    module = types.ModuleType('pinned_b0b0_split')
    module.__file__ = str(PREVIOUS)
    exec(compile(data, str(PREVIOUS), 'exec'), module.__dict__)
    return module


def unique_target(elf):
    matching = [s for s in elf.symbols if s['name'] == NAME]
    need(len(matching) == 1, 'target symbol must occur exactly once')
    s = matching[0]
    need(s['info'] == 0x12 and s['other'] == 0 and s['size'] == 10,
         'target must be strong default-visible 10-byte function')
    need(0 < s['index'] < len(elf.sections), 'target section index')
    sec = elf.sections[s['index']]
    need(sum(section['name'] == SECTION for section in elf.sections) == 1
         and sec['name'] == SECTION and sec['type'] == 1 and sec['flags'] == 6
         and sec['size'] == 10 and s['value'] == 0, 'target section shape')
    return s


def candidate_relocations(elf, target):
    destinations = [s for s in elf.symbols if s['name'] == 'destination']
    need(len(destinations) == 1, 'exactly one destination symbol')
    dest = destinations[0]
    need((dest['index'], dest['value'], dest['size'], dest['info'], dest['other'])
         == (0, 0, 0, 0x10, 0), 'destination must be undefined strong NOTYPE')
    rels = [r for r in elf.relocations if r['owner'] == SECTION]
    need(len(rels) == 2, 'target must have exactly two relocations')
    hi = [r for r in rels if r['type'] == 23]
    lo = [r for r in rels if r['type'] == 25]
    need(len(hi) == len(lo) == 1, 'expected PCREL_HI20 and PCREL_LO12_S')
    hi, lo = hi[0], lo[0]
    need(hi['offset'] == 0 and hi['addend'] == 0 and hi['symbol'] is dest,
         'HI20 must reference destination at offset zero')
    anchor = lo['symbol']
    need(lo['offset'] == 4 and lo['addend'] == 0
         and sum(s is anchor for s in elf.symbols) == 1
         and anchor['index'] == target['index'] and anchor['value'] == hi['offset']
         and anchor['size'] == 0 and anchor['info'] == 0 and anchor['other'] == 0,
         'LO12 must reference local HI anchor at target offset zero')
    need(all(r['symbol']['name'] != 'destination' for r in elf.relocations if r['owner'] != SECTION),
         'destination referenced outside target')
    return dest, anchor


def target_locals(previous, elf, target, anchor=None):
    """Fail closed on target aliases; compare mapping label kind/offset/multiplicity."""
    mappings = []
    section_symbols = 0
    for s in elf.symbols:
        if s['index'] != target['index'] or s is target:
            continue
        if s is anchor:
            need(previous.mapping_kind(s) is None, 'HI anchor cannot be a mapping label')
            continue
        if s['info'] == 3:
            need(s['name'] == '' and s['value'] == 0 and s['size'] == 0 and s['other'] == 0,
                 'invalid target section symbol')
            section_symbols += 1
            need(section_symbols <= 1, 'duplicate target section symbol')
            continue
        kind = previous.mapping_kind(s)
        need(kind is not None and s['other'] == 0 and 0 <= s['value'] <= target['size'],
             'unexpected target symbol or invalid mapping label')
        need(all(r['symbol'] is not s for r in elf.relocations), 'referenced target mapping label')
        mappings.append((kind, s['value'], s['info'], s['other']))
    return sorted(mappings)


def partial_projection(elf, excluded=None):
    """Project only the checked unreferenced partial-link ABS $d labels."""
    symbols = []
    absolute_mappings = []
    for s in elf.symbols:
        match = re.fullmatch(r'\$([xd])\.[0-9]+', s['name'])
        index = s['index']
        if match and (index <= 0 or index >= 0xff00 or index >= len(elf.sections)):
            need(match.group(1) == 'd' and index == 0xfff1
                 and s['value'] == 0 and s['size'] == 0
                 and s['info'] == 0 and s['other'] == 0,
                 'invalid special-index mapping symbol')
            need(all(r['symbol'] is not s for r in elf.relocations),
                 'absolute mapping symbol referenced by relocation')
            absolute_mappings.append(('d', 0xfff1, 0, 0, 0))
        elif s is not excluded:
            symbols.append(s)
    view = types.SimpleNamespace(kind=elf.kind, flags=elf.flags,
        sections=elf.sections, symbols=symbols, relocations=elf.relocations,
        data=elf.data, function_bytes=elf.function_bytes)
    return view, sorted(absolute_mappings)


def comment_projections(baseline, combined, leaf_partial, views):
    """Execute the hash-checked guard bytes, never reopening them for import."""
    data = checked(COMMENT_GUARD.read_bytes(), COMMENT_GUARD_SHA, 'comment guard')
    module = types.ModuleType('pinned_comment_guard')
    module.__file__ = str(COMMENT_GUARD)
    exec(compile(data, str(COMMENT_GUARD), 'exec'), module.__dict__)
    return module.comment_projections(baseline, combined, leaf_partial, views)


def leaf_attribute_projection(leaf, leaf_view, leaf_partial, partial_abs):
    """Special projection only for the leaf versus leaf_partial comparison."""
    mappings = []
    for s in leaf_view.symbols:
        index = s['index']
        if (re.fullmatch(r'\$d\.[0-9]+', s['name']) and 0 < index < len(leaf.sections)
                and leaf.sections[index]['name'] == '.riscv.attributes'):
            need((s['value'], s['size'], s['info'], s['other']) == (0, 0, 0, 0),
                 'invalid leaf attribute mapping symbol')
            need(all(r['symbol'] is not s for r in leaf.relocations),
                 'leaf attribute mapping symbol referenced by relocation')
            mappings.append(s)
    if mappings or partial_abs:
        sections = []
        for elf in (leaf, leaf_partial):
            found = [s for s in elf.sections if s['name'] == '.riscv.attributes']
            need(len(found) == 1, 'unique attributes section required')
            section = found[0]
            need(section['type'] == 0x70000003 and section['flags'] == 0
                 and section['size'] > 0 and section['alignment'] == 1
                 and section['address'] == 0 and section['link'] == 0
                 and section['info'] == 0 and section['entry_size'] == 0,
                 'invalid attributes section metadata')
            sections.append(section)
        fields = ('type', 'flags', 'address', 'size', 'link', 'info', 'alignment', 'entry_size')
        need(all(sections[0][key] == sections[1][key] for key in fields),
             'leaf/leaf_partial attributes metadata differ')
        data = leaf.data(sections[0])
        need(len(data) == sections[0]['size'] and data == leaf_partial.data(sections[1]),
             'leaf/leaf_partial attributes bytes differ')
    need(len(mappings) == len(partial_abs), 'attribute/absolute mapping multisets differ')
    mapping_ids = {id(s) for s in mappings}
    return types.SimpleNamespace(kind=leaf_view.kind, flags=leaf_view.flags,
        sections=leaf_view.sections, symbols=[s for s in leaf_view.symbols if id(s) not in mapping_ids],
        relocations=leaf_view.relocations, data=leaf_view.data, function_bytes=leaf_view.function_bytes)


def compare(previous, baseline, combined, leaf, leaf_partial, names):
    # Validate every target before projecting away only their target sections.
    previous.need(NAME in names, 'source lacks target')
    original_target = unique_target(baseline)
    target = unique_target(combined)
    leaf_target = unique_target(leaf)
    partial_target = unique_target(leaf_partial)
    dest, anchor = candidate_relocations(combined, target)
    _, leaf_anchor = candidate_relocations(leaf, leaf_target)
    _, partial_anchor = candidate_relocations(leaf_partial, partial_target)
    baseline_mappings = target_locals(previous, baseline, original_target)
    combined_mappings = target_locals(previous, combined, target, anchor)
    leaf_mappings = target_locals(previous, leaf, leaf_target, leaf_anchor)
    partial_mappings = target_locals(previous, leaf_partial, partial_target, partial_anchor)
    need(baseline_mappings == combined_mappings, 'baseline/combined target mappings differ')
    need(leaf_mappings == combined_mappings, 'leaf/combined target mappings differ')
    need(leaf_mappings == partial_mappings, 'leaf/leaf_partial target mappings differ')
    leaf_bytes = leaf.function_bytes(leaf_target)
    combined_bytes = combined.function_bytes(target)
    partial_bytes = leaf_partial.function_bytes(partial_target)
    need(len(leaf_bytes) == len(combined_bytes) == 10 and leaf_bytes == combined_bytes,
         'combined target bytes differ from leaf object')
    need(len(partial_bytes) == 10 and leaf_bytes == partial_bytes,
         'leaf_partial target bytes differ from leaf object')
    # The candidate-only undefined destination and the narrowly checked ABS
    # mapping labels are the only additional symbol-list projections.
    baseline_view, baseline_abs = partial_projection(baseline)
    combined_view, combined_abs = partial_projection(combined, dest)
    leaf_view, leaf_abs = partial_projection(leaf)
    partial_view, partial_abs = partial_projection(leaf_partial)
    baseline_view, combined_view, _ = comment_projections(
        baseline, combined, leaf_partial, (baseline_view, combined_view, partial_view))
    # Keep the validated partial .comment mapping in the separate leaf/partial
    # comparison: the unlinked leaf is not covered by the partial-link exception.
    need(not leaf_abs, 'unexpected absolute mapping in original leaf object')
    leaf_view = leaf_attribute_projection(leaf, leaf_view, leaf_partial, partial_abs)
    leaf_facts, _ = previous.facts(leaf_view, {NAME}, True)
    partial_facts, _ = previous.facts(partial_view, {NAME}, True)
    need(leaf_facts == partial_facts, 'leaf/leaf_partial retained facts differ')
    need(sorted(baseline_abs + partial_abs) == combined_abs,
         'absolute mapping multisets differ: combined != baseline + leaf_partial')
    left, original_relocs = previous.facts(baseline_view, names, True)
    need(not original_relocs, 'original target unexpectedly has relocations')
    right, _ = previous.facts(combined_view, names, True)
    need(left == right, 'retained function/allocated-section/relocation/symbol facts differ')


def reference(image):
    checked(image, IMAGE_SHA, 'reference BIN')
    need(len(image) == 76800, 'reference BIN length')
    return image[0xb0b0 - 0x8000:0xb0ba - 0x8000]


def final_check(elf, expected):
    need(elf.kind == 2 and elf.flags == 1, 'final must be RV32 RVC ET_EXEC')
    allocated = [s for s in elf.sections if s['flags'] & 2 and s['size']]
    need(len(allocated) == 1, 'unexpected allocated final section')
    sec = allocated[0]
    need(sec['name'] == '.text' and sec['address'] == 0xb0b0 and sec['size'] == 10
         and sec['type'] == 1 and sec['flags'] == 6, 'final text shape')
    syms = [s for s in elf.symbols if s['name'] == NAME]
    need(len(syms) == 1 and syms[0]['info'] == 0x12 and syms[0]['other'] == 0
         and syms[0]['index'] == sec['index'] and syms[0]['value'] == 0xb0b0
         and syms[0]['size'] == 10, 'final target symbol')
    dest = [s for s in elf.symbols if s['name'] == 'destination']
    need(len(dest) == 1 and dest[0]['index'] == 0xfff1 and dest[0]['value'] == 0x2000beeb,
         'final absolute destination')
    need(not elf.relocations, 'final relocations remain')
    need(not [s for s in elf.symbols if s['index'] == 0 and s['name']], 'final undefined symbols')
    need(elf.data(sec) == expected, 'final target differs from reference BIN')


def tool(path, digest):
    need(path.is_absolute() and path.is_file(), 'tool must be an absolute file path')
    checked(path.read_bytes(), digest, 'tool ' + str(path))


def invoke(path, digest, args, cwd, env):
    tool(path, digest)
    proc = subprocess.run([str(path), *map(str, args)], cwd=cwd, env=env,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120, check=False)
    tool(path, digest)
    need(proc.returncode == 0, 'tool failed: ' + proc.stderr.decode('utf-8', 'replace'))


def run(clang, lld):
    tool(clang, CLANG_SHA)
    tool(lld, LLD_SHA)
    p = load_previous()
    src = (ROOT / p.SOURCE).read_bytes()
    unit = p.manifest_check(json.loads(p.MANIFEST.read_bytes()), src, (ROOT / p.ORIGIN).read_bytes())
    split = p.split(src)
    leaf = checked(LEAF.read_bytes(), LEAF_SHA, 'candidate')
    expected = reference(IMAGE.read_bytes())
    names_list = re.findall(rb'^REGION void (\w+)\(void\)$', src, re.MULTILINE)
    need(len(names_list) == len(set(names_list)) and NAME.encode() in names_list, 'source function inventory')
    names = {n.decode('ascii') for n in names_list}
    flags = p.load_pinned(p.FLAGS_SCRIPT, p.FLAGS_SHA, 'pinned_curated_flags').flags
    reader = p.load_pinned(p.PARSER, p.PARSER_SHA, 'pinned_elf_reader').ELF
    with tempfile.TemporaryDirectory(prefix='.replay-', dir=HERE) as tmp:
        root = Path(tmp)
        env = {k: os.environ[k] for k in ('SYSTEMROOT', 'WINDIR', 'PATH') if k in os.environ}
        env.update(TEMP=tmp, TMP=tmp, TMPDIR=tmp)
        for mode in ('c', 'cpp'):
            folder = root / mode
            folder.mkdir()
            for name, content in (('original', src), ('split', split), ('leaf', leaf)):
                path = folder / (name + '.c')
                path.write_bytes(content)
                need(path.read_bytes() == content, 'copy mismatch')
                invoke(clang, CLANG_SHA, [*flags(unit, mode), *(EXTRA if name == 'leaf' else []),
                       '-c', path, '-o', folder / (name + '.o')], folder, env)
            invoke(lld, LLD_SHA, ['-r', '--no-relax', folder / 'original.o', '-o', folder / 'baseline.o'], folder, env)
            invoke(lld, LLD_SHA, ['-r', '--no-relax', folder / 'split.o', folder / 'leaf.o', '-o', folder / 'combined.o'], folder, env)
            invoke(lld, LLD_SHA, ['-r', '--no-relax', folder / 'leaf.o', '-o', folder / 'leaf_partial.o'], folder, env)
            compare(p, reader(folder / 'baseline.o'), reader(folder / 'combined.o'),
                    reader(folder / 'leaf.o'), reader(folder / 'leaf_partial.o'), names)
            print(mode + ': partial-link selected facts match', flush=True)
            script = folder / 'leaf.ld'
            script.write_text(SCRIPT, encoding='ascii')
            invoke(lld, LLD_SHA, ['--no-relax', '-T', script, '--defsym=destination=0x2000beeb',
                   '-e', NAME, folder / 'leaf.o', '-o', folder / 'final.elf'], folder, env)
            final_check(reader(folder / 'final.elf'), expected)
            print(mode + ': final leaf reference bytes match', flush=True)
    print('Local static witness only; no ABI, behavior, integration or firmware equivalence established.')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--clang', required=True, type=Path)
    ap.add_argument('--lld', required=True, type=Path)
    args = ap.parse_args()
    try:
        run(args.clang, args.lld)
    except (OSError, ValueError, KeyError, TypeError, IndexError, subprocess.TimeoutExpired) as exc:
        print('FAIL: ' + str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
