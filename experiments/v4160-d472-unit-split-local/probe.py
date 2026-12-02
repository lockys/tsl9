#!/usr/bin/env python3
"""Offline, bounded observational projection of one formal ET_REL unit."""
import collections
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / 'src/native/receive/state_leaf_reads.c'
MANIFEST = ROOT / 'src/source-build-manifest.json'
READER = ROOT / 'experiments/tsl9-feature-dispatch-tree/elf_reader-v4.py'
TOOL = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe')
PINS = {SRC: '28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487', MANIFEST: '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739', READER: '2f7a5dc2d4eeb823e0e4c63f81b3c4fdcffe7cbb39262dc7f6731be675016b15', TOOL: '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6'}
NAME = 'tsl9_state_leaf_entry_d472'
SECTION = '.text.' + NAME
ADDRSIG = {
    'original': (45, 'f3d14bda47eb3a973dc7f5e9ee28a98ff8d55faa5d17942c6b28abcc39cd116b'),
    'split': (44, '7648d0df1cd364fc17d16e2779cb158eef04bccdf85e3144d058547d6c73bddf'),
}
BLOCK = b'''REGION void tsl9_state_leaf_entry_d472(void)
{
    REGS;
    CALL_PORT(".option push\\n.option norvc\\nauipc a0, 0x1ffff\\n.option pop\\n");
    a0 = *(volatile uint16_t *)(uintptr_t)(a0 - 1296u); LIVE;
    CALL_PORT("ret");
    __builtin_unreachable();
}'''

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def split(raw):
    require(sha(raw) == PINS[SRC], 'source hash mismatch')
    require(raw.count(BLOCK) == 1, 'definition not unique')
    return raw.replace(BLOCK, b'', 1)

def inputs():
    data = {p: p.read_bytes() for p in PINS}
    for p, raw in data.items():
        require(sha(raw) == PINS[p], 'hash mismatch: ' + str(p))
    m = json.loads(data[MANIFEST])
    units = [u for u in m['native_units'] if u['curated_unit'] == 'src/native/receive/state_leaf_reads.c']
    require(len(units) == 1 and units[0]['name'] == 'state-leaf-reads' and units[0]['profile'] == 'queue-consumer-a0-a5', 'unit/profile mismatch')
    files = [f for f in m['files'] if f['destination'] == 'src/native/receive/state_leaf_reads.c']
    require(len(files) == 1 and files[0]['sha256'] == PINS[SRC], 'manifest source mismatch')
    ns = {'__name__': 'reader'}
    exec(compile(data[READER], str(READER), 'exec'), ns)
    return data[SRC], m['code_profiles']['queue-consumer-a0-a5'], ns['ELF']

def decode_addrsig(data, symbol_count):
    # ELF32 symbol indices: at most five ULEB128 bytes and 32 value bits.
    require(len(data) <= 4096 and 0 <= symbol_count <= 4096, 'addrsig bound')
    indices = []
    pos = 0
    while pos < len(data):
        value = 0
        for i in range(5):
            require(pos < len(data), 'truncated addrsig ULEB128')
            byte = data[pos]; pos += 1
            require(i != 4 or (byte & 0xf0) == 0, 'addrsig ULEB128 overflow')
            value |= (byte & 0x7f) << (7 * i)
            if not byte & 0x80:
                break
        else:
            raise ValueError('addrsig ULEB128 length')
        require(value < symbol_count, 'addrsig symbol index out of range')
        indices.append(value)
    return indices

def project_addrsig(e, section, symbols):
    tables = [s for s in e.sections if s['type'] == 2]
    require(len(tables) == 1 and section['link'] == tables[0]['index'], 'addrsig symbol table link')
    return [symbols[i] for i in decode_addrsig(e.data(section), len(symbols))]

def compare_addrsig(original, split_symbols):
    require(sum(s[0] == NAME for s in original) == 1, 'addrsig baseline leaf count')
    require(all(s[0] != NAME for s in split_symbols), 'addrsig split contains leaf')
    require([s for s in original if s[0] != NAME] == split_symbols, 'addrsig projection differs')

def project(e, form):
    require(e.header[0] == 1 and not e.program_headers, 'not ET_REL')
    require(len(e.sections) <= 512 and len(e.symbols) <= 4096 and len(e.relocations) <= 4096, 'inventory bound')
    require(len({s['name'] for s in e.sections}) == len(e.sections), 'duplicate section names')
    names = {s['name'] for s in e.sections}
    require((SECTION in names) == (form == 'original'), 'leaf section presence')
    def owner(i):
        if i == 0: return 'UND'
        if i == 0xfff1: return 'ABS'
        require(0 < i < len(e.sections), 'symbol owner bound')
        return e.sections[i]['name']
    refs = {r['symbol'] for r in e.relocations}
    symbols = []
    for s in e.symbols:
        n, own = s['name'], owner(s['section'])
        if re.fullmatch(r'\$[xd]\.[0-9]+', n, flags=re.ASCII):
            require(s['info'] == s['other'] == s['size'] == 0 and s['index'] not in refs and own not in ('UND', 'ABS') and s['value'] < e.sections[s['section']]['size'], 'unsafe mapping symbol')
            n = n[:2] + '.<n>'
        if s['info'] == 4:
            require(n == form + '.c' and own == 'ABS' and s['value'] == s['size'] == s['other'] == 0, 'file symbol')
            n = '<source>'
        symbols.append((n, s['value'], s['size'], s['info'], s['other'], own))
    leaf = [s for s in symbols if s[0] == NAME]
    require(leaf == ([(NAME, 0, 10, 18, 0, SECTION)] if form == 'original' else []), 'leaf symbol')
    sections = []
    addrsig = None
    addrsig_symbols = None
    for s in e.sections:
        typ = s['type']
        require(not s['flags'] & (0x80 | 0x200), 'unsupported group/link-order')
        require(typ in (0, 1, 2, 3, 4, 0x70000003, 0x6fff4c03), 'unsupported section type')
        require(s['address'] == 0, 'section address')
        if typ == 0x6fff4c03:
            require(s['name'] == '.llvm_addrsig', 'unknown addrsig')
            addrsig = (s['size'], sha(e.data(s)))
            addrsig_symbols = project_addrsig(e, s, symbols)
        if s['name'] == SECTION:
            require((typ, s['flags'], s['size'], s['align'], e.data(s)) == (1, 6, 10, 2, bytes.fromhex('17f5ff1f035505af8280')), 'leaf bytes/metadata')
        if typ not in (0, 2, 3, 4, 0x6fff4c03) and s['name'] != SECTION:
            require(s['link'] == 0 and s['info'] == 0, 'unsupported retained link')
            sections.append((s['name'], typ, s['flags'], s['address'], s['size'], s['align'], s['entsize'], e.data(s)))
    rels = []
    for r in e.relocations:
        require(0 < r['section'] < len(e.sections) and 0 <= r['symbol'] < len(symbols), 'relocation index')
        sec = e.sections[r['section']]
        require(sec['name'] != SECTION and 0 <= r['offset'] < sec['size'], 'relocation owner/offset')
        target = symbols[r['symbol']]
        require(target[5] != SECTION, 'incoming leaf relocation unsupported')
        rels.append((sec['name'], r['offset'], r['type'], r['addend'], target))
    expected_leaf = collections.Counter([(NAME, 0, 10, 18, 0, SECTION), ('$x.<n>', 0, 0, 0, 0, SECTION)]) if form == 'original' else collections.Counter()
    require(collections.Counter(s for s in symbols if s[5] == SECTION) == expected_leaf, 'unexpected leaf-owned symbols')
    require(addrsig == ADDRSIG[form], 'addrsig observation mismatch')
    require(all(s['entsize'] == 12 and s['size'] % 12 == 0 for s in e.sections if s['type'] == 4), 'RELA structure')
    require(sum(s['size'] // 12 for s in e.sections if s['type'] == 4) == len(rels), 'RELA count')
    retained = collections.Counter(s for s in symbols if s[5] != SECTION)
    require(len(sections) == 48 and sum(retained.values()) == 92 and len(rels) == 10, 'projection inventory changed')
    return sections, retained, rels, addrsig, addrsig_symbols

def compare(a, b):
    pa, pb = project(a, 'original'), project(b, 'split')
    require(pa[:3] == pb[:3], 'retained projection differs')
    compare_addrsig(pa[4], pb[4])
    return {'sections': len(pa[0]), 'symbols': sum(pa[1].values()), 'relocations': len(pa[2]), 'addrsig_original': pa[3], 'addrsig_split': pb[3], 'addrsig_records': [len(pa[4]), len(pb[4])]} 

def run():
    raw, flags, ELF = inputs()
    results = {}
    with tempfile.TemporaryDirectory(prefix='d472-unit-') as tmp:
        d = Path(tmp)
        (d / 'original.c').write_bytes(raw)
        (d / 'split.c').write_bytes(split(raw))
        env = os.environ.copy(); env.update(TEMP=tmp, TMP=tmp, TMPDIR=tmp)
        for lang in ('c', 'cpp'):
            objects = []
            for form in ('original', 'split'):
                out = d / (lang + '-' + form + '.o')
                cmd = [str(TOOL), *flags[lang], '-c', str(d / (form + '.c')), '-o', str(out)]
                p = subprocess.run(cmd, cwd=d, env=env, capture_output=True, text=True, timeout=120)
                require(p.returncode == 0, 'compile failed: ' + repr(cmd) + '\n' + p.stderr)
                if p.stderr:
                    print(f'compiler stderr [{lang} {form}]:\n{p.stderr}', file=sys.stderr)
                data = out.read_bytes()
                objects.append(ELF(data))
                print(f'object sha256 [{lang} {form}]: {sha(data)}', file=sys.stderr, flush=True)
            results[lang] = compare(*objects)
    return results

if __name__ == '__main__':
    try:
        require(len(sys.argv) == 1, 'no arguments')
        observations = run()
        print(json.dumps({'status': 'BOUNDED_OBSERVATION_MATCHED', 'replacement_unit_tested': False,
                          'link_tested': False, 'abi_tested': False, 'full_bin_tested': False,
                          'scope': 'retained projection only; not full ELF or link equivalence',
                          'observations': observations}, indent=2))
    except Exception as exc:
        print('FAIL:', exc, file=sys.stderr)
        sys.exit(1)
