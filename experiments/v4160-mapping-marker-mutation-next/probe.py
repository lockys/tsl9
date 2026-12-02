#!/usr/bin/env python3
"""Mutate one synthetic ELF string byte and observe actual relocatable links."""
from collections import Counter
import importlib.util
import json
import re
from pathlib import Path
import struct
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / 'v4160-mapping-markers-origin-next' / 'probe.py'
spec = importlib.util.spec_from_file_location('origin_probe', PRIOR)
origin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(origin)


def need(condition, message):
    if not condition:
        raise ValueError(message)


def layout(raw):
    sections, symbols, rels = origin.decoder()(raw)
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', raw)
    sh = [struct.unpack_from('<10I', raw, h[6] + 40*i) for i in range(h[12])]
    symindex = next(i for i, s in enumerate(sh) if s[1] == 2)
    sym = sh[symindex]
    strings = sh[sym[6]]
    return sections, symbols, rels, h, sh, sym, strings


def mutation(raw):
    sections, symbols, rels, h, sh, sym, strings = layout(raw)
    attrs = [s['index'] for s in sections if s['name'] == '.riscv.attributes']
    need(len(attrs) == 1 and sh[attrs[0]][1] == 0x70000003, 'attribute section')
    matches = [s for s in symbols if s['section'] == attrs[0] and
               (s['name'] in ('$d', '$x') or s['name'].startswith(('$d.', '$x.')))]
    need(len(matches) == 1 and re.fullmatch(r'\$d\.[0-9]+', matches[0]['name']), 'unique numbered attribute marker')
    target = matches[0]
    need((target['value'], target['size'], target['info'], target['other']) == (0, 0, 0, 0), 'marker fields')
    need(not any(r['symbol'] == target['index'] for r in rels), 'marker referenced by relocation')
    nameoff = struct.unpack_from('<I', raw, sym[4] + 16*target['index'])[0]
    pos = strings[4] + nameoff
    name = target['name'].encode('ascii')
    need(raw[pos:pos+len(name)+1] == name + b'\0', 'name bytes')
    # ELF string references may point into suffixes, including section names if tables are shared.
    for s in symbols:
        if s['index'] != target['index']:
            off = struct.unpack_from('<I', raw, sym[4] + 16*s['index'])[0]
            end = raw.find(b'\0', strings[4]+off, strings[4]+strings[5])
            need(end >= 0 and not (strings[4]+off <= pos <= end), 'shared symbol string')
    if h[13] == sym[6]:
        for s in sh:
            off = s[0]
            end = raw.find(b'\0', strings[4]+off, strings[4]+strings[5])
            need(end >= 0 and not (strings[4]+off <= pos <= end), 'shared section string')
    changed = bytearray(raw)
    changed[pos] = ord('z')
    verify(raw, bytes(changed), pos, target['index'])
    return bytes(changed), {'offset': pos, 'index': target['index'], 'before': target['name'], 'after': 'z' + target['name'][1:]}


def verify(before, after, pos, index):
    a = layout(before)
    b = layout(after)
    need(len(before) == len(after) and before[pos:pos+1] == b'$' and after[pos:pos+1] == b'z', 'byte replacement')
    need(before[:pos] == after[:pos] and before[pos+1:] == after[pos+1:], 'extra byte change')
    need(a[0] == b[0] and a[2] == b[2] and a[3:] == b[3:], 'sections, headers or relocations changed')
    expected = [dict(s) for s in a[1]]
    expected[index]['name'] = 'z' + expected[index]['name'][1:]
    need(expected == b[1], 'unexpected symbol change')
    # Compare the full bytes of every section, allowing only the selected string byte.
    string_index = a[5][6]
    for i, s in enumerate(a[4]):
        if s[1] == 8:  # SHT_NOBITS has no file bytes
            continue
        left, right = before[s[4]:s[4]+s[5]], after[s[4]:s[4]+s[5]]
        if i == string_index:
            off = pos - s[4]
            need(0 <= off < len(left) and left[:off] == right[:off] and left[off+1:] == right[off+1:], 'string section')
        else:
            need(left == right, 'non-string section changed')


def inventory(path):
    """Complete decoded inventory and section contents; no path or file hash."""
    raw = path.read_bytes()
    sections, symbols, rels, header, headers, _, _ = layout(raw)
    contents = [None if s[1] == 8 else raw[s[4]:s[4]+s[5]].hex() for s in headers]
    return {'header': list(header[1:]), 'section_headers': [list(s) for s in headers],
            'sections': sections, 'symbols': symbols, 'relocations': rels, 'contents': contents}


def validate(result):
    change = result['mutation']
    need(re.fullmatch(r'\$d\.[0-9]+', change['before']) and
         change['after'] == 'z' + change['before'][1:], 'mutation name')
    outputs = result['outputs']
    need(outputs['one']['inventory'] == outputs['copy']['inventory'], 'copy control inventory')
    def rows(obj):
        return Counter((r['name'], r['owner'], r['value'], r['size'], r['info'], r['other']) for r in obj['mapping'])
    def abs_rows(obj):
        return Counter((r['name'], r['value'], r['size'], r['info'], r['other']) for r in obj['abs'])
    removed = (change['before'], 'ABS', 0, 0, 0, 0)
    renamed = (change['after'], 0, 0, 0, 0)
    for baseline, mutant in [('one', 'mutated'), ('two', 'two_mutated'), ('reverse', 'reverse_mutated'), ('mixed', 'mixed_mutated')]:
        expected = rows(outputs[baseline])
        need(expected[removed] >= 1, 'baseline marker missing')
        expected[removed] -= 1
        if not expected[removed]:
            del expected[removed]
        need(expected == rows(outputs[mutant]), 'output mapping difference')
        baseline_abs = abs_rows(outputs[baseline])
        mutant_abs = abs_rows(outputs[mutant])
        need(not any(row[0] == change['after'] for row in baseline_abs), 'renamed symbol already in baseline')
        expected_abs = baseline_abs.copy()
        expected_abs[(change['before'], 0, 0, 0, 0)] -= 1
        expected_abs += Counter({renamed: 1})
        need(mutant_abs == expected_abs, 'renamed ABS difference')
    need(any(r['owner'] == '.text.mixed' and r['name'] == '$d.1' and r['value'] == 2 for r in outputs['mixed_mutated']['mapping']), 'text marker control')


def run():
    for name, pin in origin.PINS.items():
        need(origin.sha(origin.TOOL / name) == pin, 'tool hash mismatch')
    commands = []
    def cmd(args):
        args = [str(x) for x in args]
        p = subprocess.run(args, capture_output=True, text=True)
        commands.append({'args': args, 'returncode': p.returncode, 'stdout': p.stdout, 'stderr': p.stderr})
        if p.returncode:
            raise RuntimeError('command failed: ' + repr(commands[-1]))
    with tempfile.TemporaryDirectory(prefix='run-', dir=HERE) as tmp:
        d = Path(tmp)
        objects = {}
        for label, source in [('base', origin.BASE), ('tiny', origin.TINY), ('mixed', origin.MIXED)]:
            src, obj = d / (label+'.c'), d / (label+'.o')
            src.write_text(source, encoding='ascii')
            cmd([origin.TOOL/'clang.exe', *origin.FLAGS, '-x', 'c', '-c', src, '-o', obj])
            objects[label] = obj
        original = objects['tiny'].read_bytes()
        modified, change = mutation(original)
        objects['mutated'] = d/'mutated.o'
        objects['mutated'].write_bytes(modified)
        objects['copy'] = d/'copy.o'
        objects['copy'].write_bytes(original)
        outputs = {}
        for label, members in [('one', ['tiny']), ('copy', ['copy']), ('mutated', ['mutated']),
                               ('two', ['base', 'tiny']), ('two_mutated', ['base', 'mutated']),
                               ('reverse', ['tiny', 'base']), ('reverse_mutated', ['mutated', 'base']),
                               ('mixed', ['mixed', 'tiny']), ('mixed_mutated', ['mixed', 'mutated'])]:
            out = d/(label+'-out.o')
            cmd([origin.TOOL/'ld.lld.exe', '-r', '--no-relax', *[objects[x] for x in members], '-o', out])
            outputs[label] = origin.inspect(out)
            outputs[label]['inventory'] = inventory(out)
        result = {'tools': origin.PINS, 'flags': origin.FLAGS, 'mutation': change,
                  'inputs': {k: origin.inspect(v) for k,v in objects.items()}, 'outputs': outputs, 'commands': commands}
    for name, pin in origin.PINS.items():
        need(origin.sha(origin.TOOL / name) == pin, 'tool changed')
    validate(result)
    return result


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
