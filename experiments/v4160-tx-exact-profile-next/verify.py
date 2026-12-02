#!/usr/bin/env python3
"""Offline, isolated fixed-PC compiler experiment; all build outputs are temporary."""
import argparse
import ast
import hashlib
import json
import runpy
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'experiments/v4160-tx-selected-overlay-next/tx.c'
IMAGE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
ELF = runpy.run_path(str(ROOT / 'src/native/tx_candidate/postpass/elf32.py'))['ELF']
decode = runpy.run_path(str(ROOT / 'experiments/v4160-tx-selected-overlay-next/verify.py'))['decode_ram_address']

def require(condition, message):
    if not condition:
        raise ValueError(message)

def run(cmd, cwd):
    p = subprocess.run([str(x) for x in cmd], cwd=cwd, capture_output=True, text=True)
    if p.returncode:
        # Never publish compiler diagnostics, which may contain local paths.
        raise RuntimeError('tool failed: ' + Path(cmd[0]).name + ', exit ' + str(p.returncode))
    return p

def section(elf, name, address, size):
    s = elf.byname.get(name)
    require(s is not None and s['address'] == address and s['size'] == size, 'section placement/size')
    return elf.data(s)

def compare(actual, original):
    require(actual == original, 'TX bytes differ from pinned original')

def expected_failure(fn, message):
    try:
        fn()
    except ValueError as exc:
        require(str(exc) == message, 'wrong negative-control failure')
    else:
        raise ValueError('negative control accepted')

def projection(e):
    symbols = sorted((s['name'], s['value'], s['size'], s['info'], s['other'], e.sections[s['index']]['name'] if 0 < s['index'] < len(e.sections) else s['index']) for s in e.symbols if s['name'] and (s['index'] == e.byname['.text.tx']['index'] or s['index'] == 0))
    relocs = sorted((r['owner'], r['offset'], r['type'], r['addend'], r['symbol']['name']) for r in e.relocations)
    return symbols, relocs

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--tool-dir', type=Path, required=True)
    args = p.parse_args()
    def tool(name):
        path = args.tool_dir / (name + '.exe')
        return path.resolve() if path.is_file() else (args.tool_dir / name).resolve()
    image = IMAGE.read_bytes()
    require(len(image) == 76800 and hashlib.sha256(image).hexdigest() == SHA, 'reference identity mismatch')
    expected = image[0x8a56 - 0x8000:0x8a56 - 0x8000 + 280]
    require(len(expected) == 280, 'reference slice')
    # Exact order transcribed from src/native/tx_candidate/verify.py; no flags appended.
    allowed = {1, 2, 5, 6, 7, *range(10, 18), *range(28, 32)}
    common = ['--target=riscv32-unknown-elf', '-march=rv32imac_zicsr', '-mabi=ilp32', '-Oz', '-mllvm', '-enable-machine-outliner=never', '-ffreestanding', '-fno-builtin', '-fno-stack-protector', '-fno-unwind-tables', '-fno-asynchronous-unwind-tables', '-mno-relax', '-ffunction-sections', '-fdata-sections', '-Wall', '-Wextra', '-Werror'] + ['-ffixed-x'+str(i) for i in range(1, 32) if i not in allowed]
    # Detect profile drift without importing the verifier, whose module runs a build.
    tree = ast.parse((ROOT / 'src/native/tx_candidate/verify.py').read_text(encoding='utf-8'))
    assignments = {n.targets[0].id: n.value for n in tree.body if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)}
    profile_allowed = eval(compile(ast.Expression(assignments['allowed']), '<profile>', 'eval'), {'__builtins__': {}, 'range': range})
    profile_common = eval(compile(ast.Expression(assignments['common']), '<profile>', 'eval'), {'__builtins__': {}, 'range': range, 'str': str, 'allowed': profile_allowed})
    require(common == profile_common, 'exact common flags drift')
    prior = ['--target=riscv32-unknown-elf', '-march=rv32imac_zicsr', '-mabi=ilp32', '-mno-relax', '-ffreestanding']
    results = {}
    with tempfile.TemporaryDirectory(prefix='tx-profile-') as tmp:
        d = Path(tmp)
        (d / 'candidate.c').write_bytes(SOURCE.read_bytes())
        (d / 'layout.ld').write_text('SECTIONS { .tx_replacement 0x8a56 : { *(.text.tx) } }\n', encoding='ascii')
        for mode, language, standard in [('c', 'c', 'c11'), ('cpp', 'c++', 'c++17')]:
            lang = ['-x', language, '-std='+standard]
            exact_lang = lang + (['-fno-exceptions'] if mode == 'cpp' else [])
            for label, flags in [('prior', prior + lang), ('exact', common + exact_lang)]:
                run([tool('clang'), *flags, '-c', 'candidate.c', '-o', label+'.o'], d)
            old, new = ELF(d/'prior.o'), ELF(d/'exact.o')
            require(old.kind == new.kind == 1, 'expected ET_REL')
            oldbytes = section(old, '.text.tx', 0, 280)
            newbytes = section(new, '.text.tx', 0, 280)
            oldsym, oldrel = projection(old)
            newsym, newrel = projection(new)
            require(oldbytes == newbytes, 'ET_REL section bytes differ')
            require(oldsym == newsym, 'ET_REL symbols differ')
            require(oldrel == newrel, 'ET_REL relocations differ')
            run([tool('ld.lld'), '--no-undefined', '--no-relax', '-T', 'layout.ld', 'exact.o', '-o', 'linked.elf'], d)
            linked = ELF(d/'linked.elf')
            actual = section(linked, '.tx_replacement', 0x8a56, 280)
            compare(actual, expected)
            offset = 0x8ad6 - 0x8a56
            require(decode(actual[offset:offset+8], 0x8ad6) == 0x2000b18c, 'RAM address mismatch')
            changed = bytearray(actual); changed[0] ^= 1
            expected_failure(lambda: compare(changed, expected), 'TX bytes differ from pinned original')
            expected_failure(lambda: section(linked, '.tx_replacement', 0x8a58, 280), 'section placement/size')
            expected_failure(lambda: require(decode(actual[offset:offset+8], 0x8ad8) == 0x2000b18c, 'RAM address mismatch'), 'RAM address mismatch')
            results[mode] = {'exact_compile': 'success', 'et_rel_size': len(newbytes), 'et_rel_bytes_equal': True, 'tx_symbols': newsym, 'relocations': newrel, 'linked_size': len(actual), 'linked_matches_original': True, 'linked_sha256': hashlib.sha256(actual).hexdigest(), 'negative_controls': ['changed linked byte', 'wrong section address', 'wrong AUIPC PC']}
    print(json.dumps({'passed': True, 'results': results}, sort_keys=True))

if __name__ == '__main__':
    main()
