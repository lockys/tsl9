#!/usr/bin/env python3
"""Conservative static RELA projection over pinned, independently inventoried objects."""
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
PINS = {'c-original.o': 'a58879219bfd653f73d11e11ddf24feab5ab14929ddc7b83a86534a9069fe62a',
        'c-split.o': '811fb1f953d6ae54b7d1bc2e589cd1f53988b9031eed1494f71a8ccfa32d7fd5',
        'cpp-original.o': 'a58879219bfd653f73d11e11ddf24feab5ab14929ddc7b83a86534a9069fe62a',
        'cpp-split.o': '811fb1f953d6ae54b7d1bc2e589cd1f53988b9031eed1494f71a8ccfa32d7fd5'}
TARGET = 'tsl9_feature_state_records_provider_105c4'
TARGET_SECTION = '.text.' + TARGET
WIDTHS = {16: 4, 17: 4, 23: 4, 24: 4, 44: 2, 45: 2}
MAX_BYTES = 1024 * 1024


def read_pinned(path, digest):
    with path.open('rb') as f:
        data = f.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES or hashlib.sha256(data).hexdigest() != digest:
        raise ValueError('pin or size')
    return data


def load_decoder():
    data = read_pinned(HELPER, HELPER_HASH)
    module = types.ModuleType('verified_decoder')
    module.__file__ = '<verified-decoder>'
    exec(compile(data, '<verified-decoder>', 'exec'), module.__dict__)
    return module


def adapt(data, decoder):
    n = decoder.check_envelope(data)
    header = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
    sections = [struct.unpack_from('<10I', data, header[6] + 40*i) for i in range(n)]
    decoded = decoder.decode(data)
    return decoded, sections


def project(decoded, sections, side):
    """Return (multiset, numeric rejection counts). Never return partial success."""
    errors = collections.Counter()
    result = collections.Counter()
    names, symbols, relocs = (decoded[k] for k in ('section_names', 'symbols', 'relocations'))
    if side not in ('original', 'split') or len(names) != len(sections):
        return result, collections.Counter({'invalid_model': 1})
    # Group signatures and membership are not represented by the projection.
    # Reject group headers even when their flags or membership are inconsistent.
    errors['unsupported_group_sections'] = sum(h[1] == 17 for h in sections)
    errors['unsupported_group_flags'] = sum(bool(h[2] & 0x200) for h in sections)
    # ET_REL section addresses are not modeled; reject rather than equate them.
    errors['unsupported_section_addresses'] = sum(h[3] != 0 for h in sections)
    name_counts = collections.Counter(names)
    # Null section is the sole acceptable unnamed section.
    errors['ambiguous_source_names'] = sum(1 for r in relocs if not names[r['source']] or name_counts[names[r['source']]] != 1)
    def section_identity(index):
        h = sections[index]
        # Nonzero link/info semantics are not modeled; never compare raw indices.
        if h[6] or h[7]:
            errors['unsupported_section_link_info'] += 1
        return (names[index], h[1], h[2], h[8], h[5], h[9])

    identities = {}
    records = {}
    seen_identities = {}
    target_count = 0
    mapping_count = 0
    expected_sections = 1 if side == 'original' else 0
    if name_counts[TARGET_SECTION] != expected_sections:
        errors['provider_section_count_mismatch'] += 1
    elif side == 'original' and section_identity(names.index(TARGET_SECTION)) != (TARGET_SECTION, 1, 6, 2, 12, 0):
        errors['provider_section_metadata'] += 1
    for s in symbols:
        key = (s['table'], s['index'])
        if key in identities:
            errors['duplicate_symbol_indices'] += 1
        records[key] = s
        sec = s['section']
        null = s['index'] == 0
        invalid = False
        if null:
            if any((s['name'], s['binding'], s['type'], s['other'], sec, s['value'], s['size'])):
                errors['invalid_null_symbols'] += 1
                invalid = True
            location = ('NULL',)
        else:
            if not s['name'] or s['binding'] not in (0, 1, 2) or s['type'] not in (0, 1, 2, 3, 4) or s['other'] != 0:
                errors['unsupported_symbol_metadata'] += 1
                invalid = True
            if sec == 0:
                location = ('UND',)
                if s['value'] != 0 or s['size'] != 0:
                    errors['unsupported_undefined_symbols'] += 1
                    invalid = True
            elif sec == 0xfff1:
                location = ('ABS', s['value'])
                # Only the ELF file symbol is witnessed and supported as ABS.
                if not (s['binding'] == 0 and s['type'] == 4 and s['value'] == 0 and s['size'] == 0):
                    errors['unsupported_abs_symbols'] += 1
                    invalid = True
            elif sec >= 0xff00 or sec < 1 or sec >= len(sections):
                errors['unsupported_special_or_section_index'] += 1
                location = ('invalid',)
                invalid = True
            else:
                location = ('section', section_identity(sec), s['value'])
                if not names[sec] or name_counts[names[sec]] != 1:
                    errors['ambiguous_symbol_sections'] += 1
                    invalid = True
                if s['value'] > sections[sec][5] or s['size'] > sections[sec][5] - s['value']:
                    errors['symbol_bounds'] += 1
                    invalid = True
        identity = (s['name'], s['binding'], s['type'], s['other'], location, s['size'])
        if sec > 0 and sec < len(names) and names[sec] == TARGET_SECTION and s['name'] != TARGET:
            if identity == ('$x.13', 0, 0, 0, ('section', section_identity(sec), 0), 0) and side == 'original':
                mapping_count += 1
            else:
                errors['unsupported_provider_symbols'] += 1
                invalid = True
        if s['name'] == TARGET:
            target_count += 1
            expected = (TARGET, 1, 2, 0, ('section', section_identity(sec), 0), 12) if side == 'original' and 0 < sec < len(names) and names[sec] == TARGET_SECTION else (TARGET, 1, 0, 0, ('UND',), 0) if side == 'split' else None
            if identity != expected:
                errors['target_metadata'] += 1
                invalid = True
            identity = ('controlled-target', TARGET)
        if not null and not invalid:
            if identity in seen_identities and seen_identities[identity] != key:
                errors['duplicate_symbol_identity'] += 1
            seen_identities[identity] = key
        identities[key] = None if invalid else identity
    if mapping_count != (1 if side == 'original' else 0):
        errors['provider_mapping_count_mismatch'] += 1
    if target_count != 1:
        errors['target_symbol_count_mismatch'] = abs(target_count - 1)
    sites = collections.Counter((r['source'], r['offset']) for r in relocs)
    errors['duplicate_relocation_sites'] = sum(count - 1 for count in sites.values() if count > 1)
    ranges = collections.defaultdict(list)
    for r in relocs:
        src = r['source']
        typ = r['type']
        if typ in WIDTHS and r['offset'] >= 0:
            ranges[src].append((r['offset'], r['offset'] + WIDTHS[typ]))
        if typ not in WIDTHS:
            errors['unsupported_relocation_type'] += 1
        elif r['offset'] < 0 or r['offset'] + WIDTHS[typ] > sections[src][5]:
            errors['relocation_bounds'] += 1
        key = (r['target_table'], r['target_index'])
        identity = identities.get(key)
        if r['target_index'] == 0:
            errors['null_relocation_targets'] += 1
        elif identity is None or r['target'] != records.get(key):
            errors['invalid_relocation_targets'] += 1
        elif identity == ('controlled-target', TARGET) and (typ != 23 or r['addend'] != 0):
            errors['unsupported_provider_relocations'] += 1
        if identity is not None:
            result[(section_identity(src), r['offset'], typ, r['addend'], identity)] += 1
    for intervals in ranges.values():
        end = -1
        for start, stop in sorted(intervals):
            if start < end:
                errors['overlapping_relocation_ranges'] += 1
            end = max(end, stop)
    return result, +errors


def main():
    try:
        decoder = load_decoder()
        blobs = {name: read_pinned(SNAPSHOTS / name, pin) for name, pin in PINS.items()}
        projections = {}
        report = {}
        for name, blob in blobs.items():
            decoded, sections = adapt(blob, decoder)
            projection, errors = project(decoded, sections, 'original' if '-original.' in name else 'split')
            projections[name] = projection
            report[name] = {'relocations': len(decoded['relocations']), 'projected': sum(projection.values()), 'unsupported': dict(sorted(errors.items()))}
        for prefix in ('c', 'cpp'):
            a, b = prefix + '-original.o', prefix + '-split.o'
            if report[a]['unsupported'] or report[b]['unsupported'] or report[a]['relocations'] != 115 or report[b]['relocations'] != 115:
                status = 'INCOMPLETE'
                differences = None
            else:
                differences = {'original_only': sum((projections[a] - projections[b]).values()), 'split_only': sum((projections[b] - projections[a]).values())}
                status = 'MATCH' if not any(differences.values()) else 'DIFFERENT'
            report[prefix] = {'status': status, 'differences': differences}
        print(json.dumps(report, indent=2, sort_keys=True))
        return 0 if all(report[p]['status'] == 'MATCH' for p in ('c', 'cpp')) else 1
    except Exception:
        print('INCOMPLETE: pinned input or decoder rejected', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
