#!/usr/bin/env python3
"""Compare the two existing trees; this is not build approval."""
import hashlib
import json
import os
from pathlib import Path
import stat
import sys

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'experiments/v4160-seven-leaf-aggregate/run-normal/tree'
EIGHT = ROOT / 'experiments/v4160-eight-leaf-aggregate/run-work-01/tree'
PINFILE = ROOT / 'experiments/v4160-seven-leaf-fresh-rebuild/tree-inventory.json'
PIN = '6781d1b22060dc2c068e7a0f603b156c2e81769711826361687c255d288cc348'
SOURCE = 'src/native/receive/state_leaf_reads.c'
LEAF = 'src/native/receive/eight_leaf_10408.c'
MANIFEST = 'src/source-build-manifest.json'
SUPPORT = 'scripts/source-build-support.py'
AGGREGATE = 'scripts/verify-source-aggregate.py'
OLD = b'''REGION void tsl9_state_leaf_entry_10408(void)
{
    REGS;
    CALL_PORT(".option push\\n.option norvc\\nlbu a0, 82(gp)\\n.option pop\\n");
    CALL_PORT("ret");
    __builtin_unreachable();
}'''
NEW = b'ENTRY int tsl9_state_leaf_entry_10408(void);'
LEAF_BYTES = b'''#ifdef __cplusplus
extern "C" {
#endif
extern volatile unsigned char tsl9_witness_10408 __attribute__((visibility("hidden")));
__attribute__((section(".text.tsl9_state_leaf_entry_10408"),used))
int tsl9_state_leaf_entry_10408(void) { return tsl9_witness_10408; }
#ifdef __cplusplus
}
#endif
'''
def sha(b): return hashlib.sha256(b).hexdigest()

def strict(raw):
    def pairs(items):
        d = {}
        for k, v in items:
            if k in d: raise ValueError('duplicate JSON key: ' + k)
            d[k] = v
        return d
    def bad(s): raise ValueError('non-JSON constant: ' + s)
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=bad)

def walk(root):
    result = {}
    def visit(p):
        s = p.lstat()
        if stat.S_ISLNK(s.st_mode) or getattr(s, 'st_file_attributes', 0) & 0x400:
            raise ValueError('symlink/reparse: ' + str(p))
        if stat.S_ISDIR(s.st_mode):
            for q in sorted(p.iterdir()): visit(q)
        elif stat.S_ISREG(s.st_mode): result[p.relative_to(root).as_posix()] = p.read_bytes()
        else: raise ValueError('special file: ' + str(p))
    for p in (root, *root.parents):
        s = p.lstat()
        if stat.S_ISLNK(s.st_mode) or getattr(s, 'st_file_attributes', 0) & 0x400:
            raise ValueError('symlink/reparse ancestor: ' + str(p))
    visit(root)
    return result

def replace_once(data, old, new, label):
    if data.count(old) != 1: raise ValueError('replacement count: ' + label)
    return data.replace(old, new, 1)

def compare(base, eight, expected):
    old = walk(base); new = walk(eight)
    if set(old) != set(expected): raise ValueError('baseline inventory paths')
    for p in sorted(old):
        if sha(old[p]) != expected[p]: raise ValueError('baseline inventory bytes: ' + p)
    if set(new) != set(old) | {LEAF}: raise ValueError('eight inventory paths')
    if LEAF in old: raise ValueError('leaf already in baseline')
    if sha(LEAF_BYTES) != '5ab82f376fca7c16e1226b16c277f1780d291ca2fbe53bcba9d2735376c5ef92': raise ValueError('leaf pin')
    if new[LEAF] != LEAF_BYTES: raise ValueError('leaf bytes')
    transformed = replace_once(old[SOURCE], OLD, NEW, SOURCE)
    if new[SOURCE] != transformed: raise ValueError('source transformation bytes')
    m = strict(old[MANIFEST]); actual = strict(new[MANIFEST])
    files = [x for x in m['files'] if x['destination'] == SOURCE]
    units = [x for x in m['native_units'] if x['curated_unit'] == SOURCE]
    if len(files) != 1 or len(units) != 1: raise ValueError('manifest source uniqueness')
    if any(x['destination'] == LEAF for x in m['files']) or any(x['curated_unit'] == LEAF for x in m['native_units']): raise ValueError('manifest leaf exists')
    for seq, key in ((m['files'], 'destination'), (m['native_units'], 'curated_unit'), (actual['files'], 'destination'), (actual['native_units'], 'curated_unit')):
        values = [x[key] for x in seq]
        if len(values) != len(set(values)): raise ValueError('manifest duplicate: ' + key)
    if files[0]['sha256'] != sha(old[SOURCE]): raise ValueError('manifest source hash')
    files[0]['sha256'] = sha(transformed)
    m['files'].append({'destination': LEAF, 'sha256': sha(LEAF_BYTES)})
    m['native_units'].append({'curated_unit': LEAF, 'name': 'state-leaf-10408', 'profile': units[0]['profile']})
    if actual != m: raise ValueError('manifest fields/order')
    serialized = (json.dumps(m, indent=2) + '\n').replace('\n', '\r\n').encode()
    if new[MANIFEST] != serialized: raise ValueError('manifest bytes')
    support = old[SUPPORT]
    for a, b in ((sha(old[MANIFEST]), sha(serialized)), ('len(files) != 180', 'len(files) != 181'), ("len(data['native_units']) != 132", "len(data['native_units']) != 133"), ("'src/native/receive/state_leaf_d754_gp.c') else []", "'src/native/receive/state_leaf_d754_gp.c', '" + LEAF + "') else []")):
        support = replace_once(support, a.encode(), b.encode(), SUPPORT + ': ' + a)
    if new[SUPPORT] != support: raise ValueError('support bytes')
    aggregate = old[AGGREGATE]
    for a, b in (('if len(objects) != 147:', 'if len(objects) != 148:'), ("'d754_witness'))", "'d754_witness', 'tsl9_witness_10408'))")):
        aggregate = replace_once(aggregate, a.encode(), b.encode(), AGGREGATE + ': ' + a)
    if new[AGGREGATE] != aggregate: raise ValueError('aggregate bytes')
    for p in sorted(set(old) - {SOURCE, MANIFEST, SUPPORT, AGGREGATE}):
        if old[p] != new[p]: raise ValueError('nonallowlisted bytes: ' + p)
    return len(old)

def pins():
    raw = PINFILE.read_bytes()
    if sha(raw) != PIN: raise ValueError('inventory pin')
    return strict(raw)

def main():
    result = {'passed': False, 'tree_delta_passed': False, 'observed_build_attempt_delta_passed': False, 'optimize': sys.flags.optimize}
    try:
        result['baseline_files'] = compare(BASE, EIGHT, pins())
        result['observed_build_attempt_delta_passed'] = True
        result['error'] = 'FAIL-CLOSED: asm block was replaced by a declaration, not blank; build scripts, flags and source provenance are not approved'
    except (ValueError, OSError, KeyError, TypeError) as e:
        result['error'] = str(e)
    print(json.dumps(result, indent=2))
    return 1
if __name__ == '__main__': sys.exit(main())
