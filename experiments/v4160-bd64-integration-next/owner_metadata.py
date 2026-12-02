#!/usr/bin/env python3
"""Fresh offline owner metadata projection; not an integration gate."""
import sys
try:
    import json
    import tempfile
    from pathlib import Path
    import probe
except Exception:
    if __name__ != '__main__':
        raise
    print('FAIL: <redacted>', file=sys.stderr)
    sys.exit(1)


def safe(name):
    probe.need('/' not in name and '\\' not in name, 'unsafe name')
    return name


def uleb(data):
    values, value, shift = [], 0, 0
    for byte in data:
        probe.need(shift < 35 and not (shift == 28 and byte & 0x70), 'invalid ULEB128')
        value |= (byte & 127) << shift
        if byte & 128:
            shift += 7
        else:
            probe.need(shift == 0 or byte != 0, 'non-minimal ULEB128')
            values.append(value)
            value, shift = 0, 0
    probe.need(shift == 0, 'truncated ULEB128')
    return values


def projection(e, exclude_bd64=False):
    probe.need(e.header[0] == 1, 'not ET_REL')
    tables = [s for s in e.sections if s['type'] == 2]
    probe.need(len(tables) == 1, 'exactly one symtab')
    link = tables[0]['link']
    probe.need(0 <= link < len(e.sections) and e.sections[link]['type'] == 3, 'symtab string table link')
    names = [s['name'] for s in e.symbols if s['name'] and (s['info'] & 15) != 4]
    probe.need(len(names) == len(set(names)), 'duplicate symbol names')
    def identity(index):
        probe.need(0 <= index < len(e.symbols), 'invalid symbol index')
        s = e.symbols[index]
        section = s['section']
        if section == 0:
            sec = 'UND'
        elif section == 0xfff1:
            sec = 'ABS'
        else:
            sec = safe(e.sections[section]['name'])
        name = safe(s['name']) if (s['info'] & 15) != 4 else '<file>'
        return {'name': name, 'binding': s['info'] >> 4, 'type': s['info'] & 15,
                'section': sec, 'value': s['value'], 'size': s['size']}
    targets = [s for s in e.symbols if s['name'] == probe.NAME]
    if exclude_bd64:
        probe.need(len(targets) == 1, 'BD64 symbol missing')
        excluded = targets[0]['section']
        probe.need(excluded not in (0, 0xfff1) and e.sections[excluded]['flags'] & 2, 'BD64 section')
        shared = any(s['section'] == excluded and s['name'] and s['name'] != probe.NAME and (s['info'] & 15) != 3 and not s['name'].startswith(('$x', '$d')) for s in e.symbols)
        if shared:
            excluded = -1  # Preserve shared section and its relocations verbatim.
    else:
        excluded = -1
    sections = [s for s in e.sections if s['flags'] & 2 and s['index'] != excluded]
    alloc = {s['index'] for s in sections}
    result = {'allocated_sections': [{'name': safe(s['name']), 'type': s['type'], 'flags': s['flags'],
              'align': s['align'], 'size': s['size'], 'sha256': None if s['type'] == 8 else probe.sha(e.data(s))} for s in sections],
              'symbols': [identity(s['index']) for s in e.symbols if s['name'] and (s['info'] & 15) != 4 and s['section'] != excluded and not (exclude_bd64 and s['name'] == probe.NAME)],
              'relocations': [{'section': safe(e.sections[r['section']]['name']), 'offset': r['offset'],
               'type': r['type'], 'addend': r['addend'], 'symbol': identity(r['symbol'])}
               for r in e.relocations if r['section'] in alloc],
              'rela_sections': [{'name': safe(s['name']), 'type': s['type'], 'flags': s['flags'],
                                 'align': s['align'], 'entsize': s['entsize'], 'size': s['size'],
                                 'target': safe(e.sections[s['info']]['name']),
                                 'link': safe(e.sections[s['link']]['name'])}
                                for s in e.sections if s['type'] == 4 and s['info'] in alloc],
              'addrsig': None}
    addrsigs = [s for s in e.sections if s['name'] == '.llvm_addrsig']
    probe.need(len(addrsigs) <= 1, 'duplicate addrsig')
    for sec in addrsigs:
        probe.need(sec['type'] == 0x6fff4c03 and sec['link'] == tables[0]['index'], 'addrsig link/type')
        result['addrsig'] = {'name': safe(sec['name']), 'type': sec['type'], 'flags': sec['flags'],
                             'align': sec['align'], 'entsize': sec['entsize'], 'size': sec['size'],
                             'info': sec['info'], 'link': safe(tables[0]['name']), 'symbols': []}
        for index in uleb(e.data(sec)):
            symbol = identity(index)
            if not (exclude_bd64 and (e.symbols[index]['section'] == excluded or e.symbols[index]['name'] == probe.NAME)):
                result['addrsig']['symbols'].append(symbol)
    return result


def main():
    probe.need(len(sys.argv) == 1, 'arguments')
    data = {p: (probe.ROOT / p).read_bytes() for p in probe.PINS}
    for path, raw in data.items():
        probe.need(probe.sha(raw) == probe.PINS[path], 'input hash')
    spec = json.loads(data[probe.SPEC])
    manifest_bytes = (probe.ROOT / 'src/source-manifest.json').read_bytes()
    build_bytes = (probe.ROOT / 'src/source-build-manifest.json').read_bytes()
    manifest, build = json.loads(manifest_bytes), json.loads(build_bytes)
    files = [x for x in manifest['files'] if x.get('destination') == probe.SRC]
    bfiles = [x for x in build['files'] if x.get('destination') == probe.SRC]
    units = [x for x in build['native_units'] if x.get('curated_unit') == probe.SRC]
    probe.need(len(files) == len(bfiles) == len(units) == 1, 'manifest uniqueness')
    probe.need(files[0]['sha256'] == files[0]['origin_sha256'] == bfiles[0]['sha256'] == probe.sha(data[probe.SRC]) and files[0]['replacements'] == [], 'source identity')
    probe.need(units[0]['profile'] == spec['profile'] and build['code_profiles'][spec['profile']] == spec['flags'], 'profile')
    for tool, name in ((probe.CLANG, 'clang.exe'), (probe.LD, 'ld.lld.exe')):
        probe.need(probe.sha(tool.read_bytes()) == spec['tools'][name], 'tool hash')
    ns = {'__name__': 'reader'}
    exec(compile(data[probe.READER], '<reader>', 'exec'), ns)
    report = {'status': 'INCOMPLETE_FAIL_CLOSED', 'python_optimize': sys.flags.optimize,
              'profile': spec['profile'], 'manifest_sha256': probe.sha(manifest_bytes),
              'build_manifest_sha256': probe.sha(build_bytes), 'cases': {}}
    with tempfile.TemporaryDirectory(prefix='bd64-owner-') as temp:
        d = Path(temp)
        for lang in ('c', 'cpp'):
            pair = {}
            for form, raw in (('original', data[probe.SRC]), ('split', probe.remove(data[probe.SRC]))):
                source, obj = d/'owner.c', d/'owner.o'
                source.write_bytes(raw)
                result = probe.run([probe.CLANG, *spec['flags'][lang], '-c', source, '-o', obj], d)
                probe.need(result['returncode'] == 0, 'compile failed')
                object_bytes = obj.read_bytes()
                e = ns['ELF'](object_bytes)
                pair[form] = {'object_sha256': probe.sha(object_bytes), 'full': projection(e),
                              'comparison': projection(e, form == 'original')}
            comparisons = {key: pair['original']['comparison'][key] == pair['split']['comparison'][key]
                           for key in pair['original']['comparison']}
            report['cases'][lang] = {'objects': pair, 'equal_by_projection': comparisons,
                                     'all_equal': all(comparisons.values())}
    print(json.dumps(report, indent=2))
    return 1


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception:
        print('FAIL: <redacted>', file=sys.stderr)
        sys.exit(1)
