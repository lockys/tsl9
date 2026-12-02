#!/usr/bin/env python3
"""Offline bounded relocation comparison; never approves the overall build."""
import hashlib
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PRIOR = ROOT / 'experiments/v4160-seven-leaf-symbol-identity/identity.py'
PIN = '4dffe2b420afd180d0a8cf25ee4bf1bc165c08cd3178af2d086098d094141dbc'
REF = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
REF_PIN = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
SITE = ('.text.tsl9_events_139d6', 6, 17, 0)
OLD = ('named', 'tsl9_events_external_d754', '.text.tsl9_state_leaf_entry_d754', None, 0, 0, 18, 0)
NEW = ('named', 'tsl9_events_external_d754', '.leaf_d754', None, 0, 0, 18, 0)
UNPLACED = ('named', 'tsl9_events_external_d754', None, 0, 0, 0, 16, 0)
# Only relocation encodings and RISC-V types observed in these inputs are supported.
RELOC_TYPES = {1, 16, 17, 19, 23, 24, 26, 27, 35, 39, 44, 45, 51, 57}
UNSUPPORTED_RELOC_SECTIONS = {9, 19, 0x60000001, 0x60000002, 0x6fffff00}


def require(ok, reason):
    if not ok: raise ValueError(reason)


def identity(raw, pin, reason):
    require(hashlib.sha256(raw).hexdigest() == pin, reason)


def reference(raw):
    identity(raw, REF_PIN, 'reference identity mismatch')
    require(len(raw) == 76800, 'reference size mismatch')
    require(raw[0xd754-0x8000:0xd75a-0x8000] == bytes.fromhex('1385c10f8280'), 'reference D754 bytes mismatch')
    w = int.from_bytes(raw[0x139dc-0x8000:0x139e0-0x8000], 'little')
    imm = ((w >> 31) << 20) | (((w >> 12) & 255) << 12) | (((w >> 20) & 1) << 11) | (((w >> 21) & 1023) << 1)
    if imm & (1 << 20): imm -= 1 << 21
    require(w & 127 == 0x6f and (w >> 7) & 31 == 1 and 0x139dc + imm == 0xd754, 'reference JAL mismatch')


def load():
    raw = PRIOR.read_bytes()
    identity(raw, PIN, 'prior identity diagnostic mismatch')
    ns = {'__file__': str(PRIOR), '__name__': 'pinned_identity'}
    exec(compile(raw, str(PRIOR), 'exec'), ns)
    data, elf = ns['inputs']()
    return ns, data, elf


def checked_snapshot(ns, elf, raw):
    # Inspect section types before the inherited parser silently skips non-RELA.
    require(len(raw) >= 52, 'truncated ELF header')
    shoff = struct.unpack_from('<I', raw, 32)[0]
    entsize, count = struct.unpack_from('<HH', raw, 46)
    require(entsize >= 40 and count > 0 and shoff + entsize * count <= len(raw), 'unsupported section header table')
    for i in range(count):
        typ = struct.unpack_from('<I', raw, shoff + i * entsize + 4)[0]
        require(typ not in UNSUPPORTED_RELOC_SECTIONS, 'unsupported relocation section type: %d' % typ)
    snap = ns['snapshot'](raw, elf)
    for r in snap['relocations']:
        require(r['type'] in RELOC_TYPES, 'unsupported relocation type: %d' % r['type'])
    return snap


def compare(ns, elf, six, seven, variant):
    require(variant in ('aliases', 'unplaced'), 'unsupported variant')
    a, b = (checked_snapshot(ns, elf, raw) for raw in (six, seven))
    for snap, key in ((a, OLD if variant == 'aliases' else UNPLACED),
                      (b, NEW if variant == 'aliases' else UNPLACED)):
        symbols = [s for s in snap['symbols'] if s['name'] == OLD[1]]
        require(len(symbols) == 1 and ns['target_key'](symbols[0]) == key, 'target symbol identity/uniqueness mismatch')
        records = [r for r in snap['relocations'] if r['target']['name'] == OLD[1]]
        require(len(records) == 1 and
                (records[0]['owner'], records[0]['offset'], records[0]['type'], records[0]['addend']) == SITE and
                records[0]['target'] == symbols[0], 'target relocation site/identity/uniqueness mismatch')
    for snap in (a, b):
        require(len({s['table_index'] for s in snap['symbols']}) == 1, 'multiple or missing symbol tables')
    def alloc(snap):
        return {s['name']: (s['type'], s['flags'], s['address'], s['size'], s['alignment'], s['entry_size'], ns['section_bytes'](snap, s))
                for s in snap['sections'] if s['flags'] & 2 and s['name'] not in ns['LEAVES']}
    require(a['flags'] == b['flags'], 'ELF flags mismatch')
    require(alloc(a) == alloc(b), 'nonleaf alloc section metadata/bytes mismatch')
    leaf = [s for s in a['sections'] if s['name'] == OLD[2]]
    require(len(leaf) == 1 and ns['section_bytes'](a, leaf[0]) == '1385c10f8280', 'six leaf bytes mismatch')
    x, y = ns['keys'](a), ns['keys'](b)
    require(x.keys() == y.keys(), 'nonleaf relocation sites mismatch')
    differences = []
    for site in sorted(x):
        if x[site][0] != y[site][0]:
            differences.append((site, x[site][0], y[site][0]))
    expected = [(SITE, OLD, NEW)] if variant == 'aliases' else []
    require(differences == expected, 'unexpected relocation target differences: ' + repr(differences))
    return len(x)


def main():
    report = {'status': 'INCOMPLETE-NOT-APPROVED', 'bounded_relocation_checks_passed': False, 'cases': {}, 'python_optimize': sys.flags.optimize}
    try:
        ns, data, elf = load()
        reference(REF.read_bytes())
        for variant in ('unplaced', 'aliases'):
            for lang in ('c', 'cpp'):
                case = variant + '-' + lang
                try:
                    report['cases'][case] = {'count': compare(ns, elf, data['six-'+case], data['seven-'+case], variant)}
                except Exception as exc:
                    report['cases'][case] = {'error': str(exc)}
        report['bounded_relocation_checks_passed'] = all('count' in c for c in report['cases'].values()) and len(report['cases']) == 4
    except Exception as exc:
        report['load_error'] = str(exc)
    print(json.dumps(report, indent=2, sort_keys=True))
    return 1


if __name__ == '__main__':
    sys.exit(main())
