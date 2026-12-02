#!/usr/bin/env python3
"""Offline source-form experiment; never an integration gate."""
import sys

try:
    import json
    import tempfile
    from pathlib import Path
    import probe
    import independent_caller_probe as caller
except Exception:
    if __name__ != '__main__':
        raise
    print('FAIL: <redacted>', file=sys.stderr)
    sys.exit(1)

ADDRESS = 0x2000bf13
HEADER = '#ifdef __cplusplus\nextern "C" {\n#endif\n'
TAIL = '\n#ifdef __cplusplus\n}\n#endif\n'
ATTR = '__attribute__((section(".leaf"), used))\nunsigned char tsl9_get_bd64(void) { '
FORMS = {
    'extern_scalar': 'extern volatile unsigned char record_flag_bd64;\n' + ATTR + 'return record_flag_bd64; }',
    'extern_array': 'extern volatile unsigned char record_flag_bd64[];\n' + ATTR + 'return record_flag_bd64[0]; }',
    'extern_offset': 'extern volatile unsigned char record_flag_bd64[];\n' + ATTR + 'return *(record_flag_bd64 + 3 - 3); }',
    'integer_address': '#include <stdint.h>\n' + ATTR + 'return *(volatile unsigned char *)(uintptr_t)0x2000bf13u; }',
    'pointer_offset': '#include <stdint.h>\n' + ATTR + 'return *((volatile unsigned char *)(uintptr_t)0x2000bf00u + 19); }',
}


def evaluate(raw, reference, undefined):
    try:
        target = caller.data_target(raw)
    except ValueError:
        target = None
    return {'target': hex(target) if target is not None else None,
            'address_match': target == ADDRESS, 'bytes_match': len(raw) == 10 and raw == reference,
            'true_match': target == ADDRESS and len(raw) == 10 and raw == reference and not undefined}


def main():
    probe.need(len(sys.argv) == 1, 'arguments')
    data = {p: (probe.ROOT / p).read_bytes() for p in probe.PINS}
    for path, raw in data.items():
        probe.need(probe.sha(raw) == probe.PINS[path], 'input hash')
    spec = json.loads(data[probe.SPEC])
    build_bytes = (probe.ROOT / 'src/source-build-manifest.json').read_bytes()
    manifest_bytes = (probe.ROOT / 'src/source-manifest.json').read_bytes()
    build, manifest = json.loads(build_bytes), json.loads(manifest_bytes)
    units = [x for x in build['native_units'] if x.get('curated_unit') == probe.SRC]
    files = [x for x in manifest['files'] if x.get('destination') == probe.SRC]
    bfiles = [x for x in build['files'] if x.get('destination') == probe.SRC]
    probe.need(len(units) == len(files) == len(bfiles) == 1, 'manifest entries')
    probe.need(files[0]['sha256'] == files[0]['origin_sha256'] == bfiles[0]['sha256'] == probe.sha(data[probe.SRC]) and files[0]['replacements'] == [], 'source identity')
    probe.need(units[0]['profile'] == spec['profile'] and build['code_profiles'][spec['profile']] == spec['flags'], 'profile')
    for tool, name in ((probe.CLANG, 'clang.exe'), (probe.LD, 'ld.lld.exe')):
        probe.need(probe.sha(tool.read_bytes()) == spec['tools'][name], 'tool hash')
    ns = {'__name__': 'reader'}
    exec(compile(data[probe.READER], '<reader>', 'exec'), ns)
    ELF = ns['ELF']
    reference = data[probe.BIN][0xbd64-0x8000:0xbd64-0x8000+10]
    probe.need(len(reference) == 10 and caller.data_target(reference) == ADDRESS, 'reference')
    report = {'status': 'INCOMPLETE_FAIL_CLOSED', 'python_optimize': sys.flags.optimize,
              'profile': spec['profile'], 'manifest_sha256': probe.sha(manifest_bytes),
              'build_manifest_sha256': probe.sha(build_bytes), 'reference': reference.hex(), 'cases': {}}
    with tempfile.TemporaryDirectory(prefix='bd64-forms-') as temp:
        d = Path(temp)
        for lang in ('c', 'cpp'):
            for name, body in FORMS.items():
                source, obj, elf, script = (d/'form.c', d/'form.o', d/'linked.elf', d/'layout.ld')
                source.write_text(HEADER + body + TAIL, encoding='ascii')
                result = probe.run([probe.CLANG, *spec['flags'][lang], '-c', source, '-o', obj], d)
                case = {'compile': result}
                report['cases'][lang+'/'+name] = case
                if result['returncode'] != 0:
                    continue
                e = ELF(obj.read_bytes())
                case['object_relocations'] = [{'section': e.sections[r['section']]['name'], 'offset': r['offset'], 'type': r['type'], 'addend': r['addend'], 'symbol': e.symbols[r['symbol']]['name']} for r in e.relocations]
                case['object_undefined'] = [s['name'] for s in e.symbols if s['section'] == 0 and s['name']]
                def link(address):
                    script.write_text('ENTRY(tsl9_get_bd64)\nrecord_flag_bd64 = 0x%x;\nSECTIONS { .leaf 0xbd64 : { KEEP(*(.leaf)) } }\n' % address, encoding='ascii')
                    return probe.run([probe.LD, '--no-relax', '-T', script, '-o', elf, obj], d)
                case['link'] = link(ADDRESS)
                if case['link']['returncode'] != 0:
                    continue
                linked = ELF(elf.read_bytes())
                sec = linked.section('.leaf')
                probe.need(sec['address'] == 0xbd64, 'layout')
                raw = linked.data(sec)
                undefined = [s['name'] for s in linked.symbols if s['section'] == 0 and s['name']]
                case.update({'bytes': raw.hex(), 'size': len(raw), 'linked_undefined': undefined,
                             'linked_relocations': len(linked.relocations)})
                case.update(evaluate(raw, reference, undefined))
                if name == 'extern_scalar':
                    wrong_ref = bytes([reference[0] ^ 1]) + reference[1:]
                    case['wrong_reference'] = evaluate(raw, wrong_ref, undefined)
                    wrong = link(ADDRESS + 0x1000)
                    probe.need(wrong['returncode'] == 0, 'wrong address link')
                    w = ELF(elf.read_bytes())
                    wr = w.data(w.section('.leaf'))
                    case['wrong_address'] = {'bytes': wr.hex(), **evaluate(wr, reference, [s['name'] for s in w.symbols if s['section'] == 0 and s['name']])}
                    probe.need(not case['wrong_reference']['bytes_match'] and not case['wrong_address']['address_match'], 'negative control')
    print(json.dumps(report, indent=2))
    return 1


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception:
        print('FAIL: <redacted>', file=sys.stderr)
        sys.exit(1)
