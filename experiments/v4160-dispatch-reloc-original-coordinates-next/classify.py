#!/usr/bin/env python3
"""Conditional original-coordinate arithmetic over a fresh inventory JSON."""
import argparse
from collections import Counter, defaultdict
import json
import sys

LO, HI = 0x8a56, 0x8b6e
MAX = 0xffffffff
KINDS = {16: ('R_RISCV_BRANCH', 4, -4096, 4094),
         17: ('R_RISCV_JAL', 4, -1048576, 1048574),
         44: ('R_RISCV_RVC_BRANCH', 2, -256, 254),
         45: ('R_RISCV_RVC_JUMP', 2, -2048, 2046)}


def uint(x):
    return type(x) is int and 0 <= x <= MAX


def classify(fragment, row, witnesses):
    result = {'fragment': fragment, 'relocation': row, 'S': None, 'A': None,
              'P': None, 'target': None, 'displacement': None,
              'condition_flags': {}, 'tx_membership': 'unknown', 'reason': None}
    flags = result['condition_flags']
    def fail(reason):
        result['reason'] = reason
        return result
    if not isinstance(fragment, dict) or not isinstance(row, dict):
        return fail('malformed record')
    typ = row.get('type')
    if type(typ) is not int or typ not in KINDS:
        return fail('unsupported relocation type')
    name, width, low, high = KINDS[typ]
    result['relocation_kind'] = name
    start, size, section = (fragment.get(k) for k in ('start', 'size', 'section'))
    off, add, sym = (row.get(k) for k in ('offset', 'addend', 'symbol'))
    if not (uint(start) and uint(size) and size > 0 and start + size <= MAX + 1
            and isinstance(section, str) and section and uint(off)
            and off + width <= size and row.get('owner') == section
            and type(add) is int and -(1 << 31) <= add < (1 << 31)
            and isinstance(sym, dict)):
        return fail('missing or invalid fragment, owner, offset or addend')
    result['A'] = add
    p = start + off
    if not uint(p) or p % 2:
        return fail('invalid P')
    result['P'] = p
    if not (isinstance(sym.get('name'), str) and uint(sym.get('value'))
            and uint(sym.get('size')) and type(sym.get('info')) is int
            and 0 <= sym['info'] <= 255 and type(sym.get('other')) is int
            and 0 <= sym['other'] <= 255 and type(sym.get('index')) is int):
        return fail('missing or invalid symbol fields')
    if 'witness_address' not in row or type(row.get('matches_witness_name')) is not bool:
        return fail('missing witness fields')
    if sym['info'] >> 4 == 0:
        return fail('local symbol section mapping not independently verified')
    elif sym['info'] == 16 and sym['index'] == 0 and sym['value'] == 0 and sym['name']:
        witness = row.get('witness_address')
        if row.get('matches_witness_name') is not True or not uint(witness):
            return fail('missing or invalid independent witness')
        if witnesses.get(sym['name']) != witness:
            return fail('inconsistent witness across records or profiles')
        s = witness
        flags['symbol_basis'] = 'independent_link_witness_numeric_value'
    else:
        return fail('unsupported symbol binding or section')
    if type(row.get('matches_tx_symbol_name')) is not bool:
        return fail('missing name-match flag')
    if not uint(s):
        return fail('S overflow')
    result['S'] = s
    target = s + add
    if not uint(target):
        return fail('target overflow')
    displacement = target - p
    flags['target_aligned_2'] = target % 2 == 0
    flags['displacement_in_range'] = low <= displacement <= high
    flags['displacement_aligned_2'] = displacement % 2 == 0
    if not all(flags[k] for k in ('target_aligned_2', 'displacement_in_range', 'displacement_aligned_2')):
        return fail('unencodable displacement')
    result['target'] = target
    result['displacement'] = displacement
    result['tx_membership'] = 'inside' if LO <= target < HI else 'outside'
    result['reason'] = 'conditional original-coordinate arithmetic only'
    return result


def project(data):
    if not isinstance(data, dict) or data.get('status') != 'FRESH_OBJECT_INVENTORY_ONLY' or data.get('passed') is not False:
        raise ValueError('not a completed fresh-object inventory')
    profiles = data.get('profiles')
    if not isinstance(profiles, dict) or set(profiles) != {'c', 'cpp'}:
        raise ValueError('missing C/C++ profiles')
    values = defaultdict(set)
    for profile in profiles.values():
        if not isinstance(profile, dict) or not isinstance(profile.get('fragments'), list) or not profile['fragments']:
            raise ValueError('missing fragments')
        for f in profile['fragments']:
            if not isinstance(f, dict) or not isinstance(f.get('witness_relocations'), list):
                raise ValueError('missing relocation list')
            for r in f['witness_relocations']:
                if isinstance(r, dict) and isinstance(r.get('symbol'), dict):
                    sym = r['symbol']
                    if sym.get('index') == 0 and isinstance(sym.get('name'), str) and sym['name']:
                        # Invalid or missing values participate in conflict detection.
                        v = r.get('witness_address')
                        values[sym['name']].add(v if type(v) in (int, str, type(None), bool) else '<invalid>')
    witnesses = {n: next(iter(v)) for n, v in values.items() if len(v) == 1 and uint(next(iter(v)))}
    out = {}
    for mode, profile in profiles.items():
        rows = []
        for f in profile['fragments']:
            metadata = {k: f.get(k) for k in ('start', 'size', 'section', 'sha256')}
            rows.extend(classify(metadata, r, witnesses) for r in f['witness_relocations'])
        out[mode] = {'counts': dict(Counter(r['tx_membership'] for r in rows)), 'records': rows}
    return {'status': 'CONDITIONAL_NUMERIC_COORDINATES_ONLY', 'tx_window': [LO, HI],
            'inventory_completeness': 'unverified',
            'limitations': ['Fragment and relocation list completeness is unverified, including for empty or reduced lists; zero unknown does not establish coverage.', 'Witness values are reported independent-link numerical observations, not authenticated by this JSON; consistency checks cannot detect coherent tampering.', 'No provider binding, placed graph, integration, runtime or complete control-flow coverage is established.'],
            'profiles': out}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('input', help='fresh inventory JSON')
    args = parser.parse_args()
    try:
        with open(args.input, encoding='utf-8') as f:
            data = json.load(f)
        print(json.dumps(project(data), indent=2))
        return 0
    except (ValueError, OSError, TypeError) as exc:
        print(json.dumps({'status': 'INCOMPLETE_FAIL_CLOSED', 'error': str(exc)}))
        return 1


if __name__ == '__main__':
    sys.exit(main())
