#!/usr/bin/env python3
"""Pinned, offline symbol diagnostic; deliberately never reports completion."""
import hashlib
import re
import types
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'experiments'
SNAPSHOTS = BASE / 'v4160-105c4-owner-delta-diagnostic-next/run-xguskl1b'
TARGET = 'tsl9_feature_state_records_provider_105c4'
EXPECTED_REFS = [('.text.tsl9_feature_external_10944', 8, 23, 0),
                 ('.text.tsl9_feature_state_records_block_10bde', 6, 23, 0)]
PINS = {'c-original.o': 'a58879219bfd653f73d11e11ddf24feab5ab14929ddc7b83a86534a9069fe62a',
        'c-split.o': '811fb1f953d6ae54b7d1bc2e589cd1f53988b9031eed1494f71a8ccfa32d7fd5',
        'cpp-original.o': 'a58879219bfd653f73d11e11ddf24feab5ab14929ddc7b83a86534a9069fe62a',
        'cpp-split.o': '811fb1f953d6ae54b7d1bc2e589cd1f53988b9031eed1494f71a8ccfa32d7fd5'}
LIMIT = 1024 * 1024


HELPERS = (
    ('owner_decoder', 'v4160-105c4-owner-symbol-reloc-next', 'a956330cee9568e289194e34e2369f6b776519db8046ee26e826281de877fd82'),
    ('synthetic_projection', 'v4160-105c4-symbol-projection-synthetic-next', 'd41ed21092d466ac4fe06ea39226fe5740dbee98d4b8d69c6860086b453799d1'),
)
decoder = projection = None


def load_helpers():
    verified = []
    for name, directory, pin in HELPERS:
        with (BASE / directory / 'check.py').open('rb') as stream:
            raw = stream.read(LIMIT + 1)
        if len(raw) > LIMIT or hashlib.sha256(raw).hexdigest() != pin:
            raise ValueError('helper verification failed')
        verified.append((name, directory, raw))
    modules = []
    for name, directory, raw in verified:
        module = types.ModuleType(name)
        module.__file__ = str(BASE / directory / 'check.py')
        exec(compile(raw, '<verified-helper>', 'exec'), module.__dict__)
        modules.append(module)
    return modules


def read_pinned():
    data = {}
    # Verify all four immutable in-memory copies before decoding any of them.
    for name, pin in PINS.items():
        try:
            with (SNAPSHOTS / name).open('rb') as stream:
                raw = stream.read(LIMIT + 1)
        except OSError:
            raise ValueError(name + ': read failed') from None
        if len(raw) > LIMIT or hashlib.sha256(raw).hexdigest() != pin:
            raise ValueError(name + ': size limit or SHA256 pin mismatch')
        data[name] = raw
    return data


def verify_target(decoded, original):
    records = [s for s in decoded['symbols'] if s['name'] == TARGET]
    expected = (2, 1, 0, 25, 0, 12) if original else (0, 1, 0, 0, 0, 0)
    fields = ('type', 'binding', 'other', 'section', 'value', 'size')
    if len(records) != 1 or tuple(records[0][f] for f in fields) != expected:
        raise ValueError('target missing, duplicated, or changed')
    target = records[0]
    names = decoded['section_names']
    if original and names[25] != '.text.tsl9_feature_state_records_provider_105c4':
        raise ValueError('target section identity changed')
    for source, _, _, _ in EXPECTED_REFS:
        if names.count(source) != 1:
            raise ValueError('incoming source section identity ambiguous')
    refs = sorted((r['source_name'], r['offset'], r['type'], r['addend'])
                  for r in decoded['relocations']
                  if (r['target_table'], r['target_index']) == (target['table'], target['index']))
    if refs != sorted(EXPECTED_REFS):
        raise ValueError('target incoming RELA set changed')
    return target


def analyze(original, split):
    before = verify_target(original, True)
    after = verify_target(split, False)
    a, sa = projection.adapt_decoder(original)
    b, sb = projection.adapt_decoder(split)
    # All identity strings, including section identities, must be safe to publish.
    for name in [s['name'] for s in a + b] + list(sa) + list(sb):
        if not isinstance(name, str) or not re.fullmatch(r'[A-Za-z0-9_.$-]*', name) or '..' in name:
            raise ValueError('unsupported identity')
    left, right = projection.project(a, sa), projection.project(b, sb)
    # Validate the comparator's exact transition, but do not treat it as equivalence.
    old = next(iter(projection.project([before], sa)))
    new = next(iter(projection.project([after], sb)))
    comparison = projection.compare(a, sa, b, sb, (old, new),
                                   policy='synthetic-global-default-func-to-undef-notype')
    left.subtract([old]); right.subtract([new])
    left += projection.Counter(); right += projection.Counter()
    return {'original_symbols': len(a), 'split_symbols': len(b),
            'target_transition_verified': True, 'incoming_refs_verified_each': len(EXPECTED_REFS),
            'comparator_equal_after_target_removal': comparison,
            'original_only_count': sum((left - right).values()),
            'split_only_count': sum((right - left).values()),
            'original_only': sorted((repr(k), v) for k, v in (left - right).items()),
            'split_only': sorted((repr(k), v) for k, v in (right - left).items())}


def main():
    global decoder, projection
    try:
        decoder, projection = load_helpers()
        blobs = read_pinned()
        for mode in ('c', 'cpp'):
            result = analyze(decoder.decode(blobs[mode + '-original.o']),
                             decoder.decode(blobs[mode + '-split.o']))
            print(mode + ': ' + json.dumps(result, ensure_ascii=True))
    except Exception:
        # Never expose parser, filesystem, or helper exception details.
        print('ERROR: verification or analysis failed')
    print('INCOMPLETE: symbol diagnostic only; no relocation, addrsig, ABI, linking, or full BIN equivalence claim.')
    return 1


if __name__ == '__main__':
    sys.exit(main())
