"""Offline, bounded ELF32 RELA observation of receipt-pinned historical objects."""
import hashlib
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'experiments/tsl9-feature-state-records/build/native-v1'
PIN = '60ad17d54a1a916c82c3a8145d29eb79363db703709a350b4d4178b5757efc26'
TARGET = 'tsl9_feature_state_records_provider_105c4'


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def parse(data):
    def unpack(fmt, off):
        need(0 <= off <= len(data) - struct.calcsize(fmt), 'out of bounds')
        return struct.unpack_from(fmt, data, off)
    def span(off, size):
        need(0 <= off <= len(data) and 0 <= size <= len(data) - off, 'out of bounds')
        return data[off:off + size]
    def string(table, off):
        need(off < len(table), 'string offset')
        end = table.find(b'\0', off)
        need(end >= 0 and end - off <= 1024, 'unterminated string')
        return table[off:end].decode('ascii')
    h = unpack('<16sHHIIIIIHHHHHH', 0)
    need(h[0][:7] == b'\x7fELF\x01\x01\x01' and h[1:4] == (1, 243, 1), 'ELF identity')
    off, size, count, ni = h[6], h[11], h[12], h[13]
    need(h[8] == 52 and size == 40 and 0 < count <= 4096 and 0 < ni < count, 'section header')
    span(off, size * count)
    sections = [unpack('<10I', off + i * size) for i in range(count)]
    namesh = sections[ni]
    need(namesh[1] == 3 and namesh[5] <= 1048576, 'section strings')
    names = span(namesh[4], namesh[5])
    sn = [string(names, s[0]) for s in sections]
    need(len(set(sn)) == len(sn), 'duplicate section names')
    for s in sections:
        if s[1] != 8:
            span(s[4], s[5])
    tables = [i for i, s in enumerate(sections) if s[1] == 2]
    need(len(tables) == 1, 'symbol table count')
    ti = tables[0]
    st = sections[ti]
    need(st[9] == 16 and st[5] % 16 == 0 and st[6] < count and sections[st[6]][1] == 3, 'symbol table')
    strh = sections[st[6]]
    strings = span(strh[4], strh[5])
    symbols = []
    for p in range(st[4], st[4] + st[5], 16):
        name, value, sz, info, other, shndx = unpack('<IIIBBH', p)
        need(shndx < count or shndx >= 0xff00, 'symbol section index')
        symbols.append(dict(name=string(strings, name), value=value, size=sz, binding=info >> 4, type=info & 15, section_index=shndx, section=sn[shndx] if shndx < count else 'special', entry_offset=p))
    matches = [i for i, s in enumerate(symbols) if s['name'] == TARGET]
    need(len(matches) == 1, 'missing or duplicate target symbol')
    target = matches[0]
    ts = symbols[target]
    need(ts['binding'] == 1 and ts['type'] == 2 and 0 < ts['section_index'] < count, 'target symbol structure')
    sec = sections[ts['section_index']]
    need(sn[ts['section_index']] == '.text.' + TARGET and sec[1] == 1 and sec[2] == 6 and ts['value'] + ts['size'] <= sec[5] and ts['size'] > 0, 'target section structure')
    relocs = []
    for i, s in enumerate(sections):
        if s[1] != 4:
            continue
        need(s[6] == ti and 0 < s[7] < count and s[9] == 12 and s[5] % 12 == 0, 'RELA structure')
        for p in range(s[4], s[4] + s[5], 12):
            roff, info, addend = unpack('<IIi', p)
            index, typ = info >> 8, info & 255
            need(index < len(symbols) and roff < sections[s[7]][5], 'RELA bounds')
            relocs.append(dict(relocation_section=sn[i], section=sn[s[7]], section_index=s[7], offset=roff, type=typ, symbol_index=index, addend=addend, entry_offset=p))
    refs = [r for r in relocs if r['symbol_index'] == target]
    need(refs, 'missing target relocations')
    for r in refs:
        r['symbol'] = {k: v for k, v in ts.items() if k != 'entry_offset'}
        anchors = []
        for low in relocs:
            sym = symbols[low['symbol_index']]
            if low['section_index'] == r['section_index'] and low['type'] in (24, 25) and sym['section_index'] == r['section_index'] and sym['value'] == r['offset']:
                anchors.append(dict(offset=low['offset'], type=low['type'], addend=low['addend'], symbol_index=low['symbol_index'], symbol={k: v for k, v in sym.items() if k != 'entry_offset'}))
        r['lo12_anchors'] = anchors
    return {'target_index': target, 'target': ts, 'section_header_offset': off + ts['section_index'] * size, 'references': refs}


def check(data):
    result = parse(data)
    refs = result['references']
    # Exact historical signature; offsets and section names pin the caller-side observation.
    signature = [(r['section'], r['offset'], r['type'], r['addend'], [(a['offset'], a['type'], a['addend'], a['symbol']['binding'], a['symbol']['type'], a['symbol']['name']) for a in r['lo12_anchors']]) for r in refs]
    need(signature == EXPECTED, 'target relocation signature mismatch')
    return result


EXPECTED = [
    ('.text.tsl9_feature_external_10944', 8, 23, 0, [(12, 24, 0, 0, 0, '.Lfeature_state_records_literal_1094c')]),
    ('.text.tsl9_feature_state_records_block_10bde', 6, 23, 0, [(10, 24, 0, 0, 0, '.Lfeature_state_records_literal_10be4')]),
]


def run():
    out = {'passed': False, 'historical_observation': False, 'scope': 'historical ELF structure only; no transformed object or equivalence claim'}
    try:
        receipt_bytes = (BASE / 'measurement.json').read_bytes()
        need(sha(receipt_bytes) == PIN, 'receipt pin mismatch')
        receipt = json.loads(receipt_bytes)
        objects = {m: (BASE / m / 'unit.o').read_bytes() for m in ('c', 'cpp')}
        for m, data in objects.items():
            need(sha(data) == receipt['modes'][m]['artifacts']['unit.o']['sha256'], m + ' object hash mismatch')
        same = objects['c'] == objects['cpp']
        results = {m: check(objects[m]) for m in ('c',) if same} if same else {m: check(objects[m]) for m in objects}
        base = objects['c']
        result = results['c']
        ref = result['references'][0]
        def mutate(pos, fmt, value):
            b = bytearray(base)
            struct.pack_into(fmt, b, pos, value)
            return bytes(b)
        info = (ref['symbol_index'] << 8) | ref['type']
        controls = {
            'target_symbol_index': mutate(ref['entry_offset'] + 4, '<I', info & 255),
            'target_addend': mutate(ref['entry_offset'] + 8, '<i', ref['addend'] + 1),
            'target_section_flags': mutate(result['section_header_offset'] + 8, '<I', 2),
            'missing_target': mutate(result['target']['entry_offset'], '<I', 0),
        }
        out['controls'] = {}
        for name, changed in controls.items():
            try:
                check(changed)
            except (ValueError, UnicodeError, struct.error) as e:
                out['controls'][name] = {'rejected': True, 'reason': str(e)}
            else:
                out['controls'][name] = {'rejected': False}
        need(all(x['rejected'] for x in out['controls'].values()), 'mutation accepted')
        out.update(historical_observation=True, receipt_sha256=sha(receipt_bytes), object_sha256={m: sha(b) for m, b in objects.items()}, identical_bytes=same, analysis=results)
    except (OSError, ValueError, KeyError, TypeError, UnicodeError, struct.error) as e:
        out['error'] = str(e)
    return out


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
    sys.exit(1)
