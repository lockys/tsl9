#!/usr/bin/env python3
"""Offline, isolated link of the actual symbolic TX and conditional storage sources."""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import runpy
import struct
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TX = ROOT / 'experiments/v4160-tx-symbolic-profile-next/tx.c'
RAM = ROOT / 'src/native/tx_candidate/conditional_storage.c'
PROFILE = ROOT / 'src/native/tx_candidate/verify.py'
PARSER = ROOT / 'src/native/tx_candidate/postpass/elf32.py'
NAME = '__tsl9v4160_data_2000b18c'
IMAGE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
IMAGE_SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'


def verified_image(data):
    require(len(data) == 76800 and hashlib.sha256(data).hexdigest() == IMAGE_SHA,
            'reference identity mismatch')
    return data


def expect_rejection(fn, message):
    try:
        fn()
    except ValueError as exc:
        require(str(exc) == message, 'unexpected rejection: ' + str(exc))
    else:
        raise ValueError('negative control accepted: ' + message)


def compare_tx(actual, image):
    require(actual == image[0x8a56 - 0x8000:0x8a56 - 0x8000 + 280], 'TX differs from verified BIN')


def require(value, message):
    if not value:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def symbol(elf, name, section, address):
    found = [s for s in elf.symbols if s['name'] == name]
    require(len(found) == 1, 'symbol count: ' + name)
    s = found[0]
    require((s['index'], s['size'], s['info'], s['other'], s['value']) ==
            (section['index'], 2124, 0x11, 0, address), 'RAM symbol definition mismatch')


def layout(address):
    return '''PHDRS { diagnostic PT_NULL; }
SECTIONS {
 .tx 0x8a56 : SUBALIGN(1) { KEEP(*(.text.tx)) } :NONE
 .ram %s (NOLOAD) : { KEEP(*(.bss.tsl9_tx_storage)) } :NONE
 ASSERT(ADDR(.tx) == 0x8a56 && SIZEOF(.tx) == 280, "TX placement/size")
 ASSERT(ADDR(.ram) == 0x2000b18c, "RAM placement")
 ASSERT(SIZEOF(.ram) == 2124, "RAM size")
 ASSERT(__tsl9v4160_data_2000b18c == ADDR(.ram), "RAM symbol placement")
}
''' % hex(address)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tool-dir', type=Path, required=True)
    args = ap.parse_args()
    def tool(name):
        base = args.tool_dir / name
        path = base.with_suffix('.exe') if base.with_suffix('.exe').is_file() else base
        require(path.is_file(), 'missing tool: ' + str(path))
        return str(path.resolve())
    def run(cmd, cwd, failure=None):
        p = subprocess.run([str(x) for x in cmd], cwd=cwd, capture_output=True, text=True)
        if failure is None:
            require(p.returncode == 0, 'command failed: ' + str(cmd) + '\n' + p.stderr)
        else:
            require(p.returncode != 0 and failure in p.stderr, 'negative control failed: ' + failure + '\n' + p.stderr)
        return p
    # Refuse a changing input: compile the actual files, never modify or replace them.
    inputs = (TX, RAM, PROFILE, PARSER)
    before = {str(p): digest(p) for p in inputs}
    image = verified_image(IMAGE.read_bytes())
    expect_rejection(lambda: verified_image(image[:-1]), 'reference identity mismatch')
    changed_image = bytearray(image)
    changed_image[0] ^= 1
    expect_rejection(lambda: verified_image(changed_image), 'reference identity mismatch')
    tree = ast.parse(PROFILE.read_text(encoding='utf-8'))
    assignments = {n.targets[0].id: n.value for n in tree.body if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)}
    env = {'__builtins__': {}, 'range': range, 'str': str}
    env['allowed'] = eval(compile(ast.Expression(assignments['allowed']), '<profile>', 'eval'), env)
    common = eval(compile(ast.Expression(assignments['common']), '<profile>', 'eval'), env)
    ELF = runpy.run_path(str(PARSER))['ELF']
    results = {}
    with tempfile.TemporaryDirectory(prefix='work-', dir=HERE) as tmp:
        d = Path(tmp)
        os.environ.update(TEMP=str(d), TMP=str(d), TMPDIR=str(d))
        (d / 'layout.ld').write_text(layout(0x2000b18c), encoding='ascii')
        (d / 'misplaced.ld').write_text(layout(0x2000b190), encoding='ascii')
        (d / 'wrong.c').write_text('unsigned char wrong_provider[2124] __attribute__((used,aligned(4),section(".bss.tsl9_tx_storage")));\n', encoding='ascii')
        (d / 'small.c').write_text('unsigned char ' + NAME + '[2120] __attribute__((used,aligned(4),section(".bss.tsl9_tx_storage")));\n', encoding='ascii')
        for mode, language, standard in [('c11', 'c', 'c11'), ('c++17', 'c++', 'c++17')]:
            flags = [*common, '-x', language, '-std=' + standard] + (['-fno-exceptions'] if language == 'c++' else [])
            def compile_source(src, out):
                run([tool('clang'), *flags, '-c', src, '-o', out], d)
            compile_source(TX, 'tx.o')
            compile_source(RAM, 'ram.o')
            tx, ram = ELF(d / 'tx.o'), ELF(d / 'ram.o')
            rel = [(r['owner'], r['offset'], r['type'], r['symbol']['name'], r['addend']) for r in tx.relocations]
            require(rel == [('.text.tx', 128, 23, NAME, 0), ('.text.tx', 132, 24, '.Lpcrel_tx_ram', 0)], 'TX relocations')
            require(tx.relocations[0]['symbol']['index'] == 0 and tx.relocations[1]['symbol']['index'] == tx.byname['.text.tx']['index'] and tx.relocations[1]['symbol']['value'] == 128, 'TX relocation symbols')
            rs = ram.byname['.bss.tsl9_tx_storage']
            require(rs['type'] == 8 and rs['size'] == 2124 and rs['alignment'] == 4, 'RAM object section')
            symbol(ram, NAME, rs, 0)
            base = [tool('ld.lld'), '--no-undefined', '--no-relax', '-T']
            def link(script, objects, output, failure=None):
                return run([*base, script, *objects, '-o', output], d, failure)
            link('layout.ld', ['tx.o'], 'missing.elf', 'undefined symbol: ' + NAME)
            compile_source(d / 'wrong.c', 'wrong.o')
            link('layout.ld', ['tx.o', 'wrong.o'], 'wrong.elf', 'undefined symbol: ' + NAME)
            compile_source(d / 'small.c', 'small.o')
            link('layout.ld', ['tx.o', 'small.o'], 'small.elf', 'RAM size')
            link('misplaced.ld', ['tx.o', 'ram.o'], 'misplaced.elf', 'RAM placement')
            link('layout.ld', ['tx.o', 'ram.o', 'ram.o'], 'duplicate.elf', 'duplicate symbol: ' + NAME)
            link('layout.ld', ['tx.o', 'ram.o'], 'linked.elf')
            elf = ELF(d / 'linked.elf')
            text, data = elf.byname['.tx'], elf.byname['.ram']
            require(elf.kind == 2 and text['address'] == 0x8a56 and text['size'] == 280 and text['type'] == 1, 'linked TX section')
            tx_bytes = elf.data(text)
            compare_tx(tx_bytes, image)
            mutated_tx = bytearray(tx_bytes)
            mutated_tx[0] ^= 1
            expect_rejection(lambda: compare_tx(mutated_tx, image), 'TX differs from verified BIN')
            require((data['address'], data['size'], data['type']) == (0x2000b18c, 2124, 8) and data['flags'] & 3 == 3, 'linked RAM NOBITS section')
            symbol(elf, NAME, data, 0x2000b18c)
            phoff = struct.unpack_from('<I', elf.raw, 28)[0]
            phsize, phcount = struct.unpack_from('<HH', elf.raw, 42)
            require(all(struct.unpack_from('<I', elf.raw, phoff + i * phsize)[0] != 1 for i in range(phcount)), 'PT_LOAD found')
            results[mode] = {'tx_bytes': 280, 'tx_sha256': hashlib.sha256(tx_bytes).hexdigest(), 'ram_address': '0x2000b18c', 'ram_nobits_bytes': 2124, 'ram_symbol': 'global object, defined in .ram', 'pt_load': 0, 'linker_negative_controls': ['missing', 'wrong name', 'wrong size', 'misplaced', 'duplicate']}
    require(before == {str(p): digest(p) for p in inputs}, 'input changed during verification; discard result')
    print(json.dumps({'passed': True, 'inputs_sha256': before, 'results': results, 'physical_ownership': False, 'integration': False, 'firmware_read': True, 'image_sha256': IMAGE_SHA, 'image_negative_controls': ['truncated', 'mutated'], 'tx_negative_control': 'mutated byte'}, sort_keys=True))


if __name__ == '__main__':
    main()
