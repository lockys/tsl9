#!/usr/bin/env python3
"""Read-only policy delta; no build, link, target or approval."""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = 'src/native/receive/feature_state_records.c'
ORIGIN = 'experiments/tsl9-feature-state-records/src/feature_state_records.v1.c'
SPEC = 'experiments/tsl9-feature-state-records/spec-v1.json'
CANDIDATE = 'experiments/v4160-105c4-formal-transform-proof/leaf.c'
RECEIPT = 'experiments/tsl9-feature-state-records/build/native-v1/measurement.json'
TARGET = 'tsl9_feature_state_records_provider_105c4'
PINS = {
 'src/source-manifest.json':'30e7076ed9fa896f5745024ab6fa0a9f016124a2dd11ae12fe566e2107f06479',
 'src/source-build-manifest.json':'466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739',
 'src/compact-layout.json':'af2aec2d6b88b40c72c4f7ddc1c696630ac65f25462d3173c18d53d140896b4b',
 SOURCE:'19a1c39ee7831f42960454d02393512520c425ea1ad90f9e08b0f8d4e3b32db3',
 ORIGIN:'19a1c39ee7831f42960454d02393512520c425ea1ad90f9e08b0f8d4e3b32db3',
 SPEC:'4e04e3fdb4bf8f0d6bae85eb8f7f21071b800ea72719d9e45fa62083827aa893',
 CANDIDATE:'f017d1ac69286547a4dd2e723788a2be870e0b4f181b8c5a38a133681c5efead',
 RECEIPT:'60ad17d54a1a916c82c3a8145d29eb79363db703709a350b4d4178b5757efc26',
 'experiments/tsl9-feature-state-records/build-v1.py':'60d6d85abcb0e43911d7f90a886c030f8b6bed7126658ba79cf8c9a2fab81ac2',
 'scripts/verify-curated-source.py':'1b07fcc89584794389b87c1721e9669285cd5948f9cfbe8be979cf071e7b3832',
 'scripts/generate-source-build-manifest.py':'7c1fd60502256a51bd2807e5b95b0969dc801095765d04293815b5ffe25e52ae',
 'scripts/source-build-support.py':'50d8e229a2f95128197a9dccd1a04c187ac98a192d911c74e20305d6e1d5fadd',
}
ANCHOR = b'''REGION void tsl9_feature_state_records_provider_105c4(void)
{
    REGS;
    a0 = *(volatile uint8_t *)(uintptr_t)(a0 + UINT32_C(0x00000003)); LIVE;
    a0 = a0 + UINT32_C(0xfffffffc); LIVE;
    a0 = (uint32_t)(a0 == UINT32_C(0)); LIVE;
    PORT(".option push\\n.option rvc\\nret\\n.option pop\\n");
    __builtin_unreachable();
}'''
DECL = b'extern void tsl9_feature_state_records_provider_105c4(void);'

def need(ok, message):
    if not ok: raise ValueError(message)
def sha(b): return hashlib.sha256(b).hexdigest()
def parse(b):
    def pairs(items):
        d = {}
        for k, v in items:
            need(k not in d, 'duplicate JSON key: ' + k)
            d[k] = v
        return d
    return json.loads(b, object_pairs_hook=pairs, parse_constant=lambda _: (_ for _ in ()).throw(ValueError('nonfinite JSON')))
def one(items, key, value, label):
    found = [x for x in items if x.get(key) == value]
    need(len(found) == 1, label + ' count != 1')
    return found[0]
def reject_alias(source):
    need(not re.search(rb'(?m)^\s*#\s*define\b[^\n]*\b' + TARGET.encode() + rb'\b', source), 'target alias')
def policy_location(script, text):
    lines = script.decode('utf-8').splitlines()
    matches = [i for i, line in enumerate(lines, 1) if text in line]
    need(len(matches) == 1, 'policy source anchor count')
    return matches[0]
def membership_guard(origin, curated):
    # Deliberately limited synthetic model, not object parsing or compilation.
    return origin == curated
def snapshot(): return {p:(ROOT / p).read_bytes() for p in PINS}
def pins(d):
    need(set(d) == set(PINS), 'snapshot inventory')
    for p, h in PINS.items(): need(sha(d[p]) == h, 'pin mismatch: ' + p)
def analyze(d):
    m = parse(d['src/source-manifest.json']); b = parse(d['src/source-build-manifest.json'])
    s = parse(d[SPEC]); r = parse(d[RECEIPT]); layout = parse(d['src/compact-layout.json'])
    need(m['schema'] == 'TSL9-curated-source-v1' and b['schema'] == 'tsl9-source-build-v1', 'schema')
    need(len(m['files']) == len(b['files']) == 173 and len(m['native_units']) == len(b['native_units']) == 125 and len(b['native_data_units']) == 13, 'inventory count')
    for records in (m['files'], b['files']):
        need(len({x['destination'] for x in records}) == len(records), 'duplicate destination')
    for records in (m['native_units'], b['native_units']):
        for key in ('name', 'curated_unit'):
            need(len({x[key] for x in records}) == len(records), 'duplicate unit ' + key)
    f = one(m['files'], 'destination', SOURCE, 'source record')
    need(f == {'origin':ORIGIN,'destination':SOURCE,'replacements':[],'origin_sha256':sha(d[ORIGIN]),'sha256':sha(d[SOURCE])}, 'source record mismatch')
    need(d[SOURCE] == d[ORIGIN], 'original source mismatch')
    u = one(m['native_units'], 'curated_unit', SOURCE, 'unit')
    need(one(m['native_units'], 'name', 'feature-state-records', 'unit name') is u and one(m['native_units'], 'origin_unit', ORIGIN, 'unit origin') is u, 'unit association')
    need(u['origin_unit_sha256'] == sha(d[ORIGIN]), 'unit source hash')
    bf = one(b['files'], 'destination', SOURCE, 'build source')
    need(bf == {'destination':SOURCE,'sha256':sha(d[SOURCE])}, 'build source hash')
    bu = one(b['native_units'], 'curated_unit', SOURCE, 'build unit')
    need(bu == {'name':u['name'],'curated_unit':SOURCE,'profile':u['profile']}, 'build unit mismatch')
    need(s['source'] == ORIGIN and s['source_sha256'] == sha(d[ORIGIN]) and s['profile'] == u['profile'] == 'queue-consumer-a0-a5', 'spec association')
    need(s['flags'] == b['code_profiles'][u['profile']], 'selected profile mismatch')
    need(r['schema'] == 'TSL9-original-FEATURE-STATE-RECORDS-native-build-v1' and set(r['modes']) == {'c','cpp'}, 'receipt schema')
    objects = {}
    for mode in ('c','cpp'):
        entry = r['modes'][mode]; cmd = entry['commands'][0]
        need(cmd['label'] == 'compile' and cmd['exit'] == 0 and cmd['argv'][1:1+len(s['flags'][mode])] == s['flags'][mode], 'receipt profile ' + mode)
        need(set(entry['artifacts']) == {'compile.log','read.log','unit.d','unit.o'}, 'receipt object inventory ' + mode)
        need(entry['artifacts']['unit.o']['sha256'] == entry['result']['native_object_sha256'], 'receipt object hash ' + mode)
        objects[mode] = entry['artifacts']['unit.o']
    source = d[SOURCE]
    reject_alias(source)
    need(source.count(ANCHOR) == 1 and source.count(TARGET.encode()) == 3, 'target occurrences')
    derived = source.replace(ANCHOR, DECL, 1)
    candidate = d[CANDIDATE]
    need(sha(candidate) == PINS[CANDIDATE], 'candidate source hash')
    need(candidate.count(TARGET.encode()) == 1 and not re.search(rb'(?m)^\s*#\s*define\b[^\n]*\b' + TARGET.encode() + rb'\b', candidate), 'candidate target alias')
    names = set(re.findall(rb'REGION void (\w+)\(void\)', source))
    need(TARGET.encode() in names and len(names) > 1, 'synthetic membership source')
    origin_members = sorted(n.decode() for n in names)
    remainder = sorted(n.decode() for n in names if n != TARGET.encode())
    leaf = [TARGET]
    need(not membership_guard(origin_members, remainder) and not membership_guard(origin_members, leaf), 'split membership must fail')
    script = d['scripts/verify-curated-source.py']
    policy = {'script':'scripts/verify-curated-source.py',
      'command_line':policy_location(script, "source = ROOT / unit['origin_unit' if variant == 'origin' else 'curated_unit']"),
      'facts_line':policy_location(script, "pair.append(facts(folder / 'unit.o', reader, unit['name']=='startup-data'))"),
      'comparison_line':policy_location(script, "need(pair[0] == pair[1], 'Function code/allocation/relocations differ after source organization: ' + unit['name'] + '/' + mode)"),
      'comparison':'exact equality of per-unit origin and curated object facts (functions, allocated sections/bytes, relocations, UND and global_ABS), in each C and C++ mode',
      'consequence':'Unsplit origin contains 105c4; split curated remainder does not. Keeping the ordinary guard and simply splitting is necessarily rejected; the leaf object also cannot pass against the unsplit origin per-unit.',
      'synthetic_membership':{'scope':'source-derived REGION void names only; not compiled object evidence', 'origin':origin_members, 'curated_remainder':remainder, 'curated_leaf':leaf, 'remainder_passes':membership_guard(origin_members, remainder), 'leaf_passes':membership_guard(origin_members, leaf)},
      'status':'not approved; a new scoped comparison policy and source/provenance evidence are required before a split can be proposed; do not change the existing guard'}
    aliases = {k:v for k,v in layout['candidate_aliases'].items() if TARGET in k or TARGET in str(v)}
    need(not aliases, 'layout target alias')
    return {'ordinary_comparison':policy, 'ordinary_record':f, 'ordinary_unit':u, 'build_record':bf, 'build_unit':bu,
      'profiles':s['flags'], 'receipt_object_inventory':objects,
      'proposal':{'replacement_offset':source.index(ANCHOR), 'old_sha256':sha(ANCHOR), 'replacement':DECL.decode(), 'derived_sha256':sha(derived), 'candidate_origin':CANDIDATE, 'candidate_sha256':sha(candidate), 'candidate_destination_hypothesis':'src/native/receive/feature_state_records_105c4.c', 'candidate_name_hypothesis':'feature-state-records-105c4', 'include_spelling':'<stdint.h>', 'include_hash':'historical receipt resource stdint.h SHA-256 7ce5540d5fb6e8da9760928e76cbdd5ebef329d701ad598d30d8e6f9d5d78b34; not a curated source record; transitive closure unproved', 'record_changes':['existing record replacement and destination sha256', 'new origin/destination record and hash', 'new native unit name/origin/hash/profile and build record', 'build files 173→174 and code units 125→126 only if this hypothesis is accepted', 'existing spec and receipt describe unsplit original; cannot silently relabel them'], 'link_semantics':'two existing inline relocation pairs must resolve to one strong externally visible C-linkage definition; no alias, ABS or duplicate definition. Placement, relaxation, ordering and original address are not established.'},
      'ordinary_guards':'retain all exact origin/destination hashes, unique adaptations, bounded paths, complete inventory, original unit hashes, include/dependency checks, object comparison and pinned tools; no candidate exception'}

def run():
    out = {'passed':False,'local_checks_passed':False,'approval':'unresolved: source provenance, runtime pointer validity, ABI, candidate profile, link ordering/placement and full equivalence', 'executed_build_scripts':False}
    try:
        d = snapshot(); pins(d); out['analysis'] = analyze(d); need(snapshot() == d, 'snapshot changed'); out['local_checks_passed'] = True
    except (OSError, ValueError, KeyError, TypeError) as exc: out['error'] = str(exc)
    return out
if __name__ == '__main__':
    print(json.dumps(run(), indent=2)); sys.exit(1)
