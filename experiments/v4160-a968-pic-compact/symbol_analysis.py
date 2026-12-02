#!/usr/bin/env python3
"""Read-only examination of the recorded symbol multiset delta; JSON to stdout."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import struct
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DIAGNOSE = HERE / 'diagnose.py'
DIAGNOSE_PIN = 'fb88d93c6a3de2d26010c7d2fa46ca9bcce8c496325f146d68bdae4dc23bb7c6'
LEAF = '.text.tsl9_state_leaf_entry_a968'


def load_dependencies():
    # Trust root: this script and its embedded pin must be trusted independently.
    # Local pins detect changes; they do not authenticate the supply chain.
    source = DIAGNOSE.read_bytes()
    if hashlib.sha256(source).hexdigest() != DIAGNOSE_PIN:
        raise ValueError('local diagnose loader pin mismatch')
    loader = {'__name__': '_pinned_diagnose', '__file__': str(DIAGNOSE)}
    exec(compile(source, str(DIAGNOSE), 'exec'), loader)
    return loader['load_dependencies']()


def validate_sections(e):
    if len(e.raw) < 52:
        raise ValueError('truncated ELF header')
    phnum = struct.unpack_from('<H', e.raw, 44)[0]
    count, names_index = struct.unpack_from('<HH', e.raw, 48)
    if count == 0 or count >= 0xff00 or names_index >= 0xff00 or phnum == 0xffff:
        raise ValueError('extended section or program numbering unsupported')
    if len(e.sections) != count:
        raise ValueError('section count mismatch')
    names = set()
    for s in e.sections[1:]:
        name = s['name']
        if not name or name in names:
            raise ValueError('unnamed or duplicate ordinary section: ' + repr(name))
        names.add(name)
    for s in e.symbols:
        section(e, s)


def section(e, s):
    i = s['index']
    if i == 0:
        return 'SPECIAL:UND'
    if i == 0xffff:
        raise ValueError('SHN_XINDEX is not supported')
    if i >= 0xff00:
        if i in (0xfff1, 0xfff2):
            return {0xfff1: 'SPECIAL:ABS', 0xfff2: 'SPECIAL:COMMON'}[i]
        raise ValueError(f'unsupported reserved section index: {i:#x}')
    if i >= len(e.sections):
        raise ValueError(f'invalid ordinary section index: {i}')
    return 'SECTION:' + e.sections[i]['name']


def key(e, s):
    return (s['name'], s['value'], s['size'], s['info'], s['other'], section(e, s))


def mapping_key(k):
    m = re.fullmatch(r'\$(x|d)\.(\d+)', k[0])
    # Only real, named sections, with all non-name fields identical. Do not pair ABS.
    if m and k[3] == 0 and k[5].startswith('SECTION:'):
        return (m.group(1),) + k[1:]
    return None


def main():
    a = load_dependencies()
    diagnosis = json.loads((HERE / 'diagnosis.json').read_text(encoding='utf-8'))
    output = {'scope': 'symbol table observations only; not an equivalence or allowlist audit',
              'inputs': 'diagnosis.json and its baseline/aggregate ELF objects',
              'trust': 'Trust this script and its embedded diagnose.py pin independently; local pins detect changes, not supply-chain authenticity. diagnosis.json and object hashes are local evidence, not authenticated provenance.',
              'modes': {}}
    for mode in ('c', 'cpp'):
        name = 'NOT-FLASHABLE-candidate-aliases-' + mode + '.o'
        paths = {'removed': a['BASE'] / name, 'added': a['RUN'] / 'aggregate' / name}
        objects = {side: a['ELF'](path) for side, path in paths.items()}
        recorded = diagnosis['modes'][mode]
        for e in objects.values():
            validate_sections(e)
        for side, field in [('removed', 'baseline_sha256'), ('added', 'aggregate_sha256')]:
            if hashlib.sha256(objects[side].raw).hexdigest() != recorded[field]:
                raise ValueError(mode + ': object hash differs from diagnosis: ' + side)
        counts = {side: Counter(key(e, s) for s in e.symbols) for side, e in objects.items()}
        delta = {'removed': counts['removed'] - counts['added'], 'added': counts['added'] - counts['removed']}
        # Pair only unambiguous one-to-one names in real sections; preserve multiplicities.
        groups = {side: {} for side in delta}
        for side in delta:
            for k, n in delta[side].items():
                mk = mapping_key(k)
                if mk is not None:
                    groups[side].setdefault(mk, []).append((k, n))
        pairs = {}
        for mk in groups['removed'].keys() & groups['added'].keys():
            left, right = groups['removed'][mk], groups['added'][mk]
            if len(left) == len(right) == 1 and left[0][1] == right[0][1]:
                pairs[left[0][0]] = right[0][0]
                pairs[right[0][0]] = left[0][0]
        rows = []
        for side in ('removed', 'added'):
            e = objects[side]
            for k, n in sorted(delta[side].items()):
                name, value, size, info, other, sec = k
                match = pairs.get(k)
                if match:
                    category = 'local_mapping_suffix_changed_same_section_and_attributes'
                    impact = 'local symbol name differs; not externally bound; section bytes and behavior not established'
                elif name == '.Lpcrel_hi0' and sec == 'SECTION:' + LEAF and info >> 4 == 0:
                    category = 'candidate_local_pic_hi_anchor'
                    impact = 'candidate local anchor by name and section only; LO-to-HI relationship not established'
                elif name == 'state_byte' and info >> 4 == 1 and sec == 'SPECIAL:UND' and other & 3 == 2:
                    category = 'undefined_global_state_byte'
                    impact = 'global undefined reference requires link resolution; hidden visibility constrains visibility'
                elif name == 'state_leaf_a968_pic.c' and info >> 4 == 0 and info & 15 == 4 and sec == 'SPECIAL:ABS' and side == 'added':
                    category = 'local_file_symbol_added'
                    impact = 'local file metadata; no global definition introduced by this symbol'
                elif re.fullmatch(r'\$(x|d)\.\d+', name):
                    category = 'unattributed_unpaired_mapping_symbol'
                    impact = 'mapping-like name; no unique same-real-section counterpart established; see binding'
                else:
                    category = 'unattributed'
                    impact = 'not established; inspect binding, section and references'
                instances = [s for s in e.symbols if key(e, s) == k]
                refs = [{'owner_section': r['owner'], 'offset': r['offset'], 'type': r['type'], 'addend': r['addend']}
                        for r in e.relocations if any(r['symbol'] is s for s in instances)]
                rows.append({'direction': side, 'count': n, 'source_object': str(paths[side].relative_to(ROOT)),
                             'constituent_object': None, 'constituent_object_reason': 'aggregate symbol table does not establish input object provenance',
                             'section': sec, 'section_index': instances[0]['index'],
                             'name': name, 'value': value, 'size': size, 'info': info, 'other': other,
                             'binding': {'0': 'LOCAL', '1': 'GLOBAL', '2': 'WEAK'}.get(str(info >> 4), str(info >> 4)),
                             'type': {0: 'NOTYPE', 1: 'OBJECT', 2: 'FUNC', 3: 'SECTION', 4: 'FILE'}.get(info & 15, str(info & 15)),
                             'visibility': {0: 'DEFAULT', 1: 'INTERNAL', 2: 'HIDDEN', 3: 'PROTECTED'}[other & 3],
                             'classification': category, 'binding_impact': impact,
                             'paired_symbol': list(match) if match else None, 'relocations': refs})
        anchors = {}
        for side, e in objects.items():
            anchors[side] = [{'symbol': list(key(e, s)), 'section_index': s['index'],
                              'relocations': [{'owner_section': r['owner'], 'offset': r['offset'], 'type': r['type'], 'addend': r['addend']} for r in e.relocations if r['symbol'] is s]}
                             for s in e.symbols if s['name'] == '.Lpcrel_hi0' and section(e, s) == 'SECTION:' + LEAF]
        output['modes'][mode] = {'recorded_sha256': {'baseline': recorded['baseline_sha256'], 'aggregate': recorded['aggregate_sha256']},
                                 'counts': {side: {'entries': len(delta[side]), 'multiplicity': sum(delta[side].values())} for side in delta},
                                 'symbols': rows, 'pic_anchor_context': anchors,
                                 'pic_anchor_note': 'Same-named local anchor may cancel in the multiset; inspect relocations, not name alone.'}
    print(json.dumps(output, indent=2))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, IndexError) as exc:
        print('symbol analysis failed: ' + str(exc), file=sys.stderr)
        sys.exit(1)
