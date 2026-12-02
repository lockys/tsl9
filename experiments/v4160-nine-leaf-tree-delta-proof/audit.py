#!/usr/bin/env python3
"""Read-only bounded tree model. No build and no materialized tree."""
import ast
import hashlib
import json
from pathlib import Path
import stat
import sys

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'experiments/v4160-seven-leaf-aggregate/run-normal/tree'
INV = ROOT / 'experiments/v4160-seven-leaf-fresh-rebuild/tree-inventory.json'
PREP = ROOT / 'experiments/v4160-nine-leaf-source-prep/probe.py'
PIN = '6781d1b22060dc2c068e7a0f603b156c2e81769711826361687c255d288cc348'
PREP_PIN = '2f6dea8f65b755ccb6ac4a14bd5aabd47ba414316a7e165be5222dafe4e42c4d'
LEAF8 = 'src/native/receive/eight_leaf_10408.c'
LEAF8_BYTES = b'''#ifdef __cplusplus
extern "C" {
#endif
extern volatile unsigned char tsl9_witness_10408 __attribute__((visibility("hidden")));
__attribute__((section(".text.tsl9_state_leaf_entry_10408"),used))
int tsl9_state_leaf_entry_10408(void) { return tsl9_witness_10408; }
#ifdef __cplusplus
}
#endif
'''

def sha(x): return hashlib.sha256(x).hexdigest()
def require(x, why):
    if not x: raise ValueError(why)

def strict(raw):
    def pairs(items):
        d = {}
        for k, v in items:
            require(k not in d, 'duplicate JSON key: ' + k)
            d[k] = v
        return d
    def invalid(x): raise ValueError('invalid JSON constant: ' + x)
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=invalid)

def read_tree(root):
    files = {}
    def walk(p):
        s = p.lstat()
        require(not stat.S_ISLNK(s.st_mode) and not getattr(s, 'st_file_attributes', 0) & 0x400, 'symlink/reparse: ' + str(p))
        if stat.S_ISDIR(s.st_mode):
            for q in sorted(p.iterdir()): walk(q)
        else:
            require(stat.S_ISREG(s.st_mode), 'not regular: ' + str(p))
            files[p.relative_to(root).as_posix()] = p.read_bytes()
    for p in (root, *root.parents):
        s = p.lstat()
        require(not stat.S_ISLNK(s.st_mode) and not getattr(s, 'st_file_attributes', 0) & 0x400, 'symlink/reparse ancestor: ' + str(p))
    walk(root)
    return files

def validate_baseline(tree, inv):
    require(len(inv) == 440, 'inventory count')
    require(set(tree) == set(inv), 'baseline paths')
    for p in sorted(inv): require(sha(tree[p]) == inv[p], 'baseline bytes: ' + p)

def transform(raw, prep):
    require(raw.count(prep['OLD']) == 1, '10402 original block count')
    require(raw.count(prep['NEIGHBOR']) == 1, '10408 declaration count')
    require(raw.count(prep['OLD'] + prep['BETWEEN'] + prep['NEIGHBOR']) == 1, '10402/10408 adjacency')
    return raw.replace(prep['OLD'], prep['NEW'], 1)

def validate_candidate(raw, candidate, leaf, prep):
    expected = transform(raw, prep)
    require(candidate.count(prep['NEW'] + prep['BETWEEN'] + prep['NEIGHBOR']) == 1, 'candidate 10402/10408 adjacency')
    require(candidate == expected, 'candidate extra source changes')
    require(leaf == prep['LEAF'], 'leaf exact bytes')

def model(tree, prep):
    source = prep['SOURCE']; leaf9 = prep['LEAF_PATH']
    require(LEAF8 not in tree and leaf9 not in tree, 'leaf already exists')
    require(sha(LEAF8_BYTES) == '5ab82f376fca7c16e1226b16c277f1780d291ca2fbe53bcba9d2735376c5ef92', 'eight leaf pin')
    raw = tree[source]
    require(raw.count(prep['OLD_10408']) == 1, '10408 original block count')
    require(raw.count(prep['OLD']) == 1, '10402 original block count')
    eight = raw.replace(prep['OLD_10408'], prep['NEIGHBOR'], 1)
    nine = transform(eight, prep)
    validate_candidate(eight, nine, prep['LEAF'], prep)
    candidate = dict(tree)
    candidate[source] = nine
    candidate[LEAF8] = LEAF8_BYTES
    candidate[leaf9] = prep['LEAF']
    return candidate

def compare(tree, candidate, prep):
    expected = model(tree, prep)
    require(set(candidate) == set(expected), 'candidate paths')
    for p in sorted(expected): require(candidate[p] == expected[p], 'candidate bytes: ' + p)
    changed = {p for p in tree if tree[p] != candidate[p]}
    require(changed == {prep['SOURCE']}, 'changed baseline files')
    require(set(candidate) - set(tree) == {LEAF8, prep['LEAF_PATH']}, 'added files')
    return sorted(changed), sorted(set(candidate) - set(tree))

def units(tree, candidate, prep):
    manifest = strict(tree['src/source-build-manifest.json'])
    initial = manifest['native_units'] + manifest['native_data_units'] + [manifest['window'], manifest['opaque']]
    require(len({u['name'] for u in initial}) == len(initial), 'duplicate unit name')
    require(len({u['curated_unit'] for u in initial}) == len(initial), 'duplicate unit source')
    eight = ROOT / 'experiments/v4160-eight-leaf-aggregate/run-work-01/tree'
    eight_manifest_raw = (eight / 'src/source-build-manifest.json').read_bytes()
    require(sha(eight_manifest_raw) == 'f3414bb6b71720b9a3ef1eacd93744d5a6eeda304cd7b5a05cf36cb80894203f', 'eight manifest pin')
    eight_manifest = strict(eight_manifest_raw)
    require(eight_manifest['native_units'][:-1] == manifest['native_units'] and eight_manifest['native_data_units'] == manifest['native_data_units'], 'unit continuity')
    require(eight_manifest['native_units'][-1] == {'curated_unit': LEAF8, 'name': 'state-leaf-10408', 'profile': 'queue-consumer-a0-a5'}, 'eight unit identity')
    require(sha((eight / 'scripts/verify-source-aggregate.py').read_bytes()) == '0c087b410c1530e2f1080d0621e0904d297948b917f4e12add4230e70cdde070', 'eight aggregate pin')
    require(sha((ROOT / 'experiments/v4160-nine-leaf-build-attempt/probe.py').read_bytes()) == 'c25bf85805d0cd03edf665a6905b937ae71bb5854eb57bc3f9ef7e5fe3c86d1c', 'nine attempt script pin')
    us = manifest['native_units'] + manifest['native_data_units'] + [manifest['window'], manifest['opaque'],
        {'name':'state-leaf-10408', 'curated_unit':LEAF8},
        {'name':'state-leaf-10402', 'curated_unit':prep['LEAF_PATH']}]
    require(len(us) == 149, 'unit count')
    names = [u['name'] for u in us]; paths = [u['curated_unit'] for u in us]
    require(len(set(names)) == 149, 'duplicate unit name')
    require(len(set(paths)) == 149, 'duplicate unit source')
    for p in paths: require(p in candidate, 'unit source absent: ' + p)
    return dict(zip(names, paths))

def reference(raw, prep):
    require(len(raw) == 76800, 'reference length')
    require(raw[0x10402-0x8000:0x10408-0x8000].hex() == '03d501058280', 'reference leaf bytes')
    require(raw[0x10408-0x8000:0x1040e-0x8000].hex() == '03c521058280', 'reference 10408 leaf bytes')
    call = raw[0x10470-0x8000:0x10474-0x8000]
    require(call.hex() == 'eff03ff9', 'reference caller bytes')
    w = int.from_bytes(call, 'little')
    imm = ((w >> 31) << 20) | (((w >> 12) & 255) << 12) | (((w >> 20) & 1) << 11) | (((w >> 21) & 1023) << 1)
    if imm & (1 << 20): imm -= 1 << 21
    require(w & 127 == 0x6f and (w >> 7) & 31 == 1 and 0x10470 + imm == 0x10402, 'reference caller JAL target')
    require(sha(raw) == prep['REF_SHA'], 'reference full hash')

def parse_prep(raw):
    names = {'SOURCE', 'LEAF_PATH', 'OLD', 'OLD_10408', 'NEW', 'NEIGHBOR', 'BETWEEN', 'LEAF', 'PURE_SHA', 'REF_SHA', 'EIGHT_SOURCE_SHA'}
    values = {}
    for node in ast.parse(raw).body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in names:
                    require(target.id not in values, 'duplicate prep constant: ' + target.id)
                    values[target.id] = ast.literal_eval(node.value)
    require(set(values) == names, 'missing prep constants')
    for name in names:
        require(type(values[name]) is (bytes if name in {'OLD', 'OLD_10408', 'NEW', 'NEIGHBOR', 'BETWEEN', 'LEAF'} else str), 'prep constant type: ' + name)
    return values

def load():
    raw = INV.read_bytes(); require(sha(raw) == PIN, 'inventory pin')
    inv = strict(raw)
    prep_raw = PREP.read_bytes()
    require(sha(prep_raw) == PREP_PIN, 'source prep pin')
    prep = parse_prep(prep_raw)
    tree = read_tree(BASE)
    validate_baseline(tree, inv)
    eight = tree[prep['SOURCE']].replace(prep['OLD_10408'], prep['NEIGHBOR'], 1)
    require(sha(eight) == prep['EIGHT_SOURCE_SHA'], 'eight source bytes pin')
    for number, leaf, pin, typ in [(10402, prep['LEAF'], prep['PURE_SHA'], b'unsigned short'),
                                   (10408, LEAF8_BYTES, '618cea1b9c3ca6cf75ce4be60ef19c5ab9ce9191b7814c1461cdc614f2c9d3d8', b'unsigned char')]:
        pure = (ROOT / ('experiments/v4160-%d-pure-c/leaf.c' % number)).read_bytes()
        require(sha(pure) == pin, 'pure C pin: ' + str(number))
        require(b'extern volatile ' + typ + b' witness ' in pure and b'int get_witness(void) { return witness; }' in pure, 'pure C fragment: ' + str(number))
        witness = ('tsl9_witness_%d' % number).encode()
        require(b'extern volatile ' + typ + b' ' + witness + b' ' in leaf and b' { return ' + witness + b'; }' in leaf, 'leaf fragment: ' + str(number))
    reference((ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin').read_bytes(), prep)
    return tree, inv, prep

def main():
    result = {'passed': False, 'tree_delta_checks_passed': False, 'optimize': sys.flags.optimize}
    try:
        tree, inv, prep = load()
        candidate = model(tree, prep)
        changed, added = compare(tree, candidate, prep)
        mapping = units(tree, candidate, prep)
        result.update(tree_delta_checks_passed=True, baseline_files=len(tree), candidate_files=len(candidate), changed=changed, added=added, units=mapping,
                      reason='FAIL-CLOSED: no generator, build, link or firmware approval')
    except (ValueError, OSError, KeyError, TypeError) as exc:
        result['reason'] = str(exc)
    print(json.dumps(result, indent=2))
    return 1
if __name__ == '__main__': sys.exit(main())
