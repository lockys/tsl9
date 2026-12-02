#!/usr/bin/env python3
"""Inventory TX ownership in pinned saved aggregates; never links or rewrites inputs."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'experiments/v4160-105c4-closure-next'))
import entry_owner_link as bridge

PINS = {
    'NOT-FLASHABLE-candidate-aliases-c.o': '453c4af6fdd4956a7d3b0b982592881989649825c66d01800c08c4ff482cb388',
    'NOT-FLASHABLE-candidate-aliases-cpp.o': '402fa6b4aeb78667988b9ba7214c0cc9dcce65427ceac6120e805261b65431a3',
    'NOT-FLASHABLE-unplaced-c.o': '9583c6d3ce2e51117900db6bdf081add49e8d65c59e127933a70ad2c719013e8',
    'NOT-FLASHABLE-unplaced-cpp.o': '4cb54d0def34bb20c767b7c9db75c92fc49cf40e859e196163a54c8776be1c77',
}
LO, HI = 0x8a56, 0x8b6e


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def inventory(obj, mapping):
    require(obj.kind == 1, 'aggregate is not ET_REL')
    selected = bridge.selected.inventory.plan(obj.sections, mapping)['selected']
    rows = [r for r in selected if r['start'] < HI and r['start'] + r['size'] > LO]
    require(len(rows) == 13 and rows[0]['start'] == LO and
            rows[-1]['start'] + rows[-1]['size'] == HI and
            all(a['start'] + a['size'] == b['start'] for a, b in zip(rows, rows[1:])),
            'TX selection is not an exact 13-section partition')
    names = {r['name'] for r in rows}
    require(len(names) == 13, 'duplicate TX section')
    indices = {obj.byname[n]['index'] for n in names}
    require(len(indices) == 13, 'duplicate TX section index')
    for row in rows:
        sec = obj.byname[row['name']]
        require(sec['type'] == 1 and sec['size'] == row['size'], 'TX section type/size')
        row['input_sha256'] = digest(obj.data(sec))
    symbols = []
    for sym in obj.symbols:
        if sym['index'] in indices:
            require(sym['value'] <= obj.sections[sym['index']]['size'], 'TX symbol out of bounds')
            symbols.append({'section': obj.sections[sym['index']]['name'], **sym})
    incoming, internal, outgoing = [], [], []
    for reloc in obj.relocations:
        source = reloc['owner'] in names
        target = reloc['symbol']['index'] in indices
        if source or target:
            item = {'owner': reloc['owner'], 'offset': reloc['offset'], 'type': reloc['type'],
                    'addend': reloc['addend'], 'symbol': reloc['symbol'],
                    'target_section': obj.sections[reloc['symbol']['index']]['name'] if
                    0 < reloc['symbol']['index'] < len(obj.sections) else None}
            (internal if source and target else outgoing if source else incoming).append(item)
    return {'sections': rows, 'symbols': symbols, 'incoming': incoming,
            'internal': internal, 'outgoing': outgoing}


def survey(baseline):
    require(digest(bridge.aggregate.PARSER.read_bytes()) == bridge.aggregate.PARSER_SHA, 'parser pin')
    layout = ROOT / 'src/compact-layout.json'
    raw = layout.read_bytes()
    require(digest(raw) == bridge.selected.inventory.MAP_SHA, 'layout pin')
    mapping = json.loads(raw)
    ELF = runpy.run_path(str(bridge.aggregate.PARSER))['ELF']
    cases = {}
    for name, expected in PINS.items():
        path = baseline / name
        data = path.read_bytes()
        require(digest(data) == expected, 'aggregate identity mismatch: ' + name)
        obj = ELF(path)
        require(obj.raw == data and path.read_bytes() == data, 'aggregate changed while reading: ' + name)
        cases[name] = {'sha256': expected, **inventory(obj, mapping)}
    return {'status': 'TX_INVENTORY_ONLY_FAIL_CLOSED', 'passed': False, 'flashable': False,
            'layout_sha256': digest(raw), 'cases': cases,
            'limitations': ['Saved aggregate inventory only; not freshly reconstructed stock/candidate graphs.',
                'Relocation inventory does not detect fixed-offset instructions or prove semantic ownership.',
                'No link, symbolic replacement, RAM provider, BIN comparison, undefined controls or runtime proof.']}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--baseline', type=Path, required=True)
    args = parser.parse_args()
    try:
        result = survey(args.baseline)
    except (OSError, ValueError, KeyError, IndexError) as exc:
        result = {'status': 'INCOMPLETE_FAIL_CLOSED', 'passed': False, 'error': str(exc)}
    print(json.dumps(result, indent=2))
    return 1


if __name__ == '__main__':
    sys.exit(main())
