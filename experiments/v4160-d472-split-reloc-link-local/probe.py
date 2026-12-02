#!/usr/bin/env python3
"""Offline D472 evidence replay. Incomplete link proof always fails closed."""
import hashlib
import json
from pathlib import Path
import sys
import types

ROOT = Path(__file__).resolve().parents[2]
SPLIT = ROOT / 'experiments/v4160-d472-unit-split-local/probe.py'
MODEL = ROOT / 'experiments/v4160-d472-codemodel-local/probe.py'
PINS = {
    SPLIT: '3188981f7e9e8d1ac7b492165d9852204af7c987f8369d0c83e311079bed3658',
    MODEL: '4f604c54f131cf85f3c090f053037854d75ad10c4bfb0aa722901fb0e4de7d96',
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load(path, raw):
    require(hashlib.sha256(raw).hexdigest() == PINS[path], 'probe digest mismatch: ' + str(path))
    module = types.ModuleType('pinned_evidence')
    module.__file__ = str(path)
    exec(compile(raw, str(path), 'exec'), module.__dict__)
    return module


def check_models(result):
    require(result['reference_hex'] == '17f5ff1f035505af8280', 'reference bytes changed')
    cases = result['cases']
    require(len(cases) == 4, 'case count')
    seen = set()
    for row in cases:
        key = row['language'], row['variant']
        require(key in {('c', 'A'), ('c', 'B'), ('cpp', 'A'), ('cpp', 'B')} and key not in seen, 'case identity')
        seen.add(key)
        links = row['links']
        require(len(links) == 2 and [x['witness'] for x in links] == ['0x2000bf62', '0x2000bf64'], 'witness controls')
        nominal, shifted = [x['hex'] for x in links]
        require(nominal != shifted and shifted != result['reference_hex'], 'shifted witness control')
        require((nominal == result['reference_hex']) == (row['variant'] == 'B'), 'profile control')
        require(all(x['matches_reference'] == (x['hex'] == result['reference_hex']) for x in links), 'match reporting')


def run():
    snapshots = {p: p.read_bytes() for p in PINS}
    split = load(SPLIT, snapshots[SPLIT])
    model = load(MODEL, snapshots[MODEL])
    import combined
    rows = combined.run(split, model)
    require(set(rows) == {'c', 'cpp'}, 'language coverage')
    require(all(p.read_bytes() == b for p, b in snapshots.items()), 'probe changed during replay')
    return {'status': 'INCOMPLETE_FAIL_CLOSED', 'passed': False,
            'combined_relocatable_link': rows,
            'not_performed': ['event caller alias binding', 'link-level negative controls',
                              'complete independent linked metadata validation'],
            'reason': 'A relocatable link is not proof of ABI or firmware equivalence.'}


if __name__ == '__main__':
    try:
        require(len(sys.argv) == 1, 'no arguments')
        print(json.dumps(run(), indent=2))
        sys.exit(2)
    except Exception as exc:
        print(json.dumps({'status': 'ERROR_FAIL_CLOSED', 'passed': False,
                          'error_type': type(exc).__name__, 'error': str(exc)}, indent=2))
        sys.exit(1)
