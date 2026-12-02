#!/usr/bin/env python3
"""Fail-closed, bounded ET_REL projection; no target execution."""
import collections
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TOOL = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe')
SRC = 'src/native/receive/record_continuations.c'
READER = 'experiments/tsl9-feature-dispatch-tree/elf_reader-v4.py'
SPEC = 'experiments/tsl9-record-continuations/spec-v1.json'
PINS = {
    SRC: '8f3e6bf141c89a8236e9eb075aa7d6af604c58e7ff8aec5b382462dd5a52d85e',
    'src/source-manifest.json': '30e7076ed9fa896f5745024ab6fa0a9f016124a2dd11ae12fe566e2107f06479',
    'src/source-build-manifest.json': '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739',
    SPEC: '9207967d0689aca3c11a779ac1459bf0e00cc5de8487aca8fb3c18ae2c25180e',
    READER: '2f7a5dc2d4eeb823e0e4c63f81b3c4fdcffe7cbb39262dc7f6731be675016b15',
}
CLANG_SHA = '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6'
NAMES = ('tsl9_record_helpers_provider_bd46', 'tsl9_record_helpers_provider_bd50')
LEAVES = {'.text.' + NAMES[0]: bytes.fromhex('170500201305b51c8280'),
          '.text.' + NAMES[1]: bytes.fromhex('170500201305051c8280')}
BLOCKS = tuple(('REGION void ' + name + '(void)\n{\n'
    '    REGS;\n    PORT(".option push\\n.option norvc\\nauipc a0, 0x20000\\n.option pop\\n");\n'
    '    a0 = a0 + UINT32_C(0x' + value + '); LIVE;\n'
    '    PORT(".option push\\n.option rvc\\nret\\n.option pop\\n");\n'
    '    __builtin_unreachable();\n}').encode() for name, value in zip(NAMES, ('000001cb', '000001c0')))
INCOMING = collections.Counter([
    ('.text.tsl9_record_continuations_block_ee58', 8, 17, 0, NAMES[1]),
    ('.text.tsl9_record_helpers_provider_ee9a', 4, 17, 0, NAMES[1]),
    ('.text.tsl9_record_continuations_block_ef5c', 0, 17, 0, NAMES[0]),
])
WIDTHS = {16: 4, 17: 4, 23: 4, 24: 4, 25: 4, 44: 2, 45: 2}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def pinned(path, expected):
    data = path.read_bytes()
    require(digest(data) == expected, 'hash mismatch: ' + str(path))
    return data


def split_source(raw):
    require(digest(raw) == PINS[SRC], 'source identity')
    for block in BLOCKS:
        require(raw.count(block) == 1, 'source block not unique')
        raw = raw.replace(block, b'', 1)
    return raw


def snapshot_inputs():
    data = {p: pinned(ROOT / p, sha) for p, sha in PINS.items()}
    manifest = json.loads(data['src/source-manifest.json'])
    build = json.loads(data['src/source-build-manifest.json'])
    spec = json.loads(data[SPEC])
    files = [x for x in manifest['files'] if x.get('destination') == SRC]
    bfiles = [x for x in build['files'] if x.get('destination') == SRC]
    units = [x for x in build['native_units'] if x.get('curated_unit') == SRC]
    require(len(files) == len(bfiles) == len(units) == 1, 'manifest uniqueness')
    require(files[0]['sha256'] == files[0]['origin_sha256'] == bfiles[0]['sha256'] == digest(data[SRC]) and files[0]['replacements'] == [], 'manifest identity')
    require(units[0]['profile'] == spec['profile'] and build['code_profiles'][spec['profile']] == spec['flags'], 'profile mismatch')
    require(spec['tools']['clang.exe'] == CLANG_SHA and spec['reader_sha256'] == PINS[READER], 'spec tool pins')
    pinned(TOOL, CLANG_SHA)
    pinned(TOOL.parent.parent / 'lib/clang/18/include/stdint.h', spec['stdint_sha256'])
    ns = {'__name__': 'pinned_reader'}
    exec(compile(data[READER], 'pinned-reader', 'exec'), ns)
    return data, spec, ns['ELF']


def owner(e, index):
    if index == 0:
        return 'UND'
    if index == 0xfff1:
        return 'ABS'
    require(0 < index < len(e.sections) and index < 0xff00, 'unsupported symbol owner')
    return e.sections[index]['name']


def symbols(e, form):
    refs = {r['symbol'] for r in e.relocations}
    result = []
    for s in e.symbols:
        name = s['name']
        section = owner(e, s['section'])
        m = re.fullmatch(r'\$(x|d)\.[0-9]+', name, flags=re.ASCII)
        if m:
            require(s['info'] == 0 and s['other'] == 0 and s['size'] == 0, 'mapping attributes')
            require(s['section'] not in (0, 0xfff1) and e.sections[s['section']]['type'] in (1, 0x70000003), 'mapping owner')
            require(m.group(1) != 'x' or e.sections[s['section']]['flags'] & 4, 'code mapping owner')
            require(s['value'] < e.sections[s['section']]['size'], 'mapping offset')
            require(s['index'] not in refs, 'mapping symbol referenced')
            name = '$' + m.group(1) + '.<n>'
        if s['info'] & 15 == 4:
            require(name == form + '.c' and s['info'] == 4 and s['other'] == 0 and s['section'] == 0xfff1 and s['value'] == 0 and s['size'] == 0, 'STT_FILE identity')
            name = '<source>'
        if s['info'] & 15 == 2:
            require(s['section'] not in (0, 0xfff1), 'undefined function')
            sec = e.sections[s['section']]
            require(sec['name'].startswith('.text') and sec['type'] == 1 and sec['flags'] & 6 == 6, 'function owner')
            require(s['value'] <= sec['size'] and s['size'] <= sec['size'] - s['value'], 'function extent')
        result.append((name, s['value'], s['size'], s['info'], s['other'], section))
    return result


def section_inventory(e):
    require(e.header[0] == 1 and not e.program_headers, 'ET_REL required')
    require(len(e.sections) > 1 and len({s['name'] for s in e.sections}) == len(e.sections), 'section uniqueness')
    require(all(s['index'] == i for i, s in enumerate(e.sections)), 'section indices')
    tables = [s for s in e.sections if s['type'] == 2]
    require(len(tables) == 1, 'single symtab')
    tab = tables[0]
    require(0 < tab['link'] < len(e.sections) and e.sections[tab['link']]['type'] == 3 and tab['name'] == '.symtab', 'symtab link')
    require(tab['info'] <= len(e.symbols) and all((s['info'] >> 4 == 0) == (i < tab['info']) for i, s in enumerate(e.symbols)), 'symtab local boundary')
    require([s['index'] for s in e.symbols] == list(range(len(e.symbols))), 'symbol indices')
    require(e.sections[e.header[12]]['type'] == 3 and e.header[12] == tab['link'], 'section string table')
    records = []
    for s in e.sections:
        typ, flags = s['type'], s['flags']
        require(not flags & (0x80 | 0x200), 'unsupported LINK_ORDER/GROUP')
        require(typ in (0, 1, 2, 3, 4, 0x70000003, 0x6fff4c03), 'unsupported section type')
        require(s['address'] == 0, 'section address')
        if typ == 1:
            require(flags in (0, 6, 0x30), 'unsupported PROGBITS flags')
        if typ == 0x70000003:
            require(s['name'] == '.riscv.attributes' and flags == 0, 'unsupported attributes')
        if typ == 0:
            require(s['index'] == 0 and all(s[k] == 0 for k in ('flags', 'size', 'link', 'info', 'align', 'entsize')), 'null section')
        elif typ == 4:
            require(flags == 0x40 and s['link'] == tab['index'] and 0 < s['info'] < len(e.sections), 'RELA links/flags')
            target = e.sections[s['info']]
            require(target['type'] == 1 and s['name'] == '.rela' + target['name'] and s['entsize'] == 12 and s['size'] % 12 == 0, 'RELA owner')
        elif typ == 2:
            require(flags == 0 and s['entsize'] == 16 and s['size'] == len(e.symbols)*16, 'symtab metadata')
        elif typ == 0x6fff4c03:
            require(s['name'] == '.llvm_addrsig' and flags == 0x80000000 and s['link'] == tab['index'] and s['info'] == 0 and s['size'] == 0, 'unsupported addrsig')
        else:
            require(s['link'] == 0 and s['info'] == 0, 'unsupported section link/info')
            if typ == 3:
                require(s['index'] == tab['link'] and s['name'] == '.strtab' and flags == 0, 'unsupported string table')
        # Structural table bytes/size and symtab local boundary change legitimately.
        size = None if typ in (2, 3) else s['size']
        link = e.sections[s['link']]['name'] if s['link'] else ''
        info = e.sections[s['info']]['name'] if typ == 4 else (None if typ == 2 else s['info'])
        content = e.data(s) if typ not in (2, 3, 4, 8) else None
        records.append((s['name'], typ, flags, s['address'], size, link, info, s['align'], s['entsize'], content))
    return records


def project(e, form):
    sections = section_inventory(e)
    syms = symbols(e, form)
    removed = set(LEAVES)
    names = {x[0] for x in sections}
    require((removed <= names) if form == 'original' else not (removed & names), 'leaf section presence')
    for name, raw in LEAVES.items():
        leaf = [x for x in sections if x[0] == name]
        if form == 'original':
            require(leaf == [(name, 1, 6, 0, 10, '', 0, 2, 0, raw)], 'leaf section metadata/bytes')
    for name in NAMES:
        expected = (name, 0, 10, 18, 0, '.text.' + name) if form == 'original' else (name, 0, 0, 16, 0, 'UND')
        require([s for s in syms if s[0] == name] == [expected], 'leaf symbol attributes/uniqueness')
    file_syms = [s for s in syms if s[0] == '<source>']
    require(len(file_syms) == 1, 'file symbol count')
    if form == 'original':
        for leaf in removed:
            in_leaf = [s for s in syms if s[5] == leaf]
            require(collections.Counter(in_leaf) == collections.Counter([('$x.<n>', 0, 0, 0, 0, leaf), (leaf[6:], 0, 10, 18, 0, leaf)]), 'leaf symbols')
    projected_syms = collections.Counter(s for s in syms if s[0] not in NAMES and s[5] not in removed)
    rels, incoming = [], collections.Counter()
    require(len(e.relocations) == 28, 'relocation count')
    for r in e.relocations:
        require(0 < r['section'] < len(e.sections) and 0 <= r['symbol'] < len(syms), 'relocation indices')
        sec = e.sections[r['section']]
        t = r['type']
        require(t in WIDTHS and r['offset'] >= 0 and r['offset'] + WIDTHS[t] <= sec['size'], 'relocation type/extent')
        target = syms[r['symbol']]
        require(target[3] & 15 != 4, 'relocation to STT_FILE unsupported')
        require(syms.count(target) == 1, 'ambiguous relocation symbol')
        key = (sec['name'], r['offset'], t, r['addend'], target[0])
        if target[0] in NAMES:
            incoming[key] += 1
            target = ('<leaf>', target[0])
        rels.append((sec['name'], r['offset'], t, r['addend'], target))
    require(incoming == INCOMING, 'incoming relocation multiset')
    require(len([s for s in sections if s[2] & 2 and s[0] not in removed]) == 32, 'retained alloc count')
    require(sum(1 for s in projected_syms.elements() if s[3] & 15 == 2) == 31, 'retained function count')
    # Ensure the parser's flattened sequence represents every RELA record.
    require(sum(s['size'] // 12 for s in e.sections if s['type'] == 4) == len(rels), 'RELA accounting')
    return ([s for s in sections if s[0] not in removed], projected_syms, rels)


def compare(a, b):
    require(a.header[6] == b.header[6] and a.header[3] == b.header[3] == 0, 'ELF flags/entry')
    pa, pb = project(a, 'original'), project(b, 'split')
    require(pa[0] == pb[0], 'retained section sequence/metadata/bytes')
    require(pa[1] == pb[1], 'symbol multiset')
    require(pa[2] == pb[2], 'RELA sequence/targets')


def checked_run(cmd, **kwargs):
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=120, **kwargs)
    require(p.returncode == 0, 'compiler failed: ' + repr(cmd) + '\n' + p.stdout + p.stderr)
    return p


def compile_pair(work, data, spec, ELF, runner=checked_run):
    raw = data[SRC]
    (work / 'original.c').write_bytes(raw)
    (work / 'split.c').write_bytes(split_source(raw))
    env = os.environ.copy()
    env.update(TEMP=str(work), TMP=str(work), TMPDIR=str(work))
    snapshots, failures = {}, []
    for lang in ('c', 'cpp'):
        for form in ('original', 'split'):
            obj = work / (lang + '-' + form + '.o')
            cmd = [str(TOOL), *spec['flags'][lang], '-c', str(work / (form + '.c')), '-o', str(obj)]
            try:
                runner(cmd, cwd=work, env=env)
                raw_obj = obj.read_bytes()  # same immutable snapshot for hash and parser
                snapshots[lang, form] = raw_obj
                print(lang, form, 'sha256', digest(raw_obj), flush=True)
            except Exception as exc:
                failures.append(lang + '/' + form + ': ' + str(exc))
    for lang in ('c', 'cpp'):
        if all((lang, form) in snapshots for form in ('original', 'split')):
            try:
                compare(*(ELF(snapshots[lang, form]) for form in ('original', 'split')))
            except Exception as exc:
                failures.append(lang + '/projection: ' + str(exc))
    require(not failures and len(snapshots) == 4, '; '.join(failures) or 'incomplete language suite')
    return {'c': True, 'cpp': True}


def main():
    require(len(sys.argv) == 1, 'no arguments accepted')
    data, spec, ELF = snapshot_inputs()
    print('inputs', {p: digest(b) for p, b in data.items()}, 'clang', CLANG_SHA, flush=True)
    with tempfile.TemporaryDirectory(prefix='bd46-projection-') as tmp:
        compile_pair(Path(tmp), data, spec, ELF)
    print('PASS: C11 and C++17 bounded ET_REL projection')


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print('FAIL:', exc, file=sys.stderr)
        sys.exit(1)
