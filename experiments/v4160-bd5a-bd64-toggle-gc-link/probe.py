#!/usr/bin/env python3
"""Incomplete, fail-closed offline GC and link investigation; never runs target code."""
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TOOLS = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
PINS = {
    'src/native/receive/action_dispatch.c': '9e90217aa02b7e20fdd444a7a637d60c18a9b4da364c4337fe1004012aa06f23',
    'src/source-manifest.json': '30e7076ed9fa896f5745024ab6fa0a9f016124a2dd11ae12fe566e2107f06479',
    'experiments/tsl9-action-dispatch/spec-v1.json': 'e97c0eaee6942f05c03f235abfb92873e4492f66ac1aa0182e5c98b6b67eb9e0',
    'experiments/v4160-bd5a-symbolic-c/candidate.c': 'bcdd620449f9eda1c88fb32382689ee0265ccbda91bf458348910a6d088d29a7',
    'experiments/v4160-bd64-symbolic-c/candidate.c': '9b91d7ec92934269d9a0436d18751fca836501063a3ba75525759adc4a8c4bfd',
    'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin': '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
}
TOOLPINS = {'clang.exe': '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6',
            'ld.lld.exe': 'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f'}
HEADER = '7ce5540d5fb6e8da9760928e76cbdd5ebef329d701ad598d30d8e6f9d5d78b34'
READER_SHA = 'd8fa1c9d9b55fc2bf327f1a64a4c5e3c786172dcd3140d544abef6041fc85c69'
CALLERS = [('15e5a', 4, 'bd64', 0, 'ef000000'),
           ('15e5e', 22, 'bd5a', 18, '2244b24092440249134515001375f50f41016f000000')]

def need(ok, why):
    if not ok:
        raise ValueError(why)

def sha(b):
    return hashlib.sha256(b).hexdigest()

def pinned(path, digest):
    b = path.read_bytes()
    need(sha(b) == digest, 'hash mismatch: ' + str(path))
    return b

def sym(e, name):
    found = [s for s in e.symbols if s['name'] == name]
    need(len(found) == 1, 'symbol count: ' + name)
    return found[0]

def common(e, typ):
    need(e.header[0] == typ and e.header[3] == 0 and e.header[6] == 1, 'ELF type/entry/flags')
    need(not any(s['type'] in (9, 11, 19) for s in e.sections), 'unsupported ELF table')
    t = [s for s in e.sections if s['type'] == 2]
    need(len(t) == 1 and e.sections[t[0]['link']]['type'] == 3 and e.raw[t[0]['offset']:t[0]['offset']+16] == bytes(16), 'symbol table/null symbol')

def selection(e, row):
    suffix, size, provider, off, raw = row
    name = 'tsl9_record_dispatch_block_' + suffix
    sec = e.section('.text.' + name)
    need(tuple(sec[k] for k in ('type','flags','address','size','link','info','align','entsize')) == (1,6,0,size,0,0,2,0), 'caller section metadata ' + suffix)
    need(e.data(sec) == bytes.fromhex(raw), 'caller bytes ' + suffix)
    f = sym(e, name)
    need(tuple(f[k] for k in ('value','size','info','other','section')) == (0,size,0x12,0,sec['index']), 'caller function ' + suffix)
    target = sym(e, 'tsl9_record_dispatch_provider_' + provider)
    need(tuple(target[k] for k in ('value','size','info','other','section')) == (0,0,0x10,0,0), 'target undefined ' + suffix)
    rs = [r for r in e.relocations if r['section'] == sec['index']]
    need(len(rs) == 1 and tuple(rs[0][k] for k in ('offset','type','symbol','addend')) == (off,17,target['index'],0), 'caller RELA ' + suffix)
    relsec = [s for s in e.sections if s['type'] == 4 and s['info'] == sec['index']]
    need(len(relsec) == 1 and relsec[0]['size'] == 12 and relsec[0]['entsize'] == 12, 'caller RELA section ' + suffix)
    # Compare all symbols bound to the selected section, with section/symtab indices removed.
    members = sorted((s['name'], s['value'], s['size'], s['info'], s['other']) for s in e.symbols if s['section'] == sec['index'])
    return {'section': sec, 'function': f, 'target': target, 'relocation': rs[0], 'members': members, 'bytes': e.data(sec).hex()}

def gc_check(full, gc):
    common(full, 1); common(gc, 1)
    need(not full.program_headers and not gc.program_headers, 'ET_REL phdr')
    selected = []
    for row in CALLERS:
        a, b = selection(full, row), selection(gc, row)
        need(a['bytes'] == b['bytes'], 'selected raw byte identity')
        # STT_SECTION entries may be added by lld; compare all non-section symbols.
        need([x for x in a['members'] if x[3] != 3] == [x for x in b['members'] if x[3] != 3], 'selected symbols')
        selected.append({'full': a, 'gc': b})
    want = {'.text.tsl9_record_dispatch_block_' + r[0] for r in CALLERS}
    need({s['name'] for s in gc.sections if s['flags'] & 2} == want, 'unexpected GC alloc sections')
    need(len(gc.relocations) == 2 and len([s for s in gc.sections if s['type'] == 4]) == 2, 'unexpected GC relocation')
    undef = [s['name'] for s in gc.symbols if s['index'] and s['section'] == 0]
    need(sorted(undef) == sorted('tsl9_record_dispatch_provider_' + r[2] for r in CALLERS), 'unexpected GC undefined')
    addrsig = gc.section('.llvm_addrsig')
    need(not addrsig['flags'] & 2, 'addrsig alloc')
    return {'selected': selected, 'full_sha256': sha(full.raw), 'gc_sha256': sha(gc.raw),
            'full_section_count': len(full.sections), 'gc_sections': gc.sections,
            'gc_undefined': undef, 'gc_addrsig_raw': gc.data(addrsig).hex(),
            'gc_addrsig_note': 'Raw only; linker semantics and index remapping are not established.'}

def leaf(e, kind):
    common(e, 1); need(not e.program_headers, 'leaf phdr')
    sec = e.section('.leaf')
    need({s['name'] for s in e.sections if s['flags'] & 2} == {'.text', '.leaf'} and e.section('.text')['size'] == 0, 'leaf unexpected alloc section')
    need(tuple(sec[k] for k in ('type','flags','address','size','align')) == (1,6,0,10,2), 'leaf section')
    f = sym(e, 'tsl9_record_dispatch_provider_' + kind)
    need(tuple(f[k] for k in ('value','size','info','other','section')) == (0,10,0x12,0,sec['index']), 'leaf function')
    d = sym(e, 'record_flag_bf13')
    need(tuple(d[k] for k in ('value','size','info','other','section')) == (0,0,0x10,0,0), 'leaf undefined')
    raw = '970700002380a7008280' if kind == 'bd5a' else '17050000034505008280'
    need(e.data(sec) == bytes.fromhex(raw), 'leaf unrelocated instructions')
    need(len(e.relocations) == 2 and len([s for s in e.sections if s['type'] == 4]) == 1, 'leaf RELA count')
    hi, lo = e.relocations
    need(tuple(hi[k] for k in ('section','offset','type','symbol','addend')) == (sec['index'],0,23,d['index'],0), 'leaf HI20')
    need(tuple(lo[k] for k in ('section','offset','type','addend')) == (sec['index'],4,25 if kind == 'bd5a' else 24,0), 'leaf LO12')
    anchor = e.symbols[lo['symbol']]
    need(tuple(anchor[k] for k in ('value','size','info','other','section')) == (0,0,0,0,sec['index']), 'leaf anchor')
    return {'sha256': sha(e.raw), 'section': sec, 'function': f, 'target': d, 'anchor': anchor, 'relocations': e.relocations, 'bytes': raw}

def final_check(e, witness, expected):
    common(e, 2)
    need(not any(p[0] == 1 for p in e.program_headers), 'PT_LOAD')
    need(not e.relocations and not any(s['type'] == 4 for s in e.sections), 'remaining relocations')
    need(not any(s['index'] and s['section'] == 0 for s in e.symbols), 'undefined symbol')
    addresses = {'.bd5a': 0xbd5a, '.bd64': 0xbd64, '.c15e5a': 0x15e5a, '.c15e5e': 0x15e5e}
    need({s['name'] for s in e.sections if s['flags'] & 2} == set(addresses), 'final alloc sections: ' + repr([(s['name'],s['size']) for s in e.sections if s['flags'] & 2]))
    for name, addr in addresses.items():
        s = e.section(name)
        need((s['type'],s['flags'],s['address'],s['size']) == (1,6,addr,len(expected[name])), 'final section shape: ' + name)
        need(e.data(s) == expected[name], 'final exact bytes: ' + name)
        func = ('tsl9_record_dispatch_provider_' + name[1:] if name.startswith('.bd') else
                'tsl9_record_dispatch_block_' + name[2:])
        f = sym(e, func)
        need((f['value'],f['size'],f['info'],f['other'],f['section']) == (addr,s['size'],0x12,0,s['index']), 'final function: ' + name)
    d = sym(e, 'record_flag_bf13')
    need((d['value'],d['size'],d['info'],d['other'],d['section']) == (witness,0,0x10,0,0xfff1), 'final data ABS')
    global_names = {s['name'] for s in e.symbols if s['info'] >> 4 in (1,2)}
    expected_names = {'record_flag_bf13', 'tsl9_record_dispatch_provider_bd5a', 'tsl9_record_dispatch_provider_bd64', 'tsl9_record_dispatch_block_15e5a', 'tsl9_record_dispatch_block_15e5e'}
    need(global_names == expected_names, 'final unexpected global names: ' + repr(global_names))
    return {n: e.data(n).hex() for n in addresses}

def check_matrix(cases):
    keys = [(c['language'], c['case']) for c in cases]
    want = {(lang, case) for lang in ('c11','c++17') for case in ('positive','wrong_data')}
    need(len(keys) == len(want) and set(keys) == want, 'incomplete/duplicate matrix')

def run(cmd, expect=0):
    p = subprocess.run([str(x) for x in cmd], capture_output=True, timeout=90)
    need((p.returncode == 0) == (expect == 0), 'command exit %d: %r\n%s' % (p.returncode, cmd, p.stderr.decode('utf-8','replace')))
    return {'argv': [str(x) for x in cmd], 'returncode': p.returncode, 'stdout': p.stdout.decode('utf-8','replace'), 'stderr': p.stderr.decode('utf-8','replace')}

def main():
    data = {n: pinned(ROOT / n, h) for n,h in PINS.items()}
    for n,h in TOOLPINS.items(): pinned(TOOLS / n, h)
    pinned(TOOLS.parent / 'lib/clang/18/include/stdint.h', HEADER)
    manifest = json.loads(data['src/source-manifest.json'])
    rows = [r for r in manifest['files'] if r.get('destination') == 'src/native/receive/action_dispatch.c']
    need(len(rows) == 1 and rows[0]['sha256'] == PINS['src/native/receive/action_dispatch.c'] and rows[0]['origin_sha256'] == rows[0]['sha256'], 'manifest source record')
    spec = json.loads(data['experiments/tsl9-action-dispatch/spec-v1.json'])
    need(spec['source_sha256'] == rows[0]['sha256'] and spec['profile'] == 'queue-consumer-a0-a5', 'spec source/profile')
    ns = {'__name__': 'pinned_reader'}
    reader = pinned(HERE / 'elf.py', READER_SHA)
    exec(compile(reader, '<pinned local reader>', 'exec'), ns)
    ELF = ns['ELF']
    binary = data['firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin']
    need(len(binary) == 76800, 'BIN length')
    report = {'status': 'INCOMPLETE_FAIL_CLOSED', 'input_sha256': PINS, 'tool_sha256': TOOLPINS,
              'stdint_sha256': HEADER, 'reader_sha256': READER_SHA, 'manifest_note': 'Pinned current working-tree manifest; publication identity not established.',
              'languages': {}, 'cases': [], 'limitations': ['full selected provenance and complete acceptance tests are not implemented', 'published manifest identity is not established', 'addrsig linker semantics unknown', 'not an ABI, hardware, full-unit or pure-C firmware proof']}
    with tempfile.TemporaryDirectory(prefix='bd5a-gc-', dir=HERE) as td:
        t = Path(td)
        files = []
        for i,n in enumerate(('src/native/receive/action_dispatch.c','experiments/v4160-bd5a-symbolic-c/candidate.c','experiments/v4160-bd64-symbolic-c/candidate.c')):
            p = t / ('source%d.c' % i); p.write_bytes(data[n]); files.append(p)
        flags = ['--target=riscv32-unknown-elf','-march=rv32imac_zicsr','-mabi=ilp32','-mcmodel=medany','-mno-relax','-fno-pic','-ffreestanding','-fno-stack-protector','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-Oz','-Wall','-Wextra','-Werror']
        for standard, lang, skey in [('c11','c','c'),('c++17','c++','cpp')]:
            out = report['languages'][standard] = {'commands': []}
            caller, gc, setter, getter = [t / (standard.replace('+','p') + '-' + n + '.o') for n in ('full','gc','setter','getter')]
            cmds = [[TOOLS/'clang.exe', *spec['flags'][skey], '-c', files[0], '-o', caller],
                    [TOOLS/'ld.lld.exe','-r','--no-relax','--gc-sections','-u','tsl9_record_dispatch_block_15e5a','-u','tsl9_record_dispatch_block_15e5e',caller,'-o',gc],
                    [TOOLS/'clang.exe',*flags,*['-ffixed-x%d' % r for r in range(11,15)],'-Dcandidate=tsl9_record_dispatch_provider_bd5a','-Drecord_flag_bd5a=record_flag_bf13','-x',lang,'-std='+standard,'-c',files[1],'-o',setter],
                    [TOOLS/'clang.exe',*flags,'-Dtsl9_get_bd64=tsl9_record_dispatch_provider_bd64','-Drecord_flag_bd64=record_flag_bf13','-x',lang,'-std='+standard,'-c',files[2],'-o',getter]]
            for cmd in cmds: out['commands'].append(run(cmd))
            full_elf, gc_elf = ELF(caller.read_bytes()), ELF(gc.read_bytes())
            out['gc'] = gc_check(full_elf, gc_elf)
            mutated = ELF(gc.read_bytes())
            mutated.relocations[0]['addend'] = 2
            try:
                gc_check(full_elf, mutated)
            except ValueError as exc:
                out['synthetic_rela_mutation_rejected'] = str(exc)
            else:
                raise ValueError('mutated caller RELA accepted')
            out['setter'] = leaf(ELF(setter.read_bytes()), 'bd5a')
            out['getter'] = leaf(ELF(getter.read_bytes()), 'bd64')
            # The following links are observations only; no acceptance claim is made.
            for label, address in [('positive',0x2000bf13),('wrong_data',0x2000cf13)]:
                script = t / (standard.replace('+','p')+'-'+label+'.ld')
                image = t / (standard.replace('+','p')+'-'+label+'.elf')
                layout = ('PHDRS { none PT_NULL; }\nrecord_flag_bf13 = 0x%x;\nSECTIONS {\n' % address +
                    '.bd5a 0xbd5a : { *setter.o(.leaf) } :none\n.bd64 0xbd64 : { *getter.o(.leaf) } :none\n' +
                    ''.join('.c%s 0x%s : { *(.text.tsl9_record_dispatch_block_%s) } :none\n' % (r[0],r[0],r[0]) for r in CALLERS) + '/DISCARD/ : { *(.text) }\n}\n')
                script.write_text(layout, encoding='ascii')
                cmd = [TOOLS/'ld.lld.exe','--no-relax','-T',script,'-o',image,gc,setter,getter]
                out['commands'].append(run(cmd))
                e = ELF(image.read_bytes())
                refs = {name: binary[addr-0x8000:addr-0x8000+size] for name,addr,size in [('.bd5a',0xbd5a,10),('.bd64',0xbd64,10),('.c15e5a',0x15e5a,4),('.c15e5e',0x15e5e,22)]}
                need(sum(map(len,refs.values())) == 46, 'reference windows')
                expected = dict(refs)
                if label == 'wrong_data':
                    expected['.bd5a'] = bytes.fromhex('97170020a38ca71a8280')
                    expected['.bd64'] = bytes.fromhex('171500200345f51a8280')
                    need(all(expected[n] != refs[n] for n in ('.bd5a','.bd64')), 'negative leaf mismatch')
                observed = final_check(e, address, expected)
                out[label] = {'sha256': sha(e.raw), 'script': layout, 'program_headers': e.program_headers,
                    'sections': observed}
                report['cases'].append({'language': standard, 'case': label})
            out['reference'] = {name: b.hex() for name,b in refs.items()}
            # Omit the bd5a provider, retaining both selected caller relocations.
            cmd = [TOOLS/'ld.lld.exe','--no-relax','-T',script,'-o',image,gc,getter]
            missing = run(cmd, expect=1)
            need('undefined symbol' in missing['stderr'] and 'tsl9_record_dispatch_provider_bd5a' in missing['stderr'], 'missing provider diagnostic')
            out['missing_provider'] = missing
    check_matrix(report['cases'])
    print(json.dumps(report, indent=2))
    print('FAILED: observational probe only; mandatory acceptance checks are incomplete', file=sys.stderr)
    return 1

if __name__ == '__main__':
    try: sys.exit(main())
    except Exception as exc:
        print('FAILED: ' + str(exc), file=sys.stderr)
        sys.exit(1)
