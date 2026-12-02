#!/usr/bin/env python3
"""Bounded observation of four pinned aggregate ET_REL files; never approval."""
import hashlib
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'experiments/v4160-eight-leaf-aggregate/run-work-01/aggregate'
PINS = {
 'NOT-FLASHABLE-unplaced-c.o': '4b030344c9d14a8f1ebc0854740f1741054446e5c90b06b83180b5a7ee5f60c5',
 'NOT-FLASHABLE-unplaced-cpp.o': '60805a406e263e18be992acd21e04b6c3a953f3b1ae5c2e87c897265b28f794c',
 'NOT-FLASHABLE-candidate-aliases-c.o': 'b141de29dccd8af198d4cbe38af122130926e6cf5c2d1539af34177c9e79fee8',
 'NOT-FLASHABLE-candidate-aliases-cpp.o': 'ac8428cb0fec3108a8953bb383ac4de58d9025b184a6de782a0a6d56d9ed505f',
}
SEC = '.text.tsl9_state_leaf_entry_10408'

def require(value, message):
    if not value: raise ValueError(message)

def pinned(raw, pin):
    require(hashlib.sha256(raw).hexdigest() == pin, 'pinned input bytes mismatch')

def observe(data):
    require(len(data) >= 52, 'header bounds')
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
    require(h[0][:7] == b'\x7fELF\x01\x01\x01' and h[1:3] == (1, 243) and h[3] == 1, 'ELF32 RISC-V ET_REL')
    require(h[8] == 52 and h[11] == 40 and 0 < h[12] and 0 < h[13] < h[12] and h[6]+40*h[12] <= len(data), 'section table')
    sections = [struct.unpack_from('<10I', data, h[6]+40*i) for i in range(h[12])]
    symtabs = [i for i, s in enumerate(sections) if s[1] == 2]
    require(len(symtabs) == 1 and not any(s[1] == 11 for s in sections), 'symbol table types/count')
    def contents(s):
        require(s[1] != 8 and s[4]+s[5] <= len(data), 'section bounds')
        return data[s[4]:s[4]+s[5]]
    def name(table, off):
        require(off < len(table), 'string offset')
        end = table.find(b'\0', off)
        require(end >= 0, 'string terminator')
        return table[off:end].decode('ascii')
    require(sections[h[13]][1] == 3, 'section name table')
    names = [name(contents(sections[h[13]]), s[0]) for s in sections]
    def unique(n):
        hits = [i for i, x in enumerate(names) if x == n]
        require(len(hits) == 1, 'section identity '+n)
        return hits[0]
    ix = unique(SEC); s = sections[ix]
    require(s[1:4] == (1, 6, 0) and s[5:10] == (10, 0, 0, 2, 0), 'leaf section metadata')
    require(contents(s) == bytes.fromhex('37050000034505008280'), 'leaf bytes mismatch')
    si = unique('.symtab'); sym = sections[si]
    require(si == symtabs[0], 'symbol table identity')
    require(sym[1] == 2 and sym[9] == 16 and sym[5] % 16 == 0 and sym[6] < len(sections) and sections[sym[6]][1] == 3, 'symbol table')
    strings = contents(sections[sym[6]]); blob = contents(sym)
    symbols = [struct.unpack_from('<IIIBBH', blob, i) for i in range(0,len(blob),16)]
    require(symbols and symbols[0] == (0,0,0,0,0,0), 'null symbol mismatch')
    snames = [name(strings, x[0]) for x in symbols]
    def symbol(n, attrs):
        hits = [i for i, x in enumerate(snames) if x == n]
        require(len(hits) == 1, 'symbol identity '+n)
        require(symbols[hits[0]][1:] == attrs, 'symbol attributes '+n)
        return hits[0]
    require(0 < ix < 0xff00, 'special leaf section index')
    symbol('tsl9_state_leaf_entry_10408', (0,10,0x12,0,ix))
    witness = symbol('tsl9_witness_10408', (0,0,0x10,2,0))
    ri = unique('.rela'+SEC); r = sections[ri]
    require(r[1:4] == (4,64,0) and r[5:10] == (48,si,ix,4,12), 'relocation section owner/link mismatch')
    # Include any additional REL/RELA targeting the leaf, regardless of section name.
    require([i for i,x in enumerate(sections) if x[1] in (4,9) and x[7] == ix] == [ri], 'unexpected leaf relocation section')
    rb = contents(r)
    entries = [struct.unpack_from('<IIi',rb,j) for j in range(0,len(rb),12)]
    require(entries == [(0,witness<<8|26,0),(0,51,0),(4,witness<<8|27,0),(4,51,0)], 'leaf relocations mismatch')
    return {'bytes': contents(s).hex(), 'function': [0,10,18,0,'leaf'], 'witness': [0,0,16,2,0], 'relocations': [[0,26,'witness',0],[0,51,'null',0],[4,27,'witness',0],[4,51,'null',0]]}

def main():
    report = {'passed': False, 'bounded_checks_passed': False, 'cases': {}, 'python_optimize': sys.flags.optimize, 'scope': '10408 leaf only; nonleaf not audited; provenance not approved'}
    try:
        for filename, pin in PINS.items():
            raw = (BASE/filename).read_bytes(); pinned(raw,pin)
            report['cases'][filename] = observe(raw)
        require(len({json.dumps(x,sort_keys=True) for x in report['cases'].values()}) == 1, 'case mismatch')
        report['bounded_checks_passed'] = True
    except (OSError, ValueError, struct.error, UnicodeError) as e:
        report['error'] = str(e)
    print(json.dumps(report,indent=2))
    return 1

if __name__ == '__main__': sys.exit(main())
