#!/usr/bin/env python3
"""Bounded ELF32 identity diagnostic. Never grants approval."""
import collections
import hashlib
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PREVIOUS = ROOT / 'experiments/v4160-seven-leaf-object-delta/diagnose.py'
PIN = 'ae7e746433f09f374b1d8af03cd966da2bfd39f09370d630f263d846ebe834c6'
LEAVES = {'.text.tsl9_state_leaf_entry_d754', '.leaf_d754'}
HI = {20, 21, 23}
LO = {24, 25}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def inputs():
    raw = PREVIOUS.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == PIN, 'previous diagnostic identity mismatch')
    ns = {'__file__': str(PREVIOUS), '__name__': 'pinned_diagnostic'}
    exec(compile(raw, str(PREVIOUS), 'exec'), ns)
    return ns['load_inputs']()


def snapshot(raw, ELF):
    class Memory:
        def read_bytes(self): return raw
    e = ELF(Memory())
    require(e.kind == 1, 'expected ET_REL')
    counts = collections.Counter(s['name'] for s in e.sections)
    duplicates = sorted(n for n, c in counts.items() if c > 1)
    require(not duplicates, 'duplicate section name: ' + repr(duplicates))
    symbols = {}
    for table, entries in e.symbol_tables.items():
        s = e.sections[table]
        require(e.sections[s['link']]['type'] == 3, 'symbol string table type')
        for i, parsed in enumerate(entries):
            name, value, size, info, other, shndx = struct.unpack_from('<IIIBBH', raw, s['offset'] + i * 16)
            require(shndx < len(e.sections) or shndx in (0xfff1, 0xfff2), 'unsupported symbol shndx')
            symbols[table, i] = dict(table_index=table, symbol_index=i, name_offset=name,
                name=parsed['name'], value=value, size=size, info=info, other=other, shndx=shndx,
                section=e.sections[shndx]['name'] if 0 < shndx < len(e.sections) else None)
    relocs = []
    for s in e.sections:
        if s['type'] != 4: continue
        for i in range(s['size'] // 12):
            offset, info, addend = struct.unpack_from('<IIi', raw, s['offset'] + i * 12)
            sym = info >> 8
            require((s['link'], sym) in symbols, 'invalid relocation symbol index')
            relocs.append(dict(section_index=s['index'], section_name=s['name'], sh_info=s['info'],
                sh_link=s['link'], owner=e.sections[s['info']]['name'], index=i, offset=offset,
                r_info=info, symbol_index=sym, type=info & 255, addend=addend,
                target=symbols[s['link'], sym]))
    return dict(sections=e.sections, symbols=list(symbols.values()), relocations=relocs,
                raw=raw, flags=e.flags)


def section_bytes(snap, s):
    return None if s['type'] == 8 else snap['raw'][s['offset']:s['offset'] + s['size']].hex()


def target_key(s):
    # The name of a local assembler label is not globally meaningful.
    bind, typ = s['info'] >> 4, s['info'] & 15
    if bind == 0:
        if s['symbol_index'] == 0 and not any((s['name_offset'], s['value'], s['size'], s['info'], s['other'], s['shndx'])):
            return ('null',)
        require(s['shndx'] != 0 and s['section'] is not None, 'unsupported local target section')
        return ('local', s['name'], s['section'], s['value'], s['size'], s['info'], s['other'])
    require(bool(s['name']), 'unnamed nonlocal target')
    return ('named', s['name'], s['section'], s['shndx'] if s['section'] is None else None,
            s['value'], s['size'], s['info'], s['other'])


def keys(snap):
    records = [r for r in snap['relocations'] if r['owner'] not in LEAVES]
    hi = collections.defaultdict(list)
    for r in records:
        if r['type'] in HI:
            hi[(r['sh_info'], r['offset'])].append(r)
    counts = collections.defaultdict(list)
    for s in snap['symbols']:
        try:
            counts[(s['table_index'], target_key(s))].append(s['symbol_index'])
        except ValueError:
            pass
    out = {}
    for r in records:
        site = (r['owner'], r['offset'], r['type'], r['addend'])
        require(site not in out, 'duplicate relocation site: ' + repr(site))
        t = r['target']
        key = target_key(t)
        # Distinct symbol entries with the same semantic key cannot be distinguished.
        matches = counts[(t['table_index'], key)]
        require(len(matches) == 1, 'ambiguous target identity at %r: %r' % (site, matches))
        if r['type'] in LO:
            require(t['info'] >> 4 == 0 and t['shndx'] == r['sh_info'], 'LO label owner mismatch: ' + repr(site))
            pair = hi.get((t['shndx'], t['value']), [])
            require(len(pair) == 1, 'PCREL HI pairing not unique at %r: %d' % (site, len(pair)))
            key = ('pcrel-lo', key, pair[0]['type'], pair[0]['addend'], target_key(pair[0]['target']))
        out[site] = (key, r)
    return out


def compare(a, b):
    def alloc(x):
        return {s['name']: (s['type'], s['flags'], s['address'], s['size'], s['alignment'],
                            s['entry_size'], section_bytes(x, s))
                for s in x['sections'] if s['flags'] & 2 and s['name'] not in LEAVES}
    require(a['flags'] == b['flags'], 'ELF flags mismatch')
    require(alloc(a) == alloc(b), 'nonleaf alloc section metadata/bytes mismatch')
    x, y = keys(a), keys(b)
    require(x.keys() == y.keys(), 'nonleaf relocation sites mismatch: six-only=%r seven-only=%r' %
            (sorted(x.keys()-y.keys()), sorted(y.keys()-x.keys())))
    mapping = []
    for site in sorted(x):
        require(x[site][0] == y[site][0], 'relocation target mismatch at ' + repr(site))
        mapping.append(dict(site=site, semantic_target=x[site][0], six=x[site][1], seven=y[site][1]))
    return mapping


def main():
    report = {'status': 'INCOMPLETE-NOT-APPROVED', 'python_optimize': sys.flags.optimize, 'cases': {}}
    try:
        data, elf = inputs()
        for variant in ('unplaced', 'aliases'):
            for lang in ('c', 'cpp'):
                name = variant + '-' + lang
                try:
                    a = snapshot(data['six-'+name], elf)
                    b = snapshot(data['seven-'+name], elf)
                    mapping = compare(a, b)
                    report['cases'][name] = {'mapping': mapping, 'count': len(mapping)}
                except Exception as exc:
                    report['cases'][name] = {'error': str(exc)}
    except Exception as exc:
        report['load_error'] = str(exc)
    print(json.dumps(report, indent=2, sort_keys=True))
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
