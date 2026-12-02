#!/usr/bin/env python3
"""Bounded offline caller diagnostic. Never declares integration success."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
try:
    import probe
except Exception:
    print('FAIL: <redacted>', file=sys.stderr)
    sys.exit(1)

CALLER_SECTION = '.text.tsl9_record_dispatch_block_15e5a'
PC = 0x15e5a
TARGET = 0xbd64
NAME = probe.NAME


def need(ok, message):
    if not ok:
        raise ValueError(message)


def jal_target(raw, pc):
    need(len(raw) == 4, 'JAL length')
    w = int.from_bytes(raw, 'little')
    need(w & 0x7f == 0x6f and (w >> 7) & 31 == 1, 'not JAL ra')
    imm = ((w >> 31) & 1) << 20 | ((w >> 21) & 1023) << 1 | ((w >> 20) & 1) << 11 | ((w >> 12) & 255) << 12
    if imm & (1 << 20):
        imm -= 1 << 21
    return (pc + imm) & 0xffffffff


def target_check(raw, expected):
    need(jal_target(raw, PC) == expected, 'wrong caller target')


def data_target(raw):
    need(len(raw) == 10 and raw[8:] == bytes.fromhex('8280'), 'leaf shape')
    first = int.from_bytes(raw[:4], 'little')
    load = int.from_bytes(raw[4:8], 'little')
    need(first & 0xfff in (0x537, 0x517), 'leaf base instruction')
    need(load & 0xfffff == 0x54503, 'leaf lbu a0')
    imm = load >> 20
    if imm & 0x800:
        imm -= 0x1000
    base = (first & 0xfffff000) + (TARGET if first & 0x7f == 0x17 else 0)
    return (base + imm) & 0xffffffff


def invoke(args, d):
    env = os.environ.copy()
    env.update(TEMP=str(d), TMP=str(d), TMPDIR=str(d))
    p = subprocess.run([str(x) for x in args], cwd=d, env=env, capture_output=True, timeout=120)
    return p.returncode, p.stdout + p.stderr


def main():
    need(len(sys.argv) == 1, 'arguments')
    data = {p: (probe.ROOT / p).read_bytes() for p in probe.PINS}
    for p, raw in data.items():
        need(probe.sha(raw) == probe.PINS[p], 'input hash')
    for path, digest in [(probe.CLANG, '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6'), (probe.LD, 'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f')]:
        need(probe.sha(path.read_bytes()) == digest, 'tool hash')
    spec = json.loads(data[probe.SPEC])
    build = json.loads((probe.ROOT / 'src/source-build-manifest.json').read_bytes())
    units = [u for u in build['native_units'] if u.get('curated_unit') == probe.SRC]
    need(len(units) == 1 and units[0]['profile'] == spec['profile'] and build['code_profiles'][spec['profile']] == spec['flags'], 'profile')
    ns = {'__name__': 'reader'}
    exec(compile(data[probe.READER], '<reader>', 'exec'), ns)
    ELF = ns['ELF']
    reference = data[probe.BIN][TARGET-0x8000:TARGET-0x8000+10]
    need(reference == bytes.fromhex('170500200345f51a8280'), 'reference')
    report = {'status': 'INCOMPLETE_FAIL_CLOSED', 'profile': spec['profile'], 'python_optimize': sys.flags.optimize, 'cases': {}}
    with tempfile.TemporaryDirectory(prefix='bd64-caller-') as t:
        d = Path(t)
        (d/'caller.c').write_bytes(data[probe.CALLER])
        (d/'leaf.c').write_bytes(data[probe.CAND])
        (d/'duplicate_owner_witness.c').write_text('#ifdef __cplusplus\nextern "C"\n#endif\nunsigned char tsl9_get_bd64(void) { return 0; }\n', encoding='ascii')
        # The explicit linker alias is a diagnostic binding, not a source change.
        for lang in ('c', 'cpp'):
            for unit in ('caller', 'leaf', 'duplicate_owner_witness'):
                rc, _ = invoke([probe.CLANG, *spec['flags'][lang], '-c', d/(unit+'.c'), '-o', d/(lang+'-'+unit+'.o')], d)
                need(rc == 0, 'compile')
            caller = ELF((d/(lang+'-caller.o')).read_bytes())
            sec = caller.section(CALLER_SECTION)
            rel = [r for r in caller.relocations if r['section'] == sec['index']]
            need(len(rel) == 1 and rel[0]['offset'] == 0 and rel[0]['type'] == 17 and rel[0]['addend'] == 0 and caller.symbols[rel[0]['symbol']]['name'] == NAME, 'caller relocation')
            script = d/'layout.ld'
            script.write_text('ENTRY(tsl9_record_dispatch_block_15e5a)\nrecord_flag_bd64 = 0x2000bf13;\nSECTIONS { .leaf 0xbd64 : { KEEP(*(.leaf)) } .caller 0x15e5a : { KEEP(*('+CALLER_SECTION+')) } }\n', encoding='ascii')
            base = [probe.LD, '--no-relax', '--gc-sections', '-T', script, '-o', d/'linked.elf']
            obj = d/(lang+'-caller.o'); leaf = d/(lang+'-leaf.o')
            def link(extra):
                return invoke(base + extra, d)
            rc, diag = link([obj])
            need(rc != 0 and b'undefined symbol: '+NAME.encode() in diag, 'missing provider diagnostic')
            results = {'missing_provider': 'expected undefined symbol', 'undefined_symbol': NAME}
            rc, _ = link(['--defsym='+NAME+'=tsl9_get_bd64', obj, leaf])
            need(rc == 0, 'candidate link')
            e = ELF((d/'linked.elf').read_bytes())
            c = e.section('.caller'); s = e.section('.leaf')
            need(c['address'] == PC and c['size'] == 4 and s['address'] == TARGET and s['size'] == 10, 'layout')
            raw = e.data(c); target_check(raw, TARGET)
            reference_call = data[probe.BIN][PC-0x8000:PC-0x8000+4]
            need(raw == reference_call and jal_target(reference_call, PC) == TARGET, 'caller reference mismatch')
            syms = [x for x in e.symbols if x['name'] == 'tsl9_get_bd64' and x['section'] == s['index']]
            need(len(syms) == 1 and syms[0]['value'] == TARGET, 'candidate identity')
            candidate = e.data(s)
            need(data_target(candidate) == data_target(reference) == 0x2000bf13, 'data target decode')
            results.update(link='pass', caller_bytes=raw.hex(), caller_target=hex(jal_target(raw, PC)), candidate_bytes=candidate.hex(), reference_bytes=reference.hex(), data_target=hex(data_target(candidate)), target_bytes='pass' if candidate == reference else 'FAIL')
            # A real link redirected to the wrong address, then rejected by decoder.
            rc, _ = link(['--defsym='+NAME+'=0xbd68', obj, leaf])
            need(rc == 0, 'wrong destination link')
            wrong = ELF((d/'linked.elf').read_bytes()).data('.caller')
            try:
                target_check(wrong, TARGET)
            except ValueError:
                results['wrong_caller_destination'] = 'rejected'
            else:
                raise ValueError('wrong caller accepted')
            # An unrelated symbol cannot satisfy the actual caller.
            rc, diag = link(['--defsym=wrong_provider=tsl9_get_bd64', obj, leaf])
            need(rc != 0 and b'undefined symbol: '+NAME.encode() in diag, 'wrong provider')
            results['wrong_provider'] = 'expected undefined symbol'
            rc, diag = link(['--defsym='+NAME+'=tsl9_get_bd64', obj, leaf, d/(lang+'-duplicate_owner_witness.o')])
            need(rc != 0 and b'duplicate symbol: tsl9_get_bd64' in diag, 'duplicate owner')
            results['duplicate_owner'] = 'expected duplicate symbol'
            report['cases'][lang] = results
    print(json.dumps(report, indent=2))
    return 1


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception:
        print('FAIL: <redacted>', file=sys.stderr)
        sys.exit(1)
