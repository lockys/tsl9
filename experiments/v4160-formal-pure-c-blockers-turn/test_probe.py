#!/usr/bin/env python3
import copy
import importlib.util
import json
from pathlib import Path

p = Path(__file__).with_name('probe.py')
spec = importlib.util.spec_from_file_location('probe', p)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
lock = json.loads(p.with_name('snapshot.json').read_text(encoding='utf-8'))
base = m.load()
inv = m.analyze(base, lock)


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def rejected(data, pins, expected):
    try:
        m.analyze(data, pins)
    except ValueError as exc:
        require(expected in str(exc), 'wrong guard: ' + str(exc))
    else:
        raise RuntimeError('mutation accepted: ' + expected)


# Compare complete inventories directly, independently of outer pin/hash guards.
original_hits = m.findings(base)
fragment = 'src/native/receive/ota_ad_1417a.inc'
row = {'line': 8, 'kind': 'asm_syntax', 'token': '__asm__ volatile('}
require(fragment in inv['c_fragments_scanned'], 'fragment omitted')
require(row in original_hits.get(fragment, []), 'pinned fragment baseline missing')
require(set(inv['c_fragments_scanned']) == {p for p in lock['sha256'] if p.startswith('src/native/') and p.endswith('.inc')}, 'fragment scan scope')
changed = dict(base)
require(base[fragment].count(b'__asm__ volatile(') == 1, 'fragment mutation ambiguous')
changed[fragment] = base[fragment].replace(b'__asm__ volatile(', b'removed volatile(', 1)
expected = copy.deepcopy(original_hits)
expected[fragment].remove(row)
if not expected[fragment]:
    del expected[fragment]
require(m.findings(changed) == expected, 'fragment deletion row delta or unrelated rows changed')
rejected(changed, lock, 'snapshot pin: ' + fragment)

path = next(p for p in sorted(base) if p.startswith('src/native/') and p.endswith('.c'))
changed = dict(base)
addition = b'\nvoid inventory_probe(void) { __asm__ volatile ("nop"); }\n'
changed[path] = base[path] + addition
line = (base[path] + b'\n').count(b'\n') + 1
expected = copy.deepcopy(original_hits)
expected.setdefault(path, []).append({'line': line, 'kind': 'asm_syntax', 'token': '__asm__ volatile ('})
require(m.findings(changed) == expected, 'C insertion row delta or unrelated rows changed')
rejected(changed, lock, 'snapshot pin: ' + path)
fixture = dict(base)
fixture[path] = base[path] + b'\n/* asm("bad") */\nconst char *inventory_string = "__asm__(bad)";\n'
require(m.findings(fixture) == original_hits, 'comment/string false positive')
# Splices inside a real pinned token preserve its row and every other finding.
for newline in (b'\n', b'\r\n'):
    mutated = dict(base)
    mutated[fragment] = base[fragment].replace(b'__asm__ volatile(', b'__as\\' + newline + b'm__ volatile(', 1)
    require(m.findings(mutated) == original_hits, 'spliced pinned asm row changed')
    rejected(mutated, lock, 'snapshot pin: ' + fragment)

synthetic = 'src/native/synthetic.c'
for newline in ('\n', '\r\n'):
    source = ('// hidden \\' + newline + 'asm("bad")' + newline +
              'const char *s = "hidden \\' + newline + '__asm__(bad)";' + newline +
              '__as\\' + newline + 'm__("ok");' + newline +
              '#inc\\' + newline + 'lude "a/' + '\\' + newline + 'b.h"' + newline +
              'asm("later");' + newline)
    fixture = {synthetic: source.encode()}
    require(m.findings(fixture) == {synthetic: [
        {'line': 5, 'kind': 'asm_syntax', 'token': '__asm__('},
        {'line': 10, 'kind': 'asm_syntax', 'token': 'asm('}]}, 'synthetic splice rows')
    require(m.include_references(fixture) == [
        {'path': synthetic, 'line': 7, 'target': 'a/b.h', 'form': 'quote'}], 'spliced include')
for malformed in ('/* asm("bad")', '"unterminated\nasm("bad")', "'unterminated"):
    try:
        m.findings({synthetic: malformed.encode()})
    except ValueError:
        pass
    else:
        raise RuntimeError('malformed lexical construct accepted')

bad = copy.deepcopy(lock)
bad['inventory_sha256'] = '0' * 64
rejected(base, bad, 'inventory drift')
missing = dict(base)
del missing[path]
rejected(missing, lock, 'snapshot path set changed')
print('exact mutation deltas and lexical exclusions passed')
