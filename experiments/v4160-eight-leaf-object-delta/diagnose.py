#!/usr/bin/env python3
"""Exploratory static inventory only; never approves a build."""
import collections
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PRIOR = ROOT / 'experiments/v4160-seven-leaf-symbol-identity/identity.py'
PRIOR_PIN = '4dffe2b420afd180d0a8cf25ee4bf1bc165c08cd3178af2d086098d094141dbc'
PINS = {
'seven': {'candidate-aliases-c':'13510b3a3f28de73aaacdaa7d8d23eb962b1a9d7dd2dc20aabcc0e1b1de87058','candidate-aliases-cpp':'8b498700ff23f42d10383a87b4cef562b08b5c6db8c81c31077f395672be507f','unplaced-c':'e74f1a46c80c3454b88105c1a127b3b1795144d1b0d8ae029a8523abec166eb6','unplaced-cpp':'b376e8f29d5872ae4590c24e661b5a093be4dcb140470c093ef197120df91502'},
'eight': {'candidate-aliases-c':'b141de29dccd8af198d4cbe38af122130926e6cf5c2d1539af34177c9e79fee8','candidate-aliases-cpp':'ac8428cb0fec3108a8953bb383ac4de58d9025b184a6de782a0a6d56d9ed505f','unplaced-c':'4b030344c9d14a8f1ebc0854740f1741054446e5c90b06b83180b5a7ee5f60c5','unplaced-cpp':'60805a406e263e18be992acd21e04b6c3a953f3b1ae5c2e87c897265b28f794c'}}


def checked(raw, pin, reason):
    if hashlib.sha256(raw).hexdigest() != pin:
        raise ValueError(reason)
    return raw


def load():
    raw = checked(PRIOR.read_bytes(), PRIOR_PIN, 'prior identity mismatch')
    ns = {'__file__': str(PRIOR), '__name__': 'inventory_identity'}
    exec(compile(raw, str(PRIOR), 'exec'), ns)
    _, elf = ns['inputs']()
    objects = {}
    for version, run in [('seven', 'v4160-seven-leaf-aggregate/run-normal'), ('eight', 'v4160-eight-leaf-aggregate/run-work-01')]:
        for name, pin in PINS[version].items():
            path = ROOT / 'experiments' / run / 'aggregate' / ('NOT-FLASHABLE-' + name + '.o')
            objects[version, name] = checked(path.read_bytes(), pin, 'input identity mismatch: ' + version + '/' + name)
    return ns, elf, objects


def inventory(ns, elf, a, b):
    a, b = (ns['snapshot'](raw, elf) for raw in (a, b))
    def sections(s):
        return {q['name']: (q['type'], q['flags'], q['alignment'], q['size'], ns['section_bytes'](s, q))
                for q in s['sections'] if q['flags'] & 2 and q['flags'] & 4}
    x, y = sections(a), sections(b)
    changes = [{'name': n, 'seven': x.get(n), 'eight': y.get(n)} for n in sorted(x.keys() | y.keys()) if x.get(n) != y.get(n)]
    def sym(s):
        return collections.Counter((q['name'], q['section'], q['shndx'] if q['section'] is None else None,
                                    q['value'], q['size'], q['info'], q['other']) for q in s['symbols'])
    def rel(s):
        return collections.Counter((r['owner'], r['offset'], r['type'], r['addend'],
                                    r['target']['name'], r['target']['section'], r['target']['value'],
                                    r['target']['size'], r['target']['info'], r['target']['other']) for r in s['relocations'])
    def delta(f):
        old, new = f(a), f(b)
        return {'removed': list((old - new).elements()), 'added': list((new - old).elements())}
    return {'function_sections_seven': len(x), 'function_sections_eight': len(y),
            'changed_function_sections': changes, 'symbol_delta': delta(sym), 'relocation_delta': delta(rel),
            'flags': [a['flags'], b['flags']]}


def main():
    report = {'status': 'INCOMPLETE-NOT-APPROVED', 'bounded_proof_passed': False,
              'python_optimize': sys.flags.optimize, 'cases': {}}
    try:
        ns, elf, objects = load()
        for name in PINS['seven']:
            try:
                report['cases'][name] = inventory(ns, elf, objects['seven', name], objects['eight', name])
            except Exception as exc:
                report['cases'][name] = {'error': str(exc)}
    except Exception as exc:
        report['load_error'] = str(exc)
    print(json.dumps(report, indent=2, sort_keys=True))
    return 1


if __name__ == '__main__':
    sys.exit(main())
