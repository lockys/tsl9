#!/usr/bin/env python3
"""Pinned offline ET_REL multiset comparison; never approves a delta."""
import argparse
import collections
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
PARSER = 'experiments/v4160-seven-leaf-aggregate/run-normal/tree/src/native/tx_candidate/postpass/elf32.py'
PINS = {
 'parser': (PARSER, '00a231e3bbd881a9961c12fefd15565364cd813250a46a7b20851a6b9f3a2141'),
 'six-unplaced-c': ('experiments/v4160-six-leaf-aggregate/run-01/aggregate/NOT-FLASHABLE-unplaced-c.o', '23487ceb83acf8b34a9748d6731e55c332dc0de347e03849e2023d49b14f961e'),
 'six-unplaced-cpp': ('experiments/v4160-six-leaf-aggregate/run-01/aggregate/NOT-FLASHABLE-unplaced-cpp.o', 'f082f6664f0bf544cb139f6a2aff2fdf741a305c5d542b1923e5005e680b705f'),
 'six-aliases-c': ('experiments/v4160-six-leaf-aggregate/run-01/aggregate/NOT-FLASHABLE-candidate-aliases-c.o', '9a5368213d2e66aa87b9d79de0915808d4c372925b5ed3691f341b36d888a19e'),
 'six-aliases-cpp': ('experiments/v4160-six-leaf-aggregate/run-01/aggregate/NOT-FLASHABLE-candidate-aliases-cpp.o', '206ff24c6a2a6f85cb701391f7b6860cad70d3896cb3417f701864b8d0f50000'),
 'seven-unplaced-c': ('experiments/v4160-seven-leaf-aggregate/run-normal/aggregate/NOT-FLASHABLE-unplaced-c.o', 'e74f1a46c80c3454b88105c1a127b3b1795144d1b0d8ae029a8523abec166eb6'),
 'seven-unplaced-cpp': ('experiments/v4160-seven-leaf-aggregate/run-normal/aggregate/NOT-FLASHABLE-unplaced-cpp.o', 'b376e8f29d5872ae4590c24e661b5a093be4dcb140470c093ef197120df91502'),
 'seven-aliases-c': ('experiments/v4160-seven-leaf-aggregate/run-normal/aggregate/NOT-FLASHABLE-candidate-aliases-c.o', '13510b3a3f28de73aaacdaa7d8d23eb962b1a9d7dd2dc20aabcc0e1b1de87058'),
 'seven-aliases-cpp': ('experiments/v4160-seven-leaf-aggregate/run-normal/aggregate/NOT-FLASHABLE-candidate-aliases-cpp.o', '8b498700ff23f42d10383a87b4cef562b08b5c6db8c81c31077f395672be507f'),
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def verify_identity(key, raw):
    if sha(raw) != PINS[key][1]:
        raise ValueError('input identity mismatch: ' + key)


def load_inputs():
    data = {}
    for key, (path, expected) in PINS.items():
        raw = (ROOT / path).read_bytes()
        verify_identity(key, raw)
        data[key] = raw
    namespace = {}
    exec(compile(data['parser'], PARSER, 'exec'), namespace)
    return data, namespace['ELF']


class MemoryFile:
    def __init__(self, data): self.data = data
    def read_bytes(self): return self.data


def symbol(s, sections):
    i = s['index']
    return {'name': s['name'], 'value': s['value'], 'size': s['size'],
            'type': s['info'] & 15, 'binding': s['info'] >> 4,
            'visibility': s['other'] & 3, 'other': s['other'],
            'section_index': i, 'owner': sections[i]['name'] if 0 < i < len(sections) else None}


def inventory(ELF, raw):
    e = ELF(MemoryFile(raw))
    if e.kind != 1: raise ValueError('expected ET_REL')
    sections = []
    for s in e.sections:
        record = {k: v for k, v in s.items() if k not in ('index', 'name_offset', 'offset')}
        record['bytes_hex'] = None if s['type'] == 8 else e.data(s).hex()
        sections.append(record)
    symbols = []
    for table_index, entries in e.symbol_tables.items():
        for s in entries:
            record = symbol(s, e.sections)
            record['table'] = e.sections[table_index]['name']
            symbols.append(record)
    relocs = []
    cursor = 0
    for section in e.sections:
        if section['type'] not in (4, 9): continue
        count = section['size'] // section['entry_size']
        for r in e.relocations[cursor:cursor + count]:
            relocs.append({'relocation_section': section['name'], 'relocation_section_index': section['index'],
                           'owner': r['owner'], 'owner_index': section['info'], 'offset': r['offset'],
                           'type': r['type'], 'addend': r['addend'], 'symbol': symbol(r['symbol'], e.sections)})
        cursor += count
    counts = collections.Counter(s['name'] for s in e.sections)
    return {'sections': sections, 'symbols': symbols, 'relocations': relocs,
            'duplicate_section_names': {k: v for k, v in sorted(counts.items()) if v > 1},
            'elf_flags': e.flags}


def key(record): return json.dumps(record, sort_keys=True, separators=(',', ':'), ensure_ascii=True)


def delta(a, b):
    x = collections.Counter(map(key, a)); y = collections.Counter(map(key, b))
    return {'six_only': [{'count': n, 'record': json.loads(k)} for k, n in sorted((x-y).items())],
            'seven_only': [{'count': n, 'record': json.loads(k)} for k, n in sorted((y-x).items())],
            'six_count': len(a), 'seven_count': len(b), 'equal': x == y}


def build(data, ELF):
    inv = {k: inventory(ELF, v) for k, v in data.items() if k != 'parser'}
    comparisons = {}
    for variant in ('unplaced', 'aliases'):
        for lang in ('c', 'cpp'):
            a, b = inv['six-'+variant+'-'+lang], inv['seven-'+variant+'-'+lang]
            comparisons[variant+'-'+lang] = {
                'elf_flags': {'six': a['elf_flags'], 'seven': b['elf_flags']},
                'duplicate_section_names': {'six': a['duplicate_section_names'], 'seven': b['duplicate_section_names']},
                **{k: delta(a[k], b[k]) for k in ('sections', 'symbols', 'relocations')}}
    return {'status': 'diagnostic-not-accepted',
            'inputs': {k: {'path': p, 'sha256': h} for k, (p, h) in PINS.items()},
            'scope': 'ET_REL raw section bytes and headers (excluding file offset/name offset), symbols and RELA multisets; no semantic equivalence claim',
            'unknowns': ['source-level origin and provenance of individual records', 'final placement and relaxation', 'runtime behavior', 'whether any observed delta is acceptable'],
            'comparisons': comparisons}


def main():
    p = argparse.ArgumentParser(); p.add_argument('--output', required=True)
    args = p.parse_args()
    out = Path(args.output).resolve()
    if out.parent != HERE or out.suffix != '.json': raise ValueError('output must be a JSON direct child of this experiment')
    data, ELF = load_inputs()
    report = build(data, ELF)
    with out.open('x', encoding='utf-8', newline='\n') as f:
        json.dump(report, f, indent=2, sort_keys=True, ensure_ascii=True); f.write('\n')
    print('wrote', out)

if __name__ == '__main__': main()
