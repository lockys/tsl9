#!/usr/bin/env python3
"""Read-only ELF aggregate audit. JSON on stdout, nonzero on any failure."""
import copy
import hashlib
import json
from pathlib import Path
import runpy
import struct
import sys

HERE = Path(__file__).resolve().parent
RUN = HERE / 'run-01'
BASE = HERE.parent / 'v4160-a968-prelink-diff/objects'
ELF = runpy.run_path(str(RUN / 'tree/src/native/tx_candidate/postpass/elf32.py'))['ELF']
PINS = {'c': '71afed0ea744a7f5c778382874390d69a89060b360d118d27f57ec104ebfe3a0',
        'cpp': 'ca917c3e188a53315fd38b1a39a180fb01d857d10611432f95c2d1a0263c5f3a'}
LEAF = 'tsl9_state_leaf_entry_a968'
SEC = '.text.' + LEAF
CALLERS = {'.text.tsl9_state_leaf_entry_b082': 4,
           '.text.tsl9_callback_flow_block_13414': 20,
           '.text.tsl9_runtime_service_links_block_e0f0': 0}

def sym_section(e, s):
    return 'UND' if s['index'] == 0 else e.sections[s['index']]['name'] if s['index'] < len(e.sections) else hex(s['index'])

def relocs(e, name):
    return sorted((r['offset'], r['type'], r['symbol']['name'], sym_section(e, r['symbol']), r['symbol']['value'], r['addend']) for r in e.relocations if r['owner'] == name)

def sections(e):
    ss = [s for s in e.sections if s['flags'] & 2 and s['size']]
    if len({s['name'] for s in ss}) != len(ss):
        raise ValueError('duplicate nonempty alloc section name')
    return {s['name']: s for s in ss}

def check(old, new):
    errors, differences = [], []
    def require(cond, msg):
        if not cond: errors.append(msg)
    leafs = [s for s in new.symbols if s['name'] == LEAF and s['index'] != 0]
    require(len(leafs) == 1, 'leaf definition count')
    if len(leafs) == 1:
        s = leafs[0]
        require(sym_section(new, s) == SEC and s['info'] == 0x12 and s['value'] == 0 and s['size'] == 14, 'leaf definition attributes/owner')
    sm = sections(new)
    require(SEC in sm and sm[SEC]['type'] == 1 and sm[SEC]['flags'] == 6 and sm[SEC]['size'] == 14, 'leaf executable section attributes')
    states = [s for s in new.symbols if s['name'] == 'state_byte']
    require(len(states) == 1 and states[0]['index'] == 0 and states[0]['info'] == 0x10 and states[0]['other'] == 2, 'state_byte hidden undefined')
    calls = [(r['owner'], r['offset'], r['type'], r['addend']) for r in new.relocations if r['symbol']['name'] == LEAF]
    require(sorted(calls) == sorted((k, v, 17, 0) for k, v in CALLERS.items()), 'three caller JAL relocations')
    for owner, offset in CALLERS.items():
        section = sm.get(owner)
        require(section is not None and section['flags'] & 4 and section['type'] == 1 and offset + 4 <= section['size'] and int.from_bytes(new.data(section)[offset:offset+4], 'little') & 127 == 0x6f, 'caller executable JAL instruction: ' + owner)
    for r in new.relocations:
        if r['symbol']['name'] == LEAF:
            require(len(leafs) == 1 and r['symbol'] == leafs[0], 'caller target is leaf definition')
    expected_rel = [(0, 23, 'state_byte', 'UND', 0, 0), (4, 24, '.Lpcrel_hi0', SEC, 0, 0)]
    require(relocs(new, SEC) == expected_rel, 'leaf PIC HI/LO pair; no relax/GOT')
    # LO references the label at the HI site in the same section, not state_byte.
    if SEC in sm:
        require(new.data(sm[SEC]).hex() == '17050000034505003335a0008280', 'leaf PIC instruction bytes')
    om = sections(old)
    for name in sorted(om.keys() | sm.keys()):
        a, b = om.get(name), sm.get(name)
        def view(e, s):
            if s is None: return None
            return {'size': s['size'], 'type': s['type'], 'flags': s['flags'],
                    'bytes': None if s['type'] == 8 else e.data(s).hex(), 'relocations': relocs(e, name)}
        av, bv = view(old, a), view(new, b)
        if av != bv:
            differences.append({'section': name, 'baseline': av, 'actual': bv})
            permitted = name == SEC and av == {'size': 14, 'type': 1, 'flags': 6, 'bytes': '17150020034595563335a0008280', 'relocations': []} and bv == {'size': 14, 'type': 1, 'flags': 6, 'bytes': '17050000034505003335a0008280', 'relocations': expected_rel}
            require(permitted, 'unexpected section difference: ' + name)
    require(any(d['section'] == SEC for d in differences), 'expected leaf difference missing')
    return errors, differences

def mutations(old, new):
    tests = []
    def test(name, reason, change):
        e = copy.deepcopy(new)
        change(e)
        errors, _ = check(old, e)
        tests.append({'mutation': name, 'expected_reason': reason, 'passed': any(reason in x for x in errors), 'errors': errors})
    test('duplicate leaf', 'leaf definition count', lambda e: e.symbols.append(copy.deepcopy(next(s for s in e.symbols if s['name'] == LEAF))))
    test('wrong caller relocation', 'three caller JAL relocations', lambda e: next(r for r in e.relocations if r['symbol']['name'] == LEAF).__setitem__('type', 18))
    test('state visibility', 'state_byte hidden undefined', lambda e: next(s for s in e.symbols if s['name'] == 'state_byte').__setitem__('other', 0))
    test('broken LO anchor', 'leaf PIC HI/LO pair', lambda e: next(r for r in e.relocations if r['owner'] == SEC and r['type'] == 24)['symbol'].__setitem__('value', 4))
    def extra(e):
        r = copy.deepcopy(next(r for r in e.relocations if r['owner'] == SEC))
        r['type'] = 51
        e.relocations.append(r)
    test('relax relocation', 'leaf PIC HI/LO pair', extra)
    test('GOT relocation', 'leaf PIC HI/LO pair', lambda e: next(r for r in e.relocations if r['owner'] == SEC and r['type'] == 23).__setitem__('type', 20))
    test('leaf not executable', 'leaf executable section attributes', lambda e: e.byname[SEC].__setitem__('flags', 2))
    def flip_byte(e):
        s = next(s for s in e.sections if s['flags'] & 2 and s['size'] and s['type'] == 1 and s['name'] != SEC)
        b = bytearray(e.raw)
        b[s['offset']] ^= 1
        e.raw = bytes(b)
    test('unrelated alloc byte', 'unexpected section difference:', flip_byte)
    test('unrelated alloc flags', 'unexpected section difference:', lambda e: next(s for s in e.sections if s['flags'] & 2 and s['size'] and s['name'] != SEC).__setitem__('flags', 0x80000000 | next(s for s in e.sections if s['flags'] & 2 and s['size'] and s['name'] != SEC)['flags']))
    return tests

def main():
    result = {'baseline_source': 'v4160-a968-prelink-diff/objects (provenance in its README)', 'modes': {}}
    failed = False
    for mode in ('c', 'cpp'):
        name = 'NOT-FLASHABLE-candidate-aliases-' + mode + '.o'
        try:
            old, new = ELF(BASE / name), ELF(RUN / 'aggregate' / name)
            sha = hashlib.sha256(old.raw).hexdigest()
            errors, diffs = check(old, new)
            if sha != PINS[mode]: errors.insert(0, 'baseline SHA-256 mismatch')
            tests = mutations(old, new)
            if not all(t['passed'] for t in tests): errors.append('mutation test failure')
            result['modes'][mode] = {'baseline_sha256': sha, 'actual_sha256': hashlib.sha256(new.raw).hexdigest(), 'errors': errors, 'differences': diffs, 'mutations': tests}
            failed |= bool(errors)
        except (OSError, ValueError, KeyError, IndexError, struct.error) as exc:
            result['modes'][mode] = {'errors': [str(exc)]}
            failed = True
    print(json.dumps(result, indent=2))
    return int(failed)

if __name__ == '__main__':
    sys.exit(main())
