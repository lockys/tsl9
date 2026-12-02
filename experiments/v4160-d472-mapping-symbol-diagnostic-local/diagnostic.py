#!/usr/bin/env python3
"""Fresh, offline raw mapping-symbol diagnostic; not a link proof."""
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import tempfile
import types

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PRIOR = ROOT / 'experiments/v4160-d472-split-reloc-link-local/probe.py'
PRIOR_HASH = '8d0a23db1f77e58f73d01b18013f1eae2a9d8a7e7582372095a8e41cc172ae57'
NAME = 'tsl9_state_leaf_entry_d472'
SECTION = '.text.' + NAME


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def independent(raw):
    """Bounded ELF32 LE symbol and REL/RELA decoder, separate from pinned reader."""
    need(len(raw) <= 16 * 1024 * 1024 and raw[:16] == b'\x7fELF\x01\x01\x01' + bytes(9), 'ELF identity/size')
    def unpack(fmt, off):
        need(0 <= off <= len(raw) - struct.calcsize(fmt), 'ELF bounds')
        return struct.unpack_from(fmt, raw, off)
    h = unpack('<16sHHIIIIIHHHHHH', 0)
    need(h[1] == 1 and h[2] == 243 and h[3] == 1 and h[11] == 40 and 0 < h[12] <= 512 and h[13] < h[12], 'ELF header')
    sh = [unpack('<10I', h[6] + 40*i) for i in range(h[12])]
    def data(s):
        need(s[4] <= len(raw) and s[5] <= len(raw)-s[4], 'section bounds')
        return raw[s[4]:s[4]+s[5]]
    def text(table, off):
        need(off < len(table), 'string offset')
        end = table.find(b'\0', off)
        need(end >= 0, 'string termination')
        return table[off:end].decode('ascii')
    need(sh[h[13]][1] == 3, 'section name table')
    names = data(sh[h[13]])
    sections = [{'index': i, 'name': text(names, s[0]), 'size': s[5]} for i, s in enumerate(sh)]
    tables = [(i,s) for i,s in enumerate(sh) if s[1] == 2]
    need(len(tables) == 1, 'symbol table count')
    ti, symtab = tables[0]
    need(symtab[9] == 16 and symtab[5] % 16 == 0 and symtab[5] // 16 <= 4096 and symtab[6] < len(sh) and sh[symtab[6]][1] == 3, 'symbol table structure')
    data(symtab)
    strings = data(sh[symtab[6]])
    symbols = []
    for i in range(symtab[5] // 16):
        n, value, size, info, other, owner = unpack('<IIIBBH', symtab[4] + 16*i)
        symbols.append(dict(index=i, name=text(strings,n), value=value, size=size, info=info, other=other, section=owner))
    rels = []
    for i, s in enumerate(sh):
        if s[1] not in (4, 9):
            continue
        entry = 12 if s[1] == 4 else 8
        need(s[6] == ti and 0 < s[7] < len(sh) and s[9] == entry and s[5] % entry == 0, 'relocation structure')
        data(s)
        need(len(rels) + s[5] // entry <= 4096, 'relocation count')
        for j in range(s[5] // entry):
            off = s[4] + entry*j
            pos, info = unpack('<II', off)
            addend = unpack('<i', off+8)[0] if entry == 12 else None
            need(info >> 8 < len(symbols), 'relocation symbol index')
            rels.append(dict(symbol=info >> 8, section=s[7], offset=pos, type=info & 255, addend=addend))
    return sections, symbols, rels


def compare_inventories(first, second):
    """Compare all decoded rows in order, including duplicates and non-mapping rows."""
    fields = (('index', 'name', 'size'),
              ('index', 'name', 'value', 'size', 'info', 'other', 'section'),
              ('symbol', 'section', 'offset', 'type', 'addend'))
    counts = {}
    for label, keys, a, b in zip(('sections', 'symbols', 'relocations'), fields, first, second):
        left = [tuple(row[k] for k in keys) for row in a]
        right = [tuple(row[k] for k in keys) for row in b]
        need(left == right, 'independent decoder disagreement: ' + label)
        counts[label] = len(left)
    return counts


def report(sections, symbols, rels):
    rows = []
    for s in symbols:
        if not s['name'].startswith(('$x.', '$d.')):
            continue
        i = s['section']
        valid_owner = 0 < i < len(sections) and i != 0xfff1
        owner = 'UND' if i == 0 else 'ABS' if i == 0xfff1 else sections[i]['name'] if valid_owner else 'INVALID'
        size = sections[i]['size'] if valid_owner else None
        refs = [dict(r, section_name=sections[r['section']]['name']) for r in rels if r['symbol'] == s['index']]
        checks = {'owner_index_valid': i in (0, 0xfff1) or valid_owner,
                  'ascii_numbered_name': re.fullmatch(r'\$[xd]\.[0-9]+', s['name'], flags=re.ASCII) is not None,
                  'info_zero': s['info'] == 0, 'other_zero': s['other'] == 0, 'size_zero': s['size'] == 0,
                  'owner_not_und_or_abs': owner not in ('UND', 'ABS', 'INVALID'),
                  'value_in_section': size is not None and 0 <= s['value'] < size,
                  'no_relocation_references': not refs}
        rows.append(dict(s, owner=owner, owner_section_size=size, relocation_references=refs, predicates=checks, safe=all(checks.values())))
    return rows


def run():
    prior_bytes = PRIOR.read_bytes()
    need(sha(prior_bytes) == PRIOR_HASH, 'prior probe digest mismatch')
    prior = types.ModuleType('prior'); prior.__file__ = str(PRIOR)
    exec(compile(prior_bytes, str(PRIOR), 'exec'), prior.__dict__)
    snapshots = {p: p.read_bytes() for p in prior.PINS}
    split = prior.load(prior.SPLIT, snapshots[prior.SPLIT])
    model = prior.load(prior.MODEL, snapshots[prior.MODEL])
    split_pins = {p: p.read_bytes() for p in split.PINS}
    for p, b in split_pins.items(): need(sha(b) == split.PINS[p], 'split input digest mismatch: ' + str(p))
    raw, flags, ELF = split.inputs()
    pins = {p: p.read_bytes() for p in model.PINS}
    for p, b in pins.items(): need(sha(b) == model.PINS[p], 'input digest mismatch: ' + str(p))
    tools = {n: model.TOOLDIR.resolve() / n for n in model.TOOLS}
    for n, p in tools.items(): need(sha(p.read_bytes()) == model.TOOLS[n], 'tool digest mismatch: ' + n)
    candidate = pins[model.CANDIDATE]
    need(candidate.count(b'uint32_t leaf(void)') == 1 and candidate.count(b'section(".leaf")') == 1, 'candidate shape')
    candidate = candidate.replace(b'uint32_t leaf(void)', ('uint32_t ' + NAME + '(void)').encode()).replace(b'section(".leaf")', ('section("' + SECTION + '")').encode())
    rows = {}
    commands = []
    split_source = split.split(raw)
    with tempfile.TemporaryDirectory(prefix='mapping-', dir=HERE) as tmp:
        d = Path(tmp)
        env = os.environ.copy(); env.update(TEMP=tmp, TMP=tmp, TMPDIR=tmp)
        (d/'split.c').write_bytes(split_source); (d/'candidate.c').write_bytes(candidate)
        def cmd(args):
            argv = [str(x) for x in args]
            commands.append({'cwd': str(d), 'argv': argv})
            p = subprocess.run(argv, cwd=d, env=env, capture_output=True, text=True, timeout=120)
            need(p.returncode == 0, 'command failed: %r\n%s%s' % (args, p.stdout, p.stderr))
        for lang in ('c', 'cpp'):
            for name in ('split', 'candidate'):
                cmd([tools['clang.exe'], *flags[lang], '-c', d/(name+'.c'), '-o', d/(lang+'-'+name+'.o')])
            cmd([tools['ld.lld.exe'], '-r', '--no-relax', '-o', d/(lang+'-linked.o'), d/(lang+'-split.o'), d/(lang+'-candidate.o')])
            rows[lang] = {}
            for name in ('split', 'candidate', 'linked'):
                obj = (d/(lang+'-'+name+'.o')).read_bytes()
                e = ELF(obj)
                own = report(e.sections, e.symbols, e.relocations)
                sec2, sym2, rel2 = independent(obj)
                counts = compare_inventories((e.sections, e.symbols, e.relocations), (sec2, sym2, rel2))
                other = report(sec2, sym2, rel2)
                need(own == other, 'independent decoder disagreement: '+lang+' '+name)
                rows[lang][name] = {'sha256': sha(obj), 'independent_decoder_agrees': True, 'inventory_counts': counts, 'mapping_symbols': own}
        need(PRIOR.read_bytes() == prior_bytes and all(p.read_bytes() == b for p,b in snapshots.items()), 'probe changed')
        need(all(p.read_bytes() == b for p,b in split_pins.items()), 'split input changed')
        need(all(p.read_bytes() == b for p,b in pins.items()), 'input changed')
        need(all(sha(p.read_bytes()) == model.TOOLS[n] for n,p in tools.items()), 'tool changed')
    return {'status': 'DIAGNOSTIC_ONLY', 'passed': False, 'tool_sha256': model.TOOLS,
            'provenance': {'source_sha256': {'original': sha(raw), 'original_candidate': sha(pins[model.CANDIDATE]),
                                               'split.c': sha(split_source), 'candidate.c': sha(candidate)},
                           'commands': commands}, 'objects': rows}


if __name__ == '__main__':
    try:
        print(json.dumps(run(), indent=2))
    except Exception as e:
        print(json.dumps({'status': 'ERROR', 'error_type': type(e).__name__, 'error': str(e)}, indent=2))
        raise SystemExit(1)
