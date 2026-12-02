#!/usr/bin/env python3
"""Capture static symbol provenance at the existing validated positive-link seam."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
OLD = HERE.parent / 'v4160-dispatch-live-jal-next' / 'observe.py'
D = 'tsl9_dispatch23_filter_8a56'
T = 'tsl9_filter_external_8a56'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def one(items, message):
    require(len(items) == 1, message)
    return items[0]


def symbol(e, s):
    index = s['index']
    require(index == 0 or 0 < index < len(e.sections), 'unresolvable symbol section')
    return {'name': s['name'], 'section_index': index,
            'section': 'UND' if index == 0 else e.sections[index]['name'],
            'value': s['value'], 'size': s['size'], 'binding': s['info'] >> 4,
            'type': s['info'] & 15, 'other': s['other']}


def symbols(e, name):
    out = []
    for table, entries in e.symbol_tables.items():
        for i, s in enumerate(entries):
            if s['name'] == name:
                out.append(dict(symbol(e, s), symbol_table_index=table, symbol_index=i))
    return out


def capture(loc):
    ELF = loc['ELF']
    fragment = one([f for f in loc['fragments'] if f['start'] == 0x1471a], 'dispatcher fragment inventory')
    paths = {'final': loc['dest'], 'tx': loc['item']['path'], 'dispatcher': fragment['obj']}
    before = {k: hashlib.sha256(p.read_bytes()).hexdigest() for k, p in paths.items()}
    final, tx, dispatcher = (ELF(paths[k]) for k in ('final', 'tx', 'dispatcher'))
    txsec = one([s for s in tx.sections if s['name'] == '.text.tx'], 'TX section inventory')
    txrow = one([(i, r) for i, r in enumerate(loc['rows']) if r['name'] == '.text.tx'], 'TX placement inventory')
    rels = []
    for sec in dispatcher.sections:
        if sec['type'] not in (4, 9):
            continue
        require(sec['type'] == 4 and sec['entry_size'] == 12 and sec['size'] % 12 == 0, 'relocation format')
        require(sec['info'] < len(dispatcher.sections) and sec['link'] in dispatcher.symbol_tables, 'relocation linkage')
        import struct
        for off in range(sec['offset'], sec['offset'] + sec['size'], 12):
            site, info, addend = struct.unpack_from('<IIi', dispatcher.raw, off)
            if sec['info'] == one([s for s in dispatcher.sections if s['name'] == fragment['section']], 'dispatcher section inventory')['index'] and site == 0x1e:
                table = dispatcher.symbol_tables[sec['link']]
                require(info >> 8 < len(table), 'relocation symbol index')
                rels.append({'section': sec['name'], 'target_section': dispatcher.sections[sec['info']]['name'], 'offset': site, 'type': info & 255, 'addend': addend, 'symbol_index': info >> 8, 'symbol': symbol(dispatcher, table[info >> 8])})
    result = {'profile': loc['mode'], 'label': loc['label'], 'hashes': {},
              'dispatcher_section': fragment['section'], 'relocations': rels,
              'tx_section': {'name': txsec['name'], 'index': txsec['index'], 'size': txsec['size'], 'address': txsec['address']},
              'tx_symbols': {n: symbols(tx, n) for n in (D, T)},
              'final_symbols': {n: symbols(final, n) for n in (D, T)},
              'tx_placement': {'section': '.graph%d' % txrow[0], 'address': txrow[1]['start'], 'size': txrow[1]['size']},
              'alias_assignment_inferred': D in loc['backed'] and D not in loc['definitions']}
    after = {k: hashlib.sha256(p.read_bytes()).hexdigest() for k, p in paths.items()}
    result['hashes'] = {k: {'before': before[k], 'after': after[k]} for k in paths}
    validate(result)
    return result


def validate(e):
    require(all(v['before'] == v['after'] and len(v['before']) == 64 for v in e['hashes'].values()) and set(e['hashes']) == {'final', 'tx', 'dispatcher'}, 'hash mismatch')
    rel = one(e['relocations'], 'relocation inventory')
    require((rel['target_section'], rel['offset'], rel['type'], rel['addend']) == (e['dispatcher_section'], 0x1e, 17, 0), 'relocation mismatch')
    require(rel['symbol']['name'] == D and rel['symbol']['section_index'] == 0, 'relocation symbol mismatch')
    require(e['tx_section']['name'] == '.text.tx' and e['tx_section']['size'] == 280, 'TX section mismatch')
    require(e['tx_placement']['address'] == 0x8a56 and e['tx_placement']['size'] == 280, 'TX placement mismatch')
    tx = one(e['tx_symbols'][T], 'TX definition inventory')
    require((tx['section_index'], tx['value'], tx['size'], tx['binding'], tx['type']) == (e['tx_section']['index'], 0, 8, 1, 2), 'TX definition mismatch')
    dispatch_tx = e['tx_symbols'][D]
    require(len(dispatch_tx) <= 1 and all(s['section_index'] == 0 for s in dispatch_tx), 'TX dispatcher symbol inventory')
    final_t = one(e['final_symbols'][T], 'final TX symbol inventory')
    final_d = one(e['final_symbols'][D], 'final dispatcher symbol inventory')
    require((final_t['section'], final_t['value'], final_t['size'], final_t['binding'], final_t['type']) == (e['tx_placement']['section'], 0x8a56, 8, 1, 2), 'final TX symbol mismatch')
    require(final_d['section'] == e['tx_placement']['section'] and final_d['value'] == 0x8a56 and final_d['binding'] == 1, 'final dispatcher symbol mismatch')
    require(e['alias_assignment_inferred'] is True, 'dispatcher alias inference mismatch')


def check_events(events, jal):
    expected = {(m, l) for m in ('c', 'cpp') for l in ('baseline', 'candidate')}
    require(len(events) == 4 and {(e.get('profile'), e.get('label')) for e in events} == expected, 'observer events incomplete')
    require(len(jal) == 4, 'JAL events incomplete')
    for e, j in zip(events, jal):
        validate(e)
        require((e['profile'], e['label']) == (j['profile'], j['label']) and j['sha256'] == e['hashes']['final']['before'], 'JAL and provenance mismatch')


def main():
    spec = importlib.util.spec_from_file_location('prior_observer', OLD)
    old = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(old)
    parser = argparse.ArgumentParser()
    parser.add_argument('--baseline', type=Path, default=old.BASELINE)
    parser.add_argument('--tool-dir', type=Path, default=old.TOOLS)
    args = parser.parse_args()
    require(os.name == 'nt' and os.environ.get('LOCALAPPDATA'), 'Windows system temp required')
    root = Path(os.environ['LOCALAPPDATA']) / 'Temp'
    require(root.is_dir(), 'system temp unavailable')
    env = {n: os.environ.get(n) for n in ('TMP', 'TEMP', 'TMPDIR')}
    prev, path = tempfile.tempdir, sys.path[:]
    try:
        with tempfile.TemporaryDirectory(prefix='tsl9-symbol-provenance-', dir=root) as tmp:
            for n in env:
                os.environ[n] = tmp
            tempfile.tempdir = tmp
            sys.path.insert(0, str(old.BRIDGE))
            import placement_next as bridge
            require(sys.gettrace() is None, 'existing tracer')
            code, line = old.trace_point(bridge)
            events, jal = [], []
            audit = old.load_audit()
            def tracer(frame, event, arg):
                if frame.f_code is code and event == 'line' and frame.f_lineno == line:
                    try:
                        loc = frame.f_locals
                        data = loc['dest'].read_bytes()
                        j = {'profile': loc['mode'], 'label': loc['label'], **old.observation(data, audit)}
                        j['unchanged_after_audit'] = hashlib.sha256(loc['dest'].read_bytes()).hexdigest() == j['sha256']
                        jal.append(j)
                        events.append(capture(loc))
                    except Exception as exc:
                        events.append({'error': type(exc).__name__})
                return tracer
            sys.settrace(tracer)
            try:
                result = bridge.run(args.baseline, args.tool_dir)
            finally:
                sys.settrace(None)
            old.check(result, jal)
            check_events(events, jal)
            print(json.dumps({'complete': True, 'optimize': sys.flags.optimize, 'status': result['status'], 'passed': False, 'flashable': False, 'parent_comparison_failures': result['parent_comparison_failures'], 'events': events}, indent=2))
    finally:
        tempfile.tempdir = prev
        sys.path[:] = path
        for n, v in env.items():
            if v is None:
                os.environ.pop(n, None)
            else:
                os.environ[n] = v
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception:
        print('symbol provenance observation failed', file=sys.stderr)
        sys.exit(1)
