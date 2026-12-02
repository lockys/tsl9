#!/usr/bin/env python3
"""Bounded static inventory of four pinned ELF snapshots; not a comparator."""
import collections
import hashlib
import json
import pathlib
import struct
import sys
import types

ROOT = pathlib.Path(__file__).resolve().parents[2]
HELPER = ROOT / 'experiments/v4160-105c4-owner-symbol-reloc-next/check.py'
HELPER_HASH = 'a956330cee9568e289194e34e2369f6b776519db8046ee26e826281de877fd82'
SNAPSHOTS = ROOT / 'experiments/v4160-105c4-owner-delta-diagnostic-next/run-xguskl1b'
PINS = {
    'c-original.o': 'a58879219bfd653f73d11e11ddf24feab5ab14929ddc7b83a86534a9069fe62a',
    'c-split.o': '811fb1f953d6ae54b7d1bc2e589cd1f53988b9031eed1494f71a8ccfa32d7fd5',
    'cpp-original.o': 'a58879219bfd653f73d11e11ddf24feab5ab14929ddc7b83a86534a9069fe62a',
    'cpp-split.o': '811fb1f953d6ae54b7d1bc2e589cd1f53988b9031eed1494f71a8ccfa32d7fd5',
}
TARGET = '.text.tsl9_feature_state_records_provider_105c4'
MAX_BYTES = 1024 * 1024

class Invalid(ValueError):
    pass

def read_pinned(path, digest):
    with path.open('rb') as stream:
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES or hashlib.sha256(data).hexdigest() != digest:
        raise Invalid('input rejected')
    return data

def load_helper(path=HELPER):
    data = read_pinned(path, HELPER_HASH)
    module = types.ModuleType('reviewed_decoder')
    module.__file__ = '<verified-decoder>'
    exec(compile(data, '<verified-decoder>', 'exec'), module.__dict__)
    return module

def counts(values):
    return dict(sorted(collections.Counter(str(v) for v in values).items()))

def inventory(data, decoder):
    # check_envelope returns only the validated section count, not section metadata.
    n = decoder.check_envelope(data)
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
    sections = [struct.unpack_from('<10I', data, h[6] + 40*i) for i in range(n)]
    decoded = decoder.decode(data)
    names, symbols, relocs = (decoded[k] for k in ('section_names', 'symbols', 'relocations'))
    name_counts = collections.Counter(names)
    provider = {i for i, name in enumerate(names) if name == TARGET}
    special = [s['section'] for s in symbols if s['section'] == 0 or s['section'] >= 0xff00]
    return {
        'section_count': n,
        'section_types': counts(s[1] for s in sections),
        'symbol_table_count': sum(s[1] == 2 for s in sections),
        'rela_section_count': sum(s[1] == 4 for s in sections),
        'duplicate_section_name_groups': sum(v > 1 for v in name_counts.values()),
        'duplicate_section_name_multiplicities': counts(v for v in name_counts.values() if v > 1),
        'provider_section_count': len(provider),
        'symbol_count': len(symbols),
        'null_symbols': sum(s['index'] == 0 for s in symbols),
        'unnamed_non_null_symbols': sum(s['index'] != 0 and not s['name'] for s in symbols),
        'symbol_bindings': counts(s['binding'] for s in symbols),
        'symbol_types': counts(s['type'] for s in symbols),
        'symbol_other_bytes': counts(s['other'] for s in symbols),
        'symbol_special_indexes': counts(special),
        'relocation_count': len(relocs),
        'rela_types': counts(r['type'] for r in relocs),
        'relocations_to_null_symbol': sum(r['target_index'] == 0 for r in relocs),
        'relocations_from_provider_section': sum(r['source'] in provider for r in relocs),
        'relocations_to_provider_section': sum(r['target']['section'] in provider for r in relocs),
        'provider_targets_by_source_type_section_symbol': counts(
            sections[r['source']][1] for r in relocs
            if r['target']['section'] in provider and r['target']['type'] == 3),
        'provider_targets_by_source_type_other_symbol': counts(
            sections[r['source']][1] for r in relocs
            if r['target']['section'] in provider and r['target']['type'] != 3),
        'relocations_to_undefined_symbol': sum(r['target']['section'] == 0 for r in relocs),
    }

def main():
    try:
        decoder = load_helper()
        # Validate all snapshots before decoding any of them.
        data = {name: read_pinned(SNAPSHOTS / name, digest) for name, digest in PINS.items()}
        result = {name: inventory(blob, decoder) for name, blob in data.items()}
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0
    except Exception:
        print('ERROR: inventory input or decoding rejected', file=sys.stderr)
        return 1

if __name__ == '__main__':
    sys.exit(main())
