"""Bounded, offline two-object ET_REL experiment; no target code is executed."""
import collections
import hashlib
import json
import os
import re
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
NAME = 'tsl9_state_leaf_entry_d472'
SECTION = '.text.' + NAME
# Independently decoded from fresh formal-profile C and C++ ET_REL section headers.
EXPECTED_BYTES = bytes.fromhex('37050000035505008280')
EXPECTED_METADATA = (1, 6, 10, 2, 0, 0, 0, 0)  # type, flags, size, alignment, entsize, address, link, info


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def symbol_row(e, s):
    i = s['section']
    need(i in (0, 0xfff1) or 0 < i < len(e.sections), 'symbol owner bound')
    owner = 'UND' if i == 0 else 'ABS' if i == 0xfff1 else e.sections[i]['name']
    name = s['name']
    if name.startswith(('$x.', '$d.')):
        need(re.fullmatch(r'\$[xd]\.[0-9]+', name, flags=re.ASCII) is not None and
             s['info'] == s['other'] == s['size'] == 0 and
             owner not in ('UND', 'ABS') and 0 <= s['value'] < e.sections[i]['size'] and
             all(r['symbol'] != s['index'] for r in e.relocations), 'unsafe mapping symbol')
        name = name[:2] + '.<n>'
    return (name, s['value'], s['size'], s['info'], s['other'], owner)


def retained(e, excluded):
    need(e.header[0] == 1 and not e.program_headers, 'expected ET_REL')
    need(len({s['name'] for s in e.sections}) == len(e.sections), 'duplicate section names')
    def symbol(s):
        return symbol_row(e, s)
    sections = {}
    for s in e.sections:
        need(not s['flags'] & (0x80 | 0x200), 'unsupported group/link-order')
        if s['name'] in excluded or s['type'] in (0, 2, 3, 4, 0x6fff4c03):
            continue
        need(s['type'] in (1, 0x70000003) and s['address'] == 0 and s['link'] == s['info'] == 0, 'unsupported retained section')
        sections[s['name']] = (s['type'], s['flags'], s['size'], s['align'], s['entsize'], e.data(s))
    symbols = collections.Counter()
    for s in e.symbols:
        row = symbol(s)
        if row[5] in excluded or s['info'] == 4 or s['index'] == 0:
            continue
        symbols[row] += 1
    rels = collections.Counter()
    for r in e.relocations:
        need(0 < r['section'] < len(e.sections) and 0 <= r['symbol'] < len(e.symbols), 'relocation index')
        owner = e.sections[r['section']]
        need(0 <= r['offset'] < owner['size'], 'relocation outside section')
        if owner['name'] in excluded:
            continue
        rels[(owner['name'], r['offset'], r['type'], r['addend'], symbol(e.symbols[r['symbol']]))] += 1
    return sections, symbols, rels


def check_candidate_site(offset, size):
    need(0 <= offset and offset + 4 <= size, 'candidate relocation outside section')


def inspect(split, candidate, linked):
    for e in (split, candidate, linked):
        need(e.header[0] == 1 and not e.program_headers, 'not relocatable')
    for e, count in ((split, 0), (candidate, 1), (linked, 1)):
        found = [s for s in e.symbols if s['name'] == NAME]
        need(len(found) == count, 'provider count')
        if found:
            s = found[0]
            need((s['info'], s['other'], s['value']) == (0x12, 0, 0), 'provider binding/type/visibility/value')
            need(e.sections[s['section']]['name'] == SECTION and s['size'] == e.section(SECTION)['size'], 'provider section/size')
    # Validate candidate edges and ownership before the retained comparison, so
    # a retained failure cannot hide a malformed candidate.
    csec = candidate.section(SECTION)
    lsec = linked.section(SECTION)
    for e, sec in ((candidate, csec), (linked, lsec)):
        need(tuple(sec[k] for k in ('type', 'flags', 'size', 'align', 'entsize', 'address', 'link', 'info')) == EXPECTED_METADATA,
             'candidate section metadata')
        need(e.data(sec) == EXPECTED_BYTES, 'candidate section bytes')
    witness = ('witness', 0, 0, 0x10, 2, 'UND')
    def inventory(e):
        need(len({s['name'] for s in e.sections}) == len(e.sections), 'duplicate section names')
        owned = collections.Counter(symbol_row(e, s) for s in e.symbols if s['section'] == e.section(SECTION)['index'])
        provider = (NAME, 0, e.section(SECTION)['size'], 0x12, 0, SECTION)
        mapping = ('$x.<n>', 0, 0, 0, 0, SECTION)
        # LLD may synthesize a local section symbol; retain it in the inventory.
        section_symbol = ('', 0, 0, 3, 0, SECTION)
        need(owned in (collections.Counter([provider, mapping]), collections.Counter([provider, mapping, section_symbol])), 'candidate-owned symbols')
        outgoing, incoming = [], []
        for r in e.relocations:
            need(0 < r['section'] < len(e.sections) and 0 <= r['symbol'] < len(e.symbols), 'relocation index')
            owner = e.sections[r['section']]
            need(0 <= r['offset'] < owner['size'], 'relocation outside section')
            target = symbol_row(e, e.symbols[r['symbol']])
            if owner['name'] == SECTION:
                check_candidate_site(r['offset'], owner['size'])
                outgoing.append((r['offset'], r['type'], r['addend'], target))
            elif target[5] == SECTION:
                incoming.append((owner['name'], r['offset'], r['type'], r['addend'], target))
        need(not incoming, 'unexpected incoming candidate edge')
        need(outgoing == [(0, 26, 0, witness), (4, 27, 0, witness)], 'candidate relocation semantics')
        need(sum(symbol_row(e, s) == witness for s in e.symbols) == 1, 'witness identity')
        return outgoing
    candidate_relocations = inventory(candidate)
    need(inventory(linked) == candidate_relocations, 'candidate relocation mismatch')
    a = retained(split, set())
    b = retained(linked, {SECTION})
    # LLD adds candidate's unresolved witness; remove exactly that symbol only.
    witness = ('witness', 0, 0, 0x10, 2, 'UND')
    need(b[1][witness] == 1, 'witness identity')
    b[1].subtract([witness]); b[1].__iadd__(collections.Counter())
    need(a == b, 'retained projection differs: section_names_or_content=%r symbols_removed=%d symbols_added=%d relocations_removed=%d relocations_added=%d' % (sorted(k for k in set(a[0]) | set(b[0]) if a[0].get(k) != b[0].get(k)), sum((a[1]-b[1]).values()), sum((b[1]-a[1]).values()), sum((a[2]-b[2]).values()), sum((b[2]-a[2]).values())))
    return {'retained_sections': len(a[0]), 'retained_symbols': sum(a[1].values()),
            'retained_relocations': sum(a[2].values()), 'candidate_hex': candidate.data(csec).hex(),
            'candidate_relocations': candidate_relocations, 'linked_sha256': sha(linked.raw)}


def run(split_probe, model):
    raw, flags, ELF = split_probe.inputs()
    snapshots = {p: p.read_bytes() for p in model.PINS}
    for p, data in snapshots.items():
        need(sha(data) == model.PINS[p], 'input digest mismatch: ' + str(p))
    tools = {n: model.TOOLDIR.resolve() / n for n in model.TOOLS}
    for n, p in tools.items():
        need(sha(p.read_bytes()) == model.TOOLS[n], 'tool digest mismatch: ' + n)
    candidate = snapshots[model.CANDIDATE]
    need(candidate.count(b'uint32_t leaf(void)') == 1 and candidate.count(b'section(".leaf")') == 1, 'candidate shape')
    candidate = candidate.replace(b'uint32_t leaf(void)', ('uint32_t ' + NAME + '(void)').encode()).replace(b'section(".leaf")', ('section("' + SECTION + '")').encode())
    rows = {}
    with tempfile.TemporaryDirectory(prefix='combined-', dir=HERE) as tmp:
        d = Path(tmp)
        env = os.environ.copy(); env.update(TEMP=tmp, TMP=tmp, TMPDIR=tmp)
        (d / 'split.c').write_bytes(split_probe.split(raw))
        (d / 'candidate.c').write_bytes(candidate)
        def command(args):
            p = subprocess.run([str(x) for x in args], cwd=d, env=env, capture_output=True, text=True, timeout=120)
            need(p.returncode == 0, 'command failed: ' + repr(args) + '\n' + p.stdout + p.stderr)
        for lang in ('c', 'cpp'):
            objects = None
            try:
                for name in ('split', 'candidate'):
                    command([tools['clang.exe'], *flags[lang], '-c', d / (name + '.c'), '-o', d / (lang + '-' + name + '.o')])
                command([tools['ld.lld.exe'], '-r', '--no-relax', '-o', d / (lang + '-linked.o'), d / (lang + '-split.o'), d / (lang + '-candidate.o')])
                objects = [ELF((d / (lang + '-' + n + '.o')).read_bytes()) for n in ('split', 'candidate', 'linked')]
                rows[lang] = {'inspection': 'passed', 'details': inspect(*objects)}
            except Exception as exc:
                row = rows[lang] = {'inspection': 'failed', 'error_type': type(exc).__name__, 'error': str(exc)}
                if objects is not None:
                    try:
                        split_obj, _, linked_obj = objects
                        before = retained(split_obj, set())
                        after = retained(linked_obj, {SECTION})
                        witness = ('witness', 0, 0, 0x10, 2, 'UND')
                        row['retained_section_differences'] = sorted(k for k in set(before[0]) | set(after[0]) if before[0].get(k) != after[0].get(k))
                        row['raw_symbols_removed'] = list((before[1] - after[1]).elements())
                        row['raw_symbols_added'] = list((after[1] - before[1]).elements())
                        if after[1][witness] == 1:
                            adjusted = after[1].copy()
                            adjusted.subtract([witness]); adjusted += collections.Counter()
                            row['adjusted_symbols_removed'] = list((before[1] - adjusted).elements())
                            row['adjusted_symbols_added'] = list((adjusted - before[1]).elements())
                        row['retained_relocations_removed'] = list((before[2] - after[2]).elements())
                        row['retained_relocations_added'] = list((after[2] - before[2]).elements())
                        row['linked_sha256'] = sha(linked_obj.raw)
                    except Exception as diagnostic_error:
                        row['diagnostic_error_type'] = type(diagnostic_error).__name__
                        row['diagnostic_error'] = str(diagnostic_error)
        need(all(p.read_bytes() == data for p, data in snapshots.items()), 'input changed during run')
        need(all(sha(p.read_bytes()) == model.TOOLS[n] for n, p in tools.items()), 'tool changed during run')
    return rows
