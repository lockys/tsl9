#!/usr/bin/env python3
"""Compare real ET_REL projections and link an isolated TX with conditional RAM."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import runpy
import struct
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = HERE / 'tx.c'
RAM = ROOT / 'src/native/tx_candidate/conditional_storage.c'
PROFILE = ROOT / 'src/native/tx_candidate/verify.py'
PARSER = ROOT / 'src/native/tx_candidate/postpass/elf32.py'
SURVEY = ROOT / 'experiments/v4160-symbolic-direct-full-next/survey_tx.py'
IMAGE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
NAME = '__tsl9v4160_data_2000b18c'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def projected(case):
    starts = {r['name']: r['start'] - 0x8a56 for r in case['sections']}
    symbols = [s for s in case['symbols'] if s['info'] >> 4 == 1]
    require(len(symbols) == 13, 'original global count')
    result = {s['name']: (starts[s['section']] + s['value'], s['size'], s['info'], s['other']) for s in symbols}
    require(len(result) == 13 and all(v[2:] == (18, 0) for v in result.values()), 'original metadata')
    return result


def check_symbols(obj, expected):
    require(obj.kind == 1, 'not ET_REL')
    sec = obj.byname['.text.tx']
    require(sec['size'] == 280, 'TX object size')
    symbols = [s for s in obj.symbols if s['index'] != 0 and s['info'] >> 4 in (1, 2)]
    actual = {s['name']: (s['index'], s['value'], s['size'], s['info'], s['other']) for s in symbols}
    allowed = {name: (sec['index'], *metadata) for name, metadata in expected.items()}
    allowed['tx_study'] = (sec['index'], 0, 280, 18, 0)
    require(len(symbols) == len(allowed) and len(actual) == len(allowed) and actual == allowed, 'split symbol projection mismatch')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tool-dir', type=Path, required=True)
    ap.add_argument('--baseline', type=Path, default=ROOT / 'experiments/v4160-a968-formal-sandbox/run-02/aggregate-baseline')
    args = ap.parse_args()
    def tool(name):
        p = args.tool_dir / (name + '.exe')
        p = p if p.is_file() else args.tool_dir / name
        require(p.is_file(), 'missing tool: ' + str(p))
        return str(p.resolve())
    def run(cmd, cwd, error=None):
        p = subprocess.run([str(x) for x in cmd], cwd=cwd, text=True, capture_output=True)
        require((p.returncode == 0) if error is None else (p.returncode != 0 and error in p.stderr),
                'unexpected tool result: ' + str(cmd) + '\n' + p.stderr)
    inputs = [SOURCE, RAM, PROFILE, PARSER, SURVEY, IMAGE]
    before = {str(p): digest(p.read_bytes()) for p in inputs}
    image = IMAGE.read_bytes()
    require(len(image) == 76800 and digest(image) == '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667', 'BIN pin')
    expected_bytes = image[0xa56:0xb6e]
    require(digest(expected_bytes) == '3b01d76ded6b08cb239ca3c8d7e789db8b0b7149d4c6d4e48c50d987a1ef2f0b', 'TX pin')
    survey = runpy.run_path(str(SURVEY))['survey'](args.baseline.resolve())
    projections = {name: projected(case) for name, case in survey['cases'].items()}
    expected = next(iter(projections.values()))
    require(all(x == expected for x in projections.values()), 'aggregate projections differ')
    tree = ast.parse(PROFILE.read_text(encoding='utf-8'))
    assignments = {n.targets[0].id: n.value for n in tree.body if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)}
    env = {'__builtins__': {}, 'range': range, 'str': str}
    env['allowed'] = eval(compile(ast.Expression(assignments['allowed']), '<profile>', 'eval'), env)
    common = eval(compile(ast.Expression(assignments['common']), '<profile>', 'eval'), env)
    ELF = runpy.run_path(str(PARSER))['ELF']
    layout = '''PHDRS { diagnostic PT_NULL; }
SECTIONS {
 .tx 0x8a56 : SUBALIGN(1) { KEEP(*(.text.tx)) } :NONE
 .ram 0x2000b18c (NOLOAD) : { KEEP(*(.bss.tsl9_tx_storage)) } :NONE
 ASSERT(ADDR(.tx) == 0x8a56 && SIZEOF(.tx) == 280, "TX placement/size")
 ASSERT(ADDR(.ram) == 0x2000b18c && SIZEOF(.ram) == 2124, "RAM placement/size")
 ASSERT(__tsl9v4160_data_2000b18c == ADDR(.ram), "RAM symbol placement")
}
'''
    results = {}
    with tempfile.TemporaryDirectory(prefix='work-', dir=HERE) as tmp:
        d = Path(tmp)
        (d / 'layout.ld').write_text(layout, encoding='ascii')
        source = SOURCE.read_text(encoding='utf-8')
        target = 'TX_ALIAS(tsl9_transport_frame_8a5e, 8, 28)'
        require(source.count(target) == 1, 'mutation anchor')
        mutations = {'offset': source.replace(target, 'TX_ALIAS(tsl9_transport_frame_8a5e, 10, 28)'),
                     'size': source.replace(target, 'TX_ALIAS(tsl9_transport_frame_8a5e, 8, 26)'),
                     'name': source.replace(target, 'TX_ALIAS(tsl9_transport_frame_8a5f, 8, 28)'),
                     'weak export': source + '\n__asm__(".weak unexpected_weak\\n.set unexpected_weak,tx_study\\n");\n',
                     'other section export': source + '\n__asm__(".data\\n.globl unexpected_data\\nunexpected_data: .word 0\\n");\n',
                     'tx_study metadata': source.replace('naked, used, section', 'naked, used, visibility("hidden"), section')}
        for mode, lang, std in [('c11', 'c', 'c11'), ('c++17', 'c++', 'c++17')]:
            flags = [*common, '-x', lang, '-std=' + std] + (['-fno-exceptions'] if lang == 'c++' else [])
            def compile_file(path, output):
                run([tool('clang'), *flags, '-c', path, '-o', output], d)
            compile_file(SOURCE, 'tx.o')
            compile_file(RAM, 'ram.o')
            obj, ram = ELF(d / 'tx.o'), ELF(d / 'ram.o')
            check_symbols(obj, expected)
            rel = [(r['owner'], r['offset'], r['type'], r['symbol']['name'], r['addend']) for r in obj.relocations]
            require(rel == [('.text.tx', 128, 23, NAME, 0), ('.text.tx', 132, 24, '.Lpcrel_tx_ram', 0)], 'relocations')
            require(obj.relocations[0]['symbol']['index'] == 0 and obj.relocations[1]['symbol']['index'] == obj.byname['.text.tx']['index'] and obj.relocations[1]['symbol']['value'] == 128, 'relocation targets')
            rs = ram.byname['.bss.tsl9_tx_storage']
            syms = [s for s in ram.symbols if s['name'] == NAME]
            require((rs['type'], rs['size'], rs['alignment']) == (8, 2124, 4) and len(syms) == 1 and (syms[0]['index'], syms[0]['value'], syms[0]['size'], syms[0]['info'], syms[0]['other']) == (rs['index'], 0, 2124, 17, 0), 'RAM object')
            for label, mutated_source in mutations.items():
                mutated = d / 'mutated.c'
                mutated.write_text(mutated_source, encoding='utf-8')
                compile_file(mutated, 'mutated.o')
                try:
                    check_symbols(ELF(d / 'mutated.o'), expected)
                except ValueError as exc:
                    require(str(exc) == 'split symbol projection mismatch', 'wrong mutation rejection')
                else:
                    raise ValueError('accepted ' + label + ' mutation')
            ld = [tool('ld.lld'), '--no-undefined', '--no-relax', '-T', 'layout.ld']
            run(ld + ['tx.o', '-o', 'missing.elf'], d, 'undefined symbol: ' + NAME)
            run(ld + ['tx.o', 'ram.o', 'ram.o', '-o', 'duplicate.elf'], d, 'duplicate symbol: ' + NAME)
            run(ld + ['tx.o', 'tx.o', 'ram.o', '-o', 'duplicate-tx.elf'], d, 'duplicate symbol:')
            # This synthetic relocation is not an incoming reference from a saved aggregate.
            (d / 'reference.s').write_text('.section .data\n.word tsl9_transport_frame_8a5f\n', encoding='ascii')
            run([tool('clang'), '--target=riscv32-unknown-elf', '-march=rv32imac_zicsr', '-mabi=ilp32', '-c', d / 'reference.s', '-o', 'reference.o'], d)
            run(ld + ['tx.o', 'ram.o', 'reference.o', '-o', 'missing-alias.elf'], d, 'undefined symbol: tsl9_transport_frame_8a5f')
            run(ld + ['tx.o', 'ram.o', '-o', 'linked.elf'], d)
            linked = ELF(d / 'linked.elf')
            tx, data = linked.byname['.tx'], linked.byname['.ram']
            require(linked.kind == 2 and (tx['address'], tx['size'], tx['type']) == (0x8a56, 280, 1) and linked.data(tx) == expected_bytes, 'linked TX bytes')
            for name, (offset, size, info, other) in expected.items():
                matches = [s for s in linked.symbols if s['name'] == name]
                require(len(matches) == 1 and (matches[0]['index'], matches[0]['value'], matches[0]['size'], matches[0]['info'], matches[0]['other']) == (tx['index'], 0x8a56 + offset, size, info, other), 'linked alias mismatch: ' + name)
            require((data['address'], data['size'], data['type']) == (0x2000b18c, 2124, 8), 'linked RAM')
            found = [s for s in linked.symbols if s['name'] == NAME]
            require(len(found) == 1 and (found[0]['index'], found[0]['value'], found[0]['size'], found[0]['info'], found[0]['other']) == (data['index'], 0x2000b18c, 2124, 17, 0), 'linked RAM symbol')
            phoff = struct.unpack_from('<I', linked.raw, 28)[0]
            phsize, phcount = struct.unpack_from('<HH', linked.raw, 42)
            require(all(struct.unpack_from('<I', linked.raw, phoff + i * phsize)[0] != 1 for i in range(phcount)), 'PT_LOAD')
            results[mode] = {'projected_symbols': len(expected), 'linked_bytes': len(expected_bytes), 'tx_sha256': digest(expected_bytes), 'mutations_rejected': list(mutations), 'linker_rejections': ['missing RAM', 'duplicate RAM', 'duplicate TX', 'missing alias']}
    require(before == {str(p): digest(p.read_bytes()) for p in inputs}, 'input changed during run')
    print(json.dumps({'passed': True, 'aggregate_sha256': {k: v['sha256'] for k, v in survey['cases'].items()}, 'results': results, 'integration': False, 'runtime': False}, sort_keys=True))


if __name__ == '__main__':
    main()
