#!/usr/bin/env python3
"""Build a fail-closed compact selection plan, not a linked-image proof."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import runpy

import aggregate_insert_probe as aggregate

TARGET = '.text.' + aggregate.NAME
LEAF = '.leaf'
MAP_SHA = 'af2aec2d6b88b40c72c4f7ddc1c696630ac65f25462d3173c18d53d140896b4b'


def plan(sections, mapping):
    aggregate.require(mapping['schema'] == 'tsl9-selected-source-layout-compact-v1', 'map schema')
    selected, discarded = [], []
    for sec in sections:
        if not sec['flags'] & 2 or not sec['size']:
            continue
        name, size = sec['name'], sec['size']
        if sec['type'] == 8 or name in mapping['exclude_sections']:
            discarded.append(name)
            continue
        m = re.search(r'_([0-9a-f]+)$', name)
        if name in mapping['exceptions']:
            start = mapping['exceptions'][name]
        elif m:
            start = int(m[1], 16)
        else:
            discarded.append(name)
            continue
        end = start + size
        if not 0x8000 <= start < end <= 0x1ac00:
            discarded.append(name)
            continue
        aggregate.require(all(end <= lo or start >= hi for lo, hi in
                              ((0x14056, 0x14c8a), (0x1a69c, 0x1a6a0))), 'excluded range')
        aggregate.require(re.fullmatch(r'[.A-Za-z0-9_]+', name) is not None, 'unsafe section name')
        selected.append({'name': name, 'start': start, 'size': size})
    selected.sort(key=lambda row: (row['start'], row['name']))
    aggregate.require(len({r['name'] for r in selected}) == len(selected), 'duplicate section name')
    aggregate.require(all(a['start'] + a['size'] <= b['start'] for a, b in zip(selected, selected[1:])), 'overlap')
    targets = [r for r in selected if r['name'] == TARGET]
    aggregate.require(len(targets) == 1 and targets[0]['start'] == 0x105c4 and targets[0]['size'] == 12,
                      'target selection')
    aggregate.require(LEAF not in {s['name'] for s in sections}, 'baseline leaf collision')
    return {'selected': selected, 'discarded_allocated_names': discarded,
            'selected_bytes': sum(s['size'] for s in selected),
            'candidate_rule': {'output_name': TARGET, 'input_name': LEAF, 'start': 0x105c4, 'size': 12}}


def unselected_ranges(selected, reference):
    """Return the complement of sorted selected byte ranges in the pinned BIN view."""
    aggregate.require(len(reference) == 0x12c00, 'reference size')
    cursor = 0x8000
    gaps = []
    for row in selected:
        start, size = row['start'], row['size']
        aggregate.require(size > 0 and cursor <= start < start + size <= 0x1ac00, 'selection order or bounds')
        if cursor < start:
            data = reference[cursor - 0x8000:start - 0x8000]
            gaps.append({'start': cursor, 'end_exclusive': start, 'size': len(data),
                         'sha256': hashlib.sha256(data).hexdigest()})
        cursor = start + size
    if cursor < 0x1ac00:
        data = reference[cursor - 0x8000:]
        gaps.append({'start': cursor, 'end_exclusive': 0x1ac00, 'size': len(data),
                     'sha256': hashlib.sha256(data).hexdigest()})
    aggregate.require(sum(g['size'] for g in gaps) + sum(s['size'] for s in selected) == len(reference),
                      'selection and gaps do not partition reference')
    return gaps


def experiment(baseline):
    aggregate.require(hashlib.sha256(aggregate.PARSER.read_bytes()).hexdigest() == aggregate.PARSER_SHA, 'parser pin')
    layout = aggregate.ROOT / 'src/compact-layout.json'
    raw = layout.read_bytes()
    aggregate.require(hashlib.sha256(raw).hexdigest() == MAP_SHA, 'map pin')
    mapping = json.loads(raw)
    ELF = runpy.run_path(str(aggregate.PARSER))['ELF']
    reference = aggregate.survey.load_helper().snapshot()['bin']
    modes = {}
    for mode in ('c', 'cpp'):
        path = baseline / ('NOT-FLASHABLE-candidate-aliases-' + mode + '.o')
        data = path.read_bytes()
        p = plan(ELF(path).sections, mapping)
        gaps = unselected_ranges(p['selected'], reference)
        modes[mode] = {'baseline_sha256': hashlib.sha256(data).hexdigest(), **p,
                       'unselected_reference_bytes': sum(g['size'] for g in gaps),
                       'unselected_ranges': gaps}
    return {'passed': False, 'status': 'PLAN_ONLY_FAIL_CLOSED', 'modes': modes,
            'limitations': ['baseline objects trusted', 'no candidate placement or link performed',
                            'excluded and unselected sections are not verified',
                            'not firmware or hardware evidence']}


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--baseline', type=Path, required=True)
    args = p.parse_args()
    try:
        print(json.dumps(experiment(args.baseline), indent=2))
    except (OSError, ValueError, KeyError) as exc:
        print(json.dumps({'passed': False, 'error': str(exc)}))
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
