#!/usr/bin/env python3
"""Offline ET_REL observations only: always nonzero, even on complete collection."""
import difflib
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TOOLDIR = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
CLANG = TOOLDIR / 'clang.exe'
LD = TOOLDIR / 'ld.lld.exe'
PINS = {
 'experiments/v4160-bd46-bd50-unit-projection/probe.py': 'ece89226bae692cacc33092c9da28533f50e65d969d44893bb777bd53d5f1c73',
 'experiments/v4160-bd46-symbolic-c/verify.py': '7ac1fbac0030863ce2114789816528eb33d8bc2b2c9f42a0273618b5fb3f6f88',
 'experiments/v4160-bd50-symbolic-c/verify.py': '1f1f9211a323741ffbf9b205511e11281efd75e6d54448ef4a835ca1adf34f66',
 'experiments/v4160-bd46-symbolic-c/candidate.c': '39d194961f6aba4d503a3fe122a9b312e372d5e45273a4871ccaaf425d29949f',
 'experiments/v4160-bd50-symbolic-c/candidate.c': '9cb990b4e9a7a7c12abd604db978058c49ec8ed27348f9018ad3469f8e7fde23',
}
TOOL_PINS = {CLANG: '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6', LD: 'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f'}
LIMIT = 4 * 1024 * 1024
CAND_FLAGS = ['--target=riscv32-unknown-elf','-march=rv32imac_zicsr','-mabi=ilp32','-mcmodel=medany','-mno-relax','-fno-pic','-ffreestanding','-fno-stack-protector','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-Oz','-Wall','-Wextra','-Werror']
SCRIPT = b'SECTIONS { .text.candidate_bd46 : { *bd46.o(.leaf) } .text.candidate_bd50 : { *bd50.o(.leaf) } }\n'


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def read_bounded(path, limit=LIMIT):
    with path.open('rb') as f:
        data = f.read(limit + 1)
    need(len(data) <= limit, 'oversized: ' + str(path))
    return data


def pinned(path, expected, limit=LIMIT):
    data = read_bounded(path, limit)
    need(sha(data) == expected, 'hash mismatch: ' + str(path))
    return data


def decode_addrsig(data, symbols):
    """ULEB32, max five bytes each; report exact encoding and full resolved entry."""
    records = []
    pos = 0
    while pos < len(data):
        start = pos
        value = 0
        for n in range(5):
            need(pos < len(data), 'truncated ULEB')
            byte = data[pos]
            pos += 1
            need(n != 4 or byte <= 15, 'ULEB32 overflow')
            value |= (byte & 127) << (7*n)
            if not byte & 128:
                break
        else:
            raise ValueError('ULEB too long')
        need(value < len(symbols), 'addrsig symbol index out of bounds')
        need(symbols[value]['index'] == value, 'symbol indexing')
        records.append({'offset': start, 'bytes': data[start:pos].hex(), 'index': value, 'symbol': symbols[value]})
    return records


def inventory(raw, ELF):
    e = ELF(raw)
    need(e.header[0] == 1 and e.header[1] == 243 and e.header[2] == 1 and e.header[3] == 0 and not e.program_headers, 'not expected ET_REL header')
    need(e.header[7] == 52 and e.header[10] == 40, 'ELF header size')
    tabs = [s for s in e.sections if s['type'] == 2]
    need(len(tabs) == 1 and e.sections[tabs[0]['link']]['type'] == 3, 'symtab link')
    need(not any(s['type'] in (9, 11, 19) for s in e.sections), 'unsupported REL/DYNSYM/RELR')
    rel = []
    for r in e.relocations:
        item = dict(r)
        item['owner'] = e.sections[r['section']]['name']
        item['target'] = e.symbols[r['symbol']]
        rel.append(item)
    need(sum(s['size']//12 for s in e.sections if s['type'] == 4) == len(rel), 'relocation count')
    sections = []
    sigs = []
    for section in e.sections:
        row = dict(section)
        row['raw_hex'] = None if section['type'] == 8 else e.data(section).hex()
        sections.append(row)
        if section['name'] == '.llvm_addrsig' or section['type'] == 0x6fff4c03:
            need(section['name'] == '.llvm_addrsig' and section['type'] == 0x6fff4c03 and section['flags'] == 0x80000000 and section['link'] in (0, tabs[0]['index']) and section['info'] == 0, 'addrsig metadata')
            sigs.append({'section': row, 'linked_section': e.sections[section['link']]['name'], 'resolution_basis': 'sh_link symtab' if section['link'] == tabs[0]['index'] else 'provisional sole symtab: sh_link is zero, semantic link unproven', 'resolved': decode_addrsig(e.data(section), e.symbols)})
    need(len(sigs) <= 1, 'multiple addrsigs')
    return {'sha256': sha(raw), 'size': len(raw), 'elf_header': e.header, 'program_headers': e.program_headers, 'sections': sections, 'symbols': e.symbols, 'relocations': rel, 'llvm_addrsig': sigs}


def put(path, data):
    need(not path.exists(), 'refusing overwrite: ' + str(path))
    path.write_bytes(data)
    need(read_bounded(path) == data, 'snapshot changed: ' + str(path))


def execute(cmd, out, env, log):
    p = subprocess.run([str(x) for x in cmd], cwd=out, env=env, capture_output=True, timeout=120)
    log.append({'command': [str(x) for x in cmd], 'returncode': p.returncode, 'stdout_hex': p.stdout.hex(), 'stderr_hex': p.stderr.hex()})
    need(p.returncode == 0, 'command failed: ' + repr(cmd) + '\n' + p.stderr.decode(errors='replace'))


def main():
    need(len(sys.argv) == 2 and Path(sys.argv[1]).name == sys.argv[1] and sys.argv[1] not in ('.', '..'), 'supply a fresh output name')
    out = HERE / sys.argv[1]
    need(not out.exists(), 'output exists')
    out.mkdir()
    report = {'passed': False, 'complete': False, 'python': sys.version, 'optimize': sys.flags.optimize, 'commands': [], 'inputs': {}, 'objects': {}, 'error': None}
    env = os.environ.copy()
    env.update(TEMP=str(out), TMP=str(out), TMPDIR=str(out), PYTHONDONTWRITEBYTECODE='1')
    try:
        files = {p: pinned(ROOT / p, h) for p, h in PINS.items()}
        report['inputs'].update({p: sha(b) for p, b in files.items()})
        for path, pin in TOOL_PINS.items():
            report['inputs'][str(path)] = sha(pinned(path, pin, 256*1024*1024))
        ns = {'__name__': 'pinned_projection', '__file__': str(ROOT/'experiments/v4160-bd46-bd50-unit-projection/probe.py')}
        exec(compile(files['experiments/v4160-bd46-bd50-unit-projection/probe.py'], 'pinned_projection', 'exec'), ns)
        inputs, spec, ELF = ns['snapshot_inputs']()
        report['inputs'].update({p: sha(b) for p, b in inputs.items()})
        report['inputs']['stdint.h'] = spec['stdint_sha256']
        report['profile'] = spec['profile']
        report['unit_flags'] = spec['flags']
        report['candidate_flags'] = {k: CAND_FLAGS + ['-x', lang, '-std='+std] for k, lang, std in [('c','c','c11'),('cpp','c++','c++17')]}
        report['split_sha256'] = sha(ns['split_source'](inputs[ns['SRC']]))
        put(out/'original.c', inputs[ns['SRC']]); put(out/'split.c', ns['split_source'](inputs[ns['SRC']]))
        for leaf in ('bd46','bd50'):
            put(out/(leaf+'.c'), files['experiments/v4160-'+leaf+'-symbolic-c/candidate.c'])
        put(out/'sections.ld', SCRIPT)
        report['inputs']['sections.ld'] = sha(SCRIPT)
        for tool in (CLANG, LD):
            execute([tool, '--version'], out, env, report['commands'])
        for mode in ('c','cpp'):
            work = out / mode
            work.mkdir()
            for form in ('original','split'):
                execute([CLANG, *spec['flags'][mode], '-c', out/(form+'.c'), '-o', work/(form+'.o')], out, env, report['commands'])
            for leaf in ('bd46','bd50'):
                execute([CLANG, *report['candidate_flags'][mode], '-c', out/(leaf+'.c'), '-o', work/(leaf+'.o')], out, env, report['commands'])
            execute([LD, '-r', '--no-relax', '-o', work/'original-linked.o', work/'original.o'], out, env, report['commands'])
            execute([LD, '-r', '--no-relax', '-T', out/'sections.ld', '-o', work/'split-linked.o', work/'split.o', work/'bd46.o', work/'bd50.o'], out, env, report['commands'])
            for name in ('original','split','bd46','bd50','original-linked','split-linked'):
                path = work/(name+'.o')
                snap = read_bounded(path)
                inv = inventory(snap, ELF)
                if name == 'split-linked':
                    names = [s['name'] for s in inv['sections']]
                    need('.text.candidate_bd46' in names and '.text.candidate_bd50' in names and '.leaf' not in names, 'candidate section separation')
                data = (json.dumps(inv, indent=2, ensure_ascii=True)+'\n').encode()
                put(work/(name+'.json'), data)
                report['objects'][mode+'/'+name] = {'sha256': sha(snap), 'inventory_sha256': sha(data), 'sections': len(inv['sections']), 'symbols': len(inv['symbols']), 'relocations': len(inv['relocations']), 'addrsig_count': sum(len(s['resolved']) for s in inv['llvm_addrsig'])}
            a = (work/'original-linked.json').read_text(encoding='utf-8').splitlines(keepends=True)
            b = (work/'split-linked.json').read_text(encoding='utf-8').splitlines(keepends=True)
            diff = ''.join(difflib.unified_diff(a, b, fromfile='original-linked.json', tofile='split-linked.json')).encode()
            put(work/'full.diff', diff)
            report['objects'][mode+'/diff_sha256'] = sha(diff)
        report['complete'] = True
    except Exception as exc:
        report['error'] = repr(exc)
    finally:
        (out/'report.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'passed': False, 'complete': report['complete'], 'error': report['error'], 'report': str(out/'report.json')}))
    return 1


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as exc:
        print('FAIL:', exc, file=sys.stderr)
        sys.exit(1)
