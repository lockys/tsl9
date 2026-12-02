#!/usr/bin/env python3
"""Attribute selected linked sections to fresh input objects; not a raw-byte classifier."""
import argparse
import collections
import hashlib
import json
from pathlib import Path
import re
import runpy

ROOT = Path(__file__).resolve().parent.parent
ELF = runpy.run_path(str(ROOT / 'src/native/tx_candidate/postpass/elf32.py'))['ELF']


def sha(data):
    return hashlib.sha256(data).hexdigest()


def audit(build, mode, candidate):
    mapping = json.loads((ROOT / 'src/compact-layout.json').read_text(encoding='utf-8'))
    manifest = runpy.run_path(str(ROOT / 'scripts/source-build-support.py'))['metadata']()
    source = build / 'source'
    owners = collections.defaultdict(list)
    units = manifest['native_units'] + manifest['native_data_units'] + [manifest['window'], manifest['opaque']]
    for unit in units:
        if unit['name'] == 'transport-frame':
            continue  # replaced by the TX composite
        path = source / mode / unit['name'] / 'unit.o'
        elf = ELF(path)
        for section in elf.sections:
            if section['flags'] & 2 and section['size'] and section['type'] == 1:
                owners[section['name']].append((unit['curated_unit'], elf, section))
    tx = ELF(source / ('NOT-FLASHABLE-tx-composite-' + mode + '.o'))
    section = tx.byname['.text.tsl9_tx_composite']
    owners[section['name']].append(('TX composite (postpass)', tx, section))
    aggregate = ELF(source / ('NOT-FLASHABLE-candidate-aliases-' + mode + '.o'))
    linked = ELF(build / ('NOT-FLASHABLE-compact-source-layout-' + mode + '.elf'))
    lines = (build / ('diagnostic-' + mode + '.ld')).read_text(encoding='utf-8').splitlines()
    pattern = re.compile(r'^ \.output_(\d+) 0x([0-9a-f]+) : SUBALIGN\(1\) \{ KEEP\(\*\(([^)]+)\)\) \} :NONE$')
    entries = [pattern.fullmatch(line) for line in lines if line.startswith(' .output_')]
    if len(entries) != 6266 or any(x is None for x in entries):
        raise ValueError('unexpected linker section list')
    sections = sorted((s for s in linked.sections if s['flags'] & 2 and s['size']), key=lambda s: s['address'])
    if len(sections) != len(entries):
        raise ValueError('linked section count mismatch')
    image = candidate.read_bytes()
    if len(image) != 76800 or sha(image) != '28697eab551bd9b3ca74a69c44db24fc02e07bedbb5bf02380e4bcb1a390ce89':
        raise ValueError('candidate mismatch')
    records, pre, post = [], bytearray(), bytearray()
    for i, (entry, final) in enumerate(zip(entries, sections)):
        index, start, name = int(entry[1]), int(entry[2], 16), entry[3]
        if index != i or final['name'] != '.output_' + str(i) or final['address'] != start or final['type'] != 1:
            raise ValueError('output section mismatch')
        choices = owners[name]
        if len(choices) != 1 or name not in aggregate.byname:
            raise ValueError('ambiguous or missing input section: ' + name)
        unit, obj, section = choices[0]
        prior = obj.data(section)
        agg = aggregate.byname[name]
        result = linked.data(final)
        if prior != aggregate.data(agg) or len(prior) != len(result):
            raise ValueError('input-to-aggregate mismatch: ' + name)
        if image[start - 0x8000:start - 0x8000 + len(result)] != result:
            raise ValueError('linked-to-candidate mismatch: ' + name)
        pre.extend(prior); post.extend(result)
        records.append({'start': start, 'end': start + len(result), 'section': name,
                        'source': unit, 'pre_sha256': sha(prior), 'linked_sha256': sha(result),
                        'relocations': sum(r['owner'] == name for r in obj.relocations)})
    if (len(post) != 73672 or sha(pre) != mapping['selected_prelink_sha256'] or
            sha(post) != mapping['selected_linked_sha256'] or
            any(a['end'] > b['start'] for a, b in zip(records, records[1:]))):
        raise ValueError('selected digest or overlap mismatch')
    totals = collections.Counter()
    for record in records:
        totals[record['source']] += record['end'] - record['start']
    return {'scope': 'selected section ownership only; not raw-byte or semantic coverage',
            'mode': mode, 'sections': len(records), 'bytes': len(post),
            'owners_by_size': [{'source': k, 'bytes': v} for k, v in totals.most_common()],
            'records': records, 'hardware_validated': False, 'flashable_proved': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build', type=Path, help='selected/build directory from build-source-spans.py')
    parser.add_argument('candidate', type=Path)
    parser.add_argument('--mode', choices=('c', 'cpp'), default='c')
    args = parser.parse_args()
    print(json.dumps(audit(args.build, args.mode, args.candidate), indent=2))


if __name__ == '__main__':
    main()
