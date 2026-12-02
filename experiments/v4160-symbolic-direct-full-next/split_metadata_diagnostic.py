#!/usr/bin/env python3
"""Characterize, never waive, the strict 105c4 split metadata mismatch."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'experiments/v4160-105c4-real-object-contract-next'))
import aggregate_insert_probe as a

EXPECTED = Counter({('$d', '.comment', 0, 0, 0, 0): 1,
                    ('$d', '<SPECIAL:fff1>', 0, 0, 0, 0): 1})


def rows(counter):
    return [{'row': list(row), 'count': count} for row, count in sorted(counter.items())]


def check_delta(left, right):
    a.require(not left - right and right - left == EXPECTED, 'unexpected strict symbol delta')


def mapping_rows(elf):
    result = []
    for ordinal, s in enumerate(elf.symbols):
        if s['info'] != 0 or not re.fullmatch(r'\$[xd](?:\.[0-9]+)?', s['name']):
            continue
        index = s['index']
        section = ('<SPECIAL:%04x>' % index if index >= 0xff00 else
                   elf.sections[index]['name'] if index < len(elf.sections) else None)
        a.require(section is not None, 'mapping section index out of range')
        if section in ('.comment', '<SPECIAL:fff1>'):
            result.append({'ordinal': ordinal, 'name': s['name'], 'section_index': index,
                           'section': section, 'value': s['value'], 'size': s['size'],
                           'info': s['info'], 'other': s['other']})
    return result


def identity(entries):
    def row(e):
        section = e['section']
        if section in ('.leaf', '.text.' + a.NAME):
            section = '.target-105c4'
        return (e['name'], section, e['value'], e['size'], e['info'], e['other'])
    return Counter(map(row, entries))


def check_inputs(owner, split, leaf):
    entries = [a.linked_input_entries(x) for x in (owner, split, leaf)]
    a.require([len(x) for x in entries] == [112, 111, 1], 'input entry counts changed')
    targets = [[e for e in x if e['name'] == a.NAME] for x in entries]
    a.require([len(x) for x in targets] == [1, 0, 1], 'target entry multiplicity')
    a.require([(targets[0][0]['index'], targets[0][0]['encoding']),
               (targets[2][0]['index'], targets[2][0]['encoding'])] == [(145, '9101'), (5, '05')],
              'target encoding changed')
    a.require(identity(entries[0]) == identity(entries[1]) + identity(entries[2]),
              'input decoded identity multiset mismatch')
    return entries


def rejected(label, call):
    try:
        call()
    except (ValueError, IndexError, struct.error):
        return label
    raise ValueError('negative control accepted: ' + label)


def execute(baseline):
    temp_root = Path(tempfile.gettempdir()).resolve()
    a.require(temp_root != ROOT and ROOT not in temp_root.parents, 'temporary directory must be outside repository')
    helper = a.survey.load_helper()
    manifest = json.loads(helper.snapshot()['manifest'])
    units = manifest['native_units'] + manifest['native_data_units'] + [manifest['window'], manifest['opaque']]
    owners = [u['name'] for u in units if u['curated_unit'] == 'src/native/receive/feature_state_records.c']
    a.require(len(owners) == 1, 'owner inventory')

    def observer(mode, alias_base, alias_candidate, directory, ELF, ld, mapping):
        folder = baseline / mode / owners[0]
        owner_path = folder / 'localized.o' if (folder / 'localized.o').is_file() else folder / 'unit.o'
        paths = [owner_path, directory / 'split.o', directory / 'leaf.o']
        objects = [ELF(p) for p in paths]
        entries = check_inputs(*objects)
        report = {'inputs': {}, 'stages': {}, 'negative_controls': []}
        for name, path, obj, es in zip(('owner', 'split', 'leaf'), paths, objects, entries):
            raw, status = a.input_addrsig(obj)
            report['inputs'][name] = {'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                'mapping_rows': mapping_rows(obj), 'addrsig_status': status, 'addrsig_bytes': len(raw),
                'entries': es, 'identity_multiset': rows(identity(es))}
        a.require([report['inputs'][n]['addrsig_bytes'] for n in ('owner', 'split', 'leaf')] == [224, 222, 1], 'input byte lengths changed')
        a.require(a.input_addrsig(objects[0])[0] != a.input_addrsig(objects[1])[0] + a.input_addrsig(objects[2])[0], 'raw stream unexpectedly equal')
        for label, p, q in [('unaliased', directory / 'baseline.o', directory / 'candidate.o'),
                             ('aliased', alias_base, alias_candidate)]:
            left, right = ELF(p), ELF(q)
            lp, rp = a.symbol_projection(left), a.symbol_projection(right)
            check_delta(lp, rp)
            sigs = [a.addrsig_observation(e) for e in (left, right)]
            a.require(all(s['size'] > 0 and s['link_index'] == 0 and s['entry_identity_verified'] is False for s in sigs), 'aggregate addrsig unexpectedly linked or empty')
            report['stages'][label] = {'baseline_only': rows(lp - rp), 'candidate_only': rows(rp - lp),
                'baseline_mapping_rows': mapping_rows(left), 'candidate_mapping_rows': mapping_rows(right),
                'baseline_addrsig': sigs[0], 'candidate_addrsig': sigs[1]}
            # Mutate an actual projected extra symbol, not just an in-memory Counter.
            candidates = mapping_rows(right)
            match = next((r for r in candidates if r['section'] == '.comment' and r['value'] == 0), None)
            a.require(match is not None, 'missing candidate mapping mutation target')
            symtabs = [s for s in right.sections if s['type'] == 2]
            a.require(len(symtabs) == 1, 'symbol table count')
            raw = bytearray(right.raw)
            struct.pack_into('<I', raw, symtabs[0]['offset'] + match['ordinal'] * 16 + 4, 1)
            mutant = directory / (label + '-mapping-mutant.o')
            mutant.write_bytes(raw)
            report['negative_controls'].append(rejected(label + ' mapping value mutation',
                lambda: check_delta(lp, a.symbol_projection(ELF(mutant)))))
        # Mutations in the fresh leaf input: remove/duplicate/change entry and unlink.
        leaf = objects[2]
        sec = leaf.byname['.llvm_addrsig']
        for name, mutate in [('wrong ordinal', lambda b: b.__setitem__(sec['offset'], 0)),
                             ('truncated ULEB', lambda b: b.__setitem__(sec['offset'], 0x80))]:
            raw = bytearray(leaf.raw)
            mutate(raw)
            path = directory / ('leaf-' + name.replace(' ', '-') + '.o')
            path.write_bytes(raw)
            report['negative_controls'].append(rejected(name, lambda: check_inputs(objects[0], objects[1], ELF(path))))
        # Locate ELF32 section header using e_shoff/e_shentsize, change sh_link only.
        raw = bytearray(leaf.raw)
        shoff = struct.unpack_from('<I', raw, 32)[0]
        shentsize = struct.unpack_from('<H', raw, 46)[0]
        a.require(shentsize == 40, 'unexpected section header size')
        struct.pack_into('<I', raw, shoff + sec['index'] * shentsize + 24, 0)
        path = directory / 'leaf-unlinked.o'
        path.write_bytes(raw)
        report['negative_controls'].append(rejected('unlinked input', lambda: check_inputs(objects[0], objects[1], ELF(path))))
        report['negative_controls'].append(rejected('missing entry', lambda: a.require(identity(entries[0]) == identity(entries[1]), 'missing entry')))
        report['negative_controls'].append(rejected('duplicate entry', lambda: a.require(identity(entries[0]) == identity(entries[1]) + identity(entries[2]) + identity(entries[2]), 'duplicate entry')))
        return report

    result = a.experiment(baseline.resolve(), observer)
    for mode in ('c', 'cpp'):
        case = result['cases'][mode]
        for key in ('symbol_projections_equal', 'alias_symbol_projections_equal', 'owner_equals_split_plus_leaf'):
            a.require(case.get(key) is False, 'strict mismatch missing: ' + mode + '.' + key)
        a.require(case.get('placed_observation') is not None, 'missing observation')
    return {'status': 'STRICT_MISMATCH_FAIL_CLOSED', 'passed': False,
            'aggregate_addrsig_identity': 'UNRESOLVED',
            'limitations': ['not equivalence, firmware, flashability or device evidence',
                            'baseline objects and compiler environment trusted',
                            'input identities do not validate aggregate entries',
                            'mapping row provenance is consistent with splitting, not proven by this projection'],
            'cases': {m: {'strict_comparisons': {k: result['cases'][m][k] for k in
                ('symbol_projections_equal', 'alias_symbol_projections_equal', 'owner_equals_split_plus_leaf')},
                'observation': result['cases'][m]['placed_observation']} for m in ('c', 'cpp')}}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--baseline', required=True, type=Path)
    args = parser.parse_args()
    try:
        result = execute(args.baseline.resolve())
    except (OSError, ValueError, KeyError, IndexError, struct.error, subprocess.SubprocessError) as exc:
        result = {'status': 'INCOMPLETE_FAIL_CLOSED', 'passed': False, 'error': str(exc)}
    print(json.dumps(result, indent=2))
    return 1


if __name__ == '__main__':
    sys.exit(main())
