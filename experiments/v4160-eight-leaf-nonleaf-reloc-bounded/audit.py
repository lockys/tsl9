#!/usr/bin/env python3
"""Bounded offline relocation comparison; no build or firmware approval."""
import collections
import hashlib
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PRIOR = ROOT / 'experiments/v4160-eight-leaf-symbol-delta/audit.py'
PRIOR_PIN = '4433ae3053d51e29fbfa5234f6829dc2e84d082aeddd27ca80ff9940591fdee7'
TARGET = '.text.tsl9_state_leaf_entry_10408'
ALLOWED_TYPES = {1, 16, 17, 19, 23, 24, 25, 26, 27, 35, 39, 44, 45, 51, 57}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def load():
    raw = PRIOR.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == PRIOR_PIN, 'prior audit pin mismatch')
    ns = {'__file__': str(PRIOR), '__name__': 'prior_audit'}
    exec(compile(raw, str(PRIOR), 'exec'), ns)
    return ns['load']()


def project(ns, elf, raw):
    # Check unsupported section forms before the inherited parser can ignore them.
    require(len(raw) >= 52 and raw[:7] == b'\x7fELF\x01\x01\x01', 'expected ELF32 little endian')
    require(struct.unpack_from('<HHI', raw, 16) == (1, 243, 1), 'expected RISC-V ET_REL')
    shoff = struct.unpack_from('<I', raw, 32)[0]
    entsize, count = struct.unpack_from('<HH', raw, 46)
    require(entsize == 40 and count > 0 and shoff + count * entsize <= len(raw), 'invalid section table')
    headers = [struct.unpack_from('<10I', raw, shoff + i * 40) for i in range(count)]
    require(sum(h[1] == 2 for h in headers) == 1, 'expected exactly one symbol table')
    require(not any(h[1] in (9, 11, 18, 19) for h in headers), 'unsupported REL or symbol table form')
    for h in headers:
        if h[1] != 8:
            require(h[4] + h[5] <= len(raw), 'section out of bounds')
        if h[1] == 2:
            require(h[9] == 16 and h[5] % 16 == 0 and h[6] < count and headers[h[6]][1] == 3, 'invalid symbol table')
        if h[1] == 4:
            require(h[9] == 12 and h[5] % 12 == 0 and h[6] < count and headers[h[6]][1] == 2 and 0 < h[7] < count, 'invalid RELA links or size')
    snap = ns['snapshot'](raw, elf)
    for r in snap['relocations']:
        if r['owner'] == TARGET:
            continue
        owner = snap['sections'][r['sh_info']]
        require(r['offset'] < owner['size'], 'relocation offset outside owner')
        require(r['type'] in ALLOWED_TYPES, 'unsupported relocation type')
        s = r['target']
        require(s['shndx'] < 0xff00, 'unsupported special symbol index')
        require(r['sh_link'] == s['table_index'] and r['symbol_index'] == s['symbol_index'], 'relocation symtab link/index mismatch')
    # Existing implementation validates duplicate sites, target uniqueness and LO anchors.
    ns['keys'].__globals__['LEAVES'] = {TARGET}
    records = ns['keys'](snap)
    out, indices = [], []
    for site, (target, r) in records.items():
        owner = snap['sections'][r['sh_info']]
        out.append(((owner['name'], owner['type'], owner['flags'], owner['alignment']), site[1:], target))
        indices.append((r['section_name'], r['index'], r['sh_link'], r['symbol_index']))
    out.sort(key=repr)
    indices.sort()
    return out, indices


def valid_counts(value):
    return isinstance(value, list) and len(value) == 2 and all(type(n) is int and n >= 0 for n in value)


def compare(ns, elf, old, new, policy):
    require(valid_counts(policy['counts']), 'invalid policy counts')
    a, ai = project(ns, elf, old)
    b, bi = project(ns, elf, new)
    require([len(a), len(b)] == policy['counts'], 'relocation count mismatch')
    require(a == b, 'nonleaf relocation projection mismatch')
    return {'count': len(a), 'projection_sha256': digest(a), 'seven_indices': ai, 'eight_indices': bi}


def main():
    report = {'overall': False, 'bounded_projection_passed': False, 'cases': {}, 'python_optimize': sys.flags.optimize}
    try:
        policy = json.loads(Path(__file__).with_name('policy.json').read_text(encoding='utf-8'))
        artifact = ROOT / policy['prior_artifact']
        raw = artifact.read_bytes()
        require(hashlib.sha256(raw).hexdigest() == policy['prior_sha256'], 'prior artifact pin mismatch')
        prior = json.loads(raw)
        ns, elf, objects = load()
        for name, expected in policy['cases'].items():
            old = prior['cases'][name]
            require(valid_counts(expected['counts']) and valid_counts(old['counts']['relocations_non_10408']) and old['counts']['relocations_non_10408'] == expected['counts'] and digest(old['relocations_non_10408']) == expected['delta_sha256'], 'prior policy mismatch: ' + name)
            try:
                report['cases'][name] = compare(ns, elf, objects['seven', name], objects['eight', name], expected)
            except Exception as exc:
                report['cases'][name] = {'error': str(exc)}
        report['bounded_projection_passed'] = all('error' not in c for c in report['cases'].values()) and len(report['cases']) == 4
    except Exception as exc:
        report['error'] = str(exc)
    print(json.dumps(report, sort_keys=True))
    return 1


if __name__ == '__main__':
    sys.exit(main())
