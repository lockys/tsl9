#!/usr/bin/env python3
"""Unapproved in-memory contract model. Never invokes the formal comparator."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TARGET = 'tsl9_feature_state_records_provider_105c4'
SECTION = '.text.' + TARGET
# native-v1/cpp/read.log: HI20 relocations at 1094c and 10be4.
EXPECTED_INCOMING = (
    ('.text.tsl9_feature_external_10944', 8, 23, 0, TARGET),
    ('.text.tsl9_feature_state_records_block_10bde', 6, 23, 0, TARGET),
)
PATHS = {
    'scripts/verify-curated-source.py': '1b07fcc89584794389b87c1721e9669285cd5948f9cfbe8be979cf071e7b3832',
    'src/source-manifest.json': '30e7076ed9fa896f5745024ab6fa0a9f016124a2dd11ae12fe566e2107f06479',
    'src/source-build-manifest.json': '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739',
    'src/native/receive/feature_state_records.c': '19a1c39ee7831f42960454d02393512520c425ea1ad90f9e08b0f8d4e3b32db3',
    'experiments/tsl9-feature-state-records/src/feature_state_records.v1.c': '19a1c39ee7831f42960454d02393512520c425ea1ad90f9e08b0f8d4e3b32db3',
    'experiments/v4160-105c4-formal-transform-proof/leaf.c': 'f017d1ac69286547a4dd2e723788a2be870e0b4f181b8c5a38a133681c5efead',
}


def snapshot():
    return {p: (ROOT / p).read_bytes() for p in PATHS}


def check_snapshot(data):
    if set(data) != set(PATHS):
        raise ValueError('snapshot inventory')
    for path, digest in PATHS.items():
        if hashlib.sha256(data[path]).hexdigest() != digest:
            raise ValueError('snapshot hash: ' + path)
    script = data['scripts/verify-curated-source.py']
    for anchor in (b"source = ROOT / unit['origin_unit' if variant == 'origin' else 'curated_unit']", b"pair.append(facts(folder / 'unit.o', reader, unit['name']=='startup-data'))", b'need(pair[0] == pair[1]'):
        if script.count(anchor) != 1:
            raise ValueError('formal comparator anchor')
    m = json.loads(data['src/source-manifest.json'])
    b = json.loads(data['src/source-build-manifest.json'])
    source = 'src/native/receive/feature_state_records.c'
    for manifest in (m, b):
        paths = [x['destination'] for x in manifest['files']]
        if len(paths) != len(set(paths)) or paths.count(source) != 1:
            raise ValueError('manifest paths')
        units = [x for x in manifest['native_units'] if x['curated_unit'] == source]
        if len(units) != 1 or units[0]['name'] != 'feature-state-records' or units[0]['profile'] != 'queue-consumer-a0-a5':
            raise ValueError('manifest unit')


def compare(x):
    """Compare caller-supplied synthetic facts; never confers approval.

    Symbols/relocations are canonical complete tuples, not the formal facts() subset.
    The only allowed transition is the exact target definition to UND; its two
    incoming relocation tuples remain identical. No generic normalization.
    """
    reasons = []
    def require(condition, reason):
        if not condition:
            reasons.append(reason)
    paths = x['paths']
    require(len(paths) == 3 and len(set(paths)) == 3 and all(isinstance(p, str) and p and not p.startswith('/') and '..' not in p.split('/') and '\\' not in p for p in paths), 'unique bounded paths')
    require(x['provenance'] is True, 'input provenance')
    require(x['flags_origin'] == x['flags_curated'] == x['flags_leaf'], 'flags mismatch')
    require(x['pure_c'] is True, 'candidate not pure C')
    o, c, leaf = x['origin'], x['curated'], x['leaf']
    require(SECTION in o['alloc'], 'origin target missing')
    require(SECTION not in c['alloc'], 'curated target not removed')
    require(set(leaf['alloc']) == {SECTION} and SECTION in o['alloc'] and leaf['alloc'][SECTION] == o['alloc'][SECTION] == x['raw'] == x['linked'], 'leaf/raw/linked mismatch')
    require({k:v for k,v in o['alloc'].items() if k != SECTION} == c['alloc'], 'non-target allocated mismatch')
    definition = (TARGET, 'GLOBAL', 'FUNC', 'DEFAULT', SECTION, 0, 12)
    undefined = (TARGET, 'GLOBAL', 'NOTYPE', 'DEFAULT', 'UND', 0, 0)
    require(o['symbols'].count(definition) == 1 and c['symbols'].count(undefined) == 1 and leaf['symbols'].count(definition) == 1, 'target symbol transition')
    require([s for s in o['symbols'] if s[0] != TARGET] == [s for s in c['symbols'] if s[0] != TARGET], 'non-target symbols mismatch')
    require(len([s for s in o['symbols'] if s[0] == TARGET]) == len([s for s in c['symbols'] if s[0] == TARGET]) == 1 and leaf['symbols'] == [definition] and not any(s[4] == SECTION and s[0] != TARGET for s in o['symbols'] + c['symbols']), 'extra alias or provider')
    require(o['relocs'] == c['relocs'] and not leaf['relocs'], 'relocations mismatch')
    require(all(sorted(r for r in obj['relocs'] if r[4] == TARGET) == sorted(EXPECTED_INCOMING) for obj in (o, c)), 'incoming relocations mismatch')
    return {'criteria_passed': not reasons, 'reasons': reasons, 'approved': False, 'passed': False}


def run():
    result = {'passed': False, 'approved': False, 'snapshot_ok': False, 'actual_symbol_reloc_proof': False}
    try:
        data = snapshot()
        check_snapshot(data)
        if snapshot() != data:
            raise ValueError('snapshot changed')
        result['snapshot_ok'] = True
    except (OSError, ValueError, KeyError, TypeError) as exc:
        result['error'] = str(exc)
    return result


if __name__ == '__main__':
    import sys
    print(json.dumps(run(), indent=2))
    sys.exit(1)
