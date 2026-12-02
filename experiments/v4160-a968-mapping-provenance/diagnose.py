#!/usr/bin/env python3
"""Offline symbol-order evidence, not proof of linker provenance."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / 'experiments/v4160-a968-pic-aggregate/run-01/aggregate'
BASE = ROOT / 'experiments/v4160-a968-prelink-diff/objects'
PARSER = ROOT / 'experiments/v4160-a968-pic-aggregate/run-01/tree/src/native/tx_candidate/postpass/elf32.py'
PIN = '00a231e3bbd881a9961c12fefd15565364cd813250a46a7b20851a6b9f3a2141'
EXPECTED = {'c': ('71afed0ea744a7f5c778382874390d69a89060b360d118d27f57ec104ebfe3a0', '3ff8492dc76b909abcf5b524611f57b286add9e1ed42f290f0f47daa1db66cc1'), 'cpp': ('ca917c3e188a53315fd38b1a39a180fb01d857d10611432f95c2d1a0263c5f3a', '8663bfc783d22086633491be286525c33c94b5f253f28e0e13cbd850026c80d8')}


def digest(b):
    return hashlib.sha256(b).hexdigest()


def load_parser():
    raw = PARSER.read_bytes()
    if digest(raw) != PIN:
        raise ValueError('parser pin mismatch')
    ns = {'__name__': '_elf32', '__file__': str(PARSER)}
    exec(compile(raw, str(PARSER), 'exec'), ns)
    return ns['ELF']


def section(e, s):
    i = s['index']
    if i == 0xfff1:
        return 'SPECIAL:ABS'
    if i == 0:
        return 'SPECIAL:UND'
    if i >= len(e.sections) or i >= 0xff00:
        raise ValueError('unsupported section index')
    return 'SECTION:' + e.sections[i]['name']


def records(e):
    result = []
    file = None
    for ordinal, s in enumerate(e.symbols):
        if s['info'] == 4 and s['index'] == 0xfff1:
            file = s['name']
        if re.fullmatch(r'\$[dx]\.\d+', s['name']):
            result.append({'ordinal': ordinal, 'preceding_file': file, 'name': s['name'],
                           'section': section(e, s), 'value': s['value'], 'size': s['size'],
                           'info': s['info'], 'other': s['other']})
    return result


def key(r):
    return tuple(r[x] for x in ('name', 'section', 'value', 'size', 'info', 'other'))


def report():
    ELF = load_parser()
    result = {'scope': 'Observed symbol order and counts only; preceding FILE is context, not proven ownership. No linking or firmware execution.',
              'baseline_constituents': 'not retained; unique input attribution unknown',
              'trust': 'Local parser and object hashes are change detectors, not authenticated provenance. Constituent and unplaced hashes are observations only.', 'modes': {}}
    for mode in ('c', 'cpp'):
        name = 'NOT-FLASHABLE-candidate-aliases-' + mode + '.o'
        paths = [BASE / name, RUN / name, RUN / ('NOT-FLASHABLE-unplaced-' + mode + '.o')]
        objects = [ELF(p) for p in paths]
        if tuple(digest(e.raw) for e in objects[:2]) != EXPECTED[mode]:
            raise ValueError('aggregate hash mismatch: ' + mode)
        ordered = [records(e) for e in objects]
        counts = [Counter(map(key, x)) for x in ordered[:2]]
        deltas = [counts[0] - counts[1], counts[1] - counts[0]]
        # Exactly the six ABS and comment delta entries left unpaired by symbol_analysis.
        rows = []
        for side, delta in enumerate(deltas):
            for k, n in sorted(delta.items()):
                if k[1] not in ('SPECIAL:ABS', 'SECTION:.comment') or not k[0].startswith('$d.'):
                    continue
                rows.append({'direction': ('removed', 'added')[side], 'count': n,
                             'occurrences': [r for r in ordered[side] if key(r) == k],
                             'constituent_object': None, 'reason': 'order and FILE context alone do not uniquely prove input ownership'})
        constituents = []
        # Inspect every saved compiled input, not just the two plausible files. Localized
        # objects replace unit.o for two units in the recorded build.
        for unit in sorted((RUN / mode).iterdir()):
            if not unit.is_dir():
                continue
            p = unit / ('localized.o' if (unit / 'localized.o').exists() else 'unit.o')
            if not p.exists():
                raise ValueError('missing constituent: ' + str(p))
            e = ELF(p)
            constituents.append({'object': p.relative_to(ROOT).as_posix(), 'sha256': digest(e.raw), 'mappings': records(e)})
        p = RUN / ('NOT-FLASHABLE-tx-composite-' + mode + '.o')
        e = ELF(p)
        constituents.append({'object': p.relative_to(ROOT).as_posix(), 'sha256': digest(e.raw), 'mappings': records(e)})
        result['modes'][mode] = {'objects': [{'path': str(p.relative_to(ROOT)), 'sha256': digest(e.raw), 'mapping_order': rs} for p, e, rs in zip(paths, objects, ordered)],
                                 'six_delta_rows': rows, 'saved_constituents': constituents,
                                 'limitations': 'Saved inputs are observations, not authenticated build inputs; FILE markers are not ownership records. TX composite is a separate input. Baseline intermediates absent. Suffixes and order are not guaranteed stable across builds/toolchains.'}
    return result


if __name__ == '__main__':
    print(json.dumps(report(), indent=2))
