"""Bounded offline ELF32 observation; no compiler, execution, or hardware access.

Parser adapted manually from v4160-105c4-reloc-normalization-turn/observe.py.
"""
import hashlib
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'experiments/tsl9-feature-state-records/build/native-v1'
PIN = '60ad17d54a1a916c82c3a8145d29eb79363db703709a350b4d4178b5757efc26'
TARGET = 'tsl9_feature_state_records_provider_105c4'
TSEC = '.text.' + TARGET
A = '.text.tsl9_feature_external_10944'
B = '.text.tsl9_feature_state_records_block_10bde'


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def parse(data, mode):
    need(mode in ('def', 'undef'), 'invalid mode')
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
    need(h[8] == 52 and size == 40 and 0 < count <= 4096 and 0 < ni < count and off >= 52, 'section header')
    span(off, size * count)
    sections = [unpack('<10I', off + i * size) for i in range(count)]
    namesh = sections[ni]
    need(namesh[1] == 3 and namesh[5] <= 1048576, 'section strings')
    names = span(namesh[4], namesh[5])
    sn = [string(names, s[0]) for s in sections]
    need(sn[0] == '' and all(sn[1:]) and len(set(sn)) == len(sn), 'duplicate or empty section names')
    for s in sections:
        if s[1] != 8:
            span(s[4], s[5])
        need(s[1] != 9, 'unsupported SHT_REL')
    tables = [i for i, s in enumerate(sections) if s[1] == 2]
    need(len(tables) == 1, 'symbol table count')
    ti = tables[0]
    st = sections[ti]
    need(st[9] == 16 and st[5] % 16 == 0 and 0 < st[6] < count and sections[st[6]][1] == 3 and st[7] <= st[5] // 16, 'symbol table')
    strings = span(sections[st[6]][4], sections[st[6]][5])
    symbols = []
    for i, p in enumerate(range(st[4], st[4] + st[5], 16)):
        name, value, sz, info, other, shndx = unpack('<IIIBBH', p)
        need(shndx < count or shndx in (0xfff1, 0xfff2), 'symbol section index')
        need((info >> 4 == 0) == (i < st[7]), 'symbol local boundary')
        kind = ('UND', None) if shndx == 0 else ('ABS', None) if shndx == 0xfff1 else ('COMMON', None) if shndx == 0xfff2 else ('section', sn[shndx])
        symbols.append(dict(name=string(strings, name), value=value, size=sz, binding=info >> 4, type=info & 15, visibility=other & 3, other=other, section_index=shndx, kind=kind, entry_offset=p))
    matches = [i for i, s in enumerate(symbols) if s['name'] == TARGET]
    need(len(matches) == 1, 'missing or duplicate target symbol')
    target = matches[0]
    ts = symbols[target]
    need((ts['binding'], ts['type'], ts['visibility'], ts['other'], ts['value'], ts['size']) == ((1, 2, 0, 0, 0, 12) if mode == 'def' else (1, 0, 0, 0, 0, 0)), 'target symbol mismatch')
    if mode == 'def':
        need(ts['kind'] == ('section', TSEC), 'target section mismatch')
        sec = sections[ts['section_index']]
        need(sec[1] == 1 and sec[2] == 6 and ts['size'] <= sec[5], 'target section structure')
    else:
        need(ts['section_index'] == 0, 'target section mismatch')
    caller_bytes = {}
    for name, hi, lo, reg, expected_hi, expected_lo in (
        (A, 8, 12, 10, bytes.fromhex('17050000'), bytes.fromhex('13050500')),
        (B, 6, 10, 13, bytes.fromhex('97060000'), bytes.fromhex('93860600')),
    ):
        need(name in sn, 'missing caller section')
        sec = sections[sn.index(name)]
        need(sec[1] == 1 and sec[2] & 6 == 6, 'caller section structure')
        raw = span(sec[4], sec[5])
        need(len(raw) >= lo + 4, 'caller instruction bounds')
        hi_bytes, lo_bytes = raw[hi:hi + 4], raw[lo:lo + 4]
        hi_word, lo_word = struct.unpack('<I', hi_bytes)[0], struct.unpack('<I', lo_bytes)[0]
        need((hi_word & 127, (hi_word >> 7) & 31) == (0x17, reg) and
             (lo_word & 127, (lo_word >> 7) & 31, (lo_word >> 15) & 31) == (0x13, reg, reg) and
             hi_bytes == expected_hi and lo_bytes == expected_lo, 'caller instruction mismatch')
        caller_bytes[name] = raw
    relocs = []
    for i, s in enumerate(sections):
        if s[1] != 4:
            continue
        need(s[6] == ti and 0 < s[7] < count and s[9] == 12 and s[5] % 12 == 0, 'RELA structure')
        for p in range(s[4], s[4] + s[5], 12):
            roff, info, addend = unpack('<IIi', p)
            index, typ = info >> 8, info & 255
            need(typ in (16, 17, 23, 24, 44, 45), 'unsupported relocation type')
            width = 2 if typ in (44, 45) else 4
            need(index < len(symbols) and roff <= sections[s[7]][5] - width, 'RELA bounds')
            if sn[s[7]] not in (A, B):
                continue
            sym = symbols[index]
            canonical = (sn[s[7]], roff, typ, addend, sym['name'], sym['binding'], sym['visibility'], sym['other'], (*sym['kind'], sym['value']))
            relocs.append(dict(canonical=canonical, entry_offset=p, symbol_index=index))
    return dict(target=ts, target_index=target, relocs=relocs, symbols=symbols, sections=sections, section_names=sn, section_offset=off, caller_bytes=caller_bytes)


# Independently transcribed from build/native-v1/c/read.log disassembly and symbol table.
EXPECTED_DEF = [
    (A, 8, 23, 0, TARGET, 1, 0, 0, ('section', TSEC, 0)),
    (A, 12, 24, 0, '.Lfeature_state_records_literal_1094c', 0, 0, 0, ('section', A, 8)),
    (A, 18, 17, 0, 'tsl9_feature_external_1083c', 1, 0, 0, ('UND', None, 0)),
    (B, 6, 23, 0, TARGET, 1, 0, 0, ('section', TSEC, 0)),
    (B, 10, 24, 0, '.Lfeature_state_records_literal_10be4', 0, 0, 0, ('section', B, 6)),
    (B, 24, 45, 0, 'tsl9_feature_state_records_block_10bbe', 1, 0, 0, ('section', '.text.tsl9_feature_state_records_block_10bbe', 0)),
]
EXPECTED_UNDEF = [tuple((*r[:8], ('UND', None, 0))) if r[4] == TARGET else r for r in EXPECTED_DEF]


def check(data, mode):
    result = parse(data, mode)
    need([r['canonical'] for r in result['relocs']] == (EXPECTED_DEF if mode == 'def' else EXPECTED_UNDEF), 'caller relocation mismatch')
    return result


def compare(definition, undefined):
    need(definition is not None and undefined is not None, 'paired objects required')
    a, b = parse(definition, 'def'), parse(undefined, 'undef')
    need(a['caller_bytes'] == b['caller_bytes'], 'caller bytes mismatch')
    need([r['canonical'] for r in a['relocs']] == EXPECTED_DEF and
         [r['canonical'] for r in b['relocs']] == EXPECTED_UNDEF, 'caller relocation mismatch')
    return {'definition': [r['canonical'] for r in a['relocs']], 'undefined': [r['canonical'] for r in b['relocs']], 'target_delta': 'defined FUNC size 12 -> undefined NOTYPE size 0'}


def run():
    out = {'passed': False, 'scope': 'historical object parsing only; no actual split compile, link, target or hardware'}
    try:
        receipt_bytes = (BASE / 'measurement.json').read_bytes()
        need(sha(receipt_bytes) == PIN, 'receipt pin mismatch')
        receipt = json.loads(receipt_bytes)
        objects = {m: (BASE / m / 'unit.o').read_bytes() for m in ('c', 'cpp')}
        for m, data in objects.items():
            need(sha(data) == receipt['modes'][m]['artifacts']['unit.o']['sha256'], m + ' object hash mismatch')
        out['historical'] = {m: [r['canonical'] for r in check(data, 'def')['relocs']] for m, data in objects.items()}
        out['object_sha256'] = {m: sha(data) for m, data in objects.items()}
        out['error'] = 'no actual paired defined/undefined objects supplied'
    except (OSError, ValueError, KeyError, TypeError, UnicodeError, struct.error) as e:
        out['error'] = str(e)
    return out


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
    sys.exit(1)
