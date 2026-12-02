#!/usr/bin/env python3
"""Offline ELF32 mapping-marker experiment, not a linker implementation model."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TOOL = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
PINS = {'clang.exe': '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6', 'ld.lld.exe': 'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f'}
DECODER = ROOT / 'experiments/v4160-d472-mapping-symbol-diagnostic-local/diagnostic.py'
DECODER_SHA256 = '5447103ed4e5ba9fb3f9236d8c33561918980d8f661ab550d78179815c88157d'
FLAGS = ['--target=riscv32-unknown-elf', '-march=rv32imac', '-mabi=ilp32', '-ffreestanding', '-fno-common']
# A genuine instruction/data transition, plus ordinary compiler-produced metadata.
BASE = 'int base(void) { return 7; }\n'
TINY = '__attribute__((used,section(".tiny"))) const unsigned char tiny[] = {42};\n'
MIXED = '__asm__(".pushsection .text.mixed,\\\"ax\\\",@progbits\\nnop\\n.byte 42\\nnop\\n.popsection");\n'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def decoder():
    if sha(DECODER) != DECODER_SHA256:
        raise ValueError('decoder hash mismatch')
    spec = importlib.util.spec_from_file_location('mapping_diagnostic', DECODER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.independent


def inspect(path):
    raw = path.read_bytes()
    sections, symbols, rels = decoder()(raw)
    def row(s):
        idx = s['section']
        return dict(s, binding=s['info'] >> 4, type=s['info'] & 15,
                    owner='ABS' if idx == 0xfff1 else 'UND' if idx == 0 else sections[idx]['name'] if idx < len(sections) else 'SPECIAL',
                    relocation_references=[r for r in rels if r['symbol'] == s['index']])
    # Extract actual section bytes, not inferred ownership or symbol names.
    import struct
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', raw)
    section_bytes = {}
    for s in sections:
        if s['name'] in ('.comment', '.riscv.attributes'):
            header = struct.unpack_from('<10I', raw, h[6] + 40*s['index'])
            section_bytes[s['name']] = {'index': s['index'], 'size': s['size'], 'hex': raw[header[4]:header[4]+header[5]].hex()}
    return {'sha256': sha(path), 'sections': section_bytes,
            'mapping': [row(s) for s in symbols if s['name'] == '$d' or s['name'].startswith(('$d.', '$x.')) or s['name'] == '$x'],
            'abs': [row(s) for s in symbols if s['section'] == 0xfff1]}


def run():
    for name, pin in PINS.items():
        if sha(TOOL / name) != pin:
            raise ValueError('tool hash mismatch: ' + name)
    commands = []
    source_hashes = {}
    def cmd(args):
        commands.append([str(x) for x in args])
        p = subprocess.run(commands[-1], capture_output=True, text=True)
        if p.returncode:
            raise RuntimeError(f'command failed: {commands[-1]}\n{p.stderr}')
    with tempfile.TemporaryDirectory(prefix='run-', dir=HERE) as tmp:
        d = Path(tmp)
        objects = {}
        # Assembly controls omit .comment but retain compiler-generated attributes.
        for label, source, extra in [('base', BASE, []), ('tiny', TINY, []), ('mixed', MIXED, []),
                                      ('base_asm', '.text\nnop\n', ['-x', 'assembler']),
                                      ('tiny_asm', '.section .tiny,"a",@progbits\n.byte 42\n', ['-x', 'assembler']),
                                      ('tiny_rv32i', '.section .tiny,"a",@progbits\n.byte 42\n', ['-march=rv32i', '-x', 'assembler'])]:
            src, obj = d / (label + '.c'), d / (label + '.o')
            src.write_text(source, encoding='ascii')
            source_hashes[label] = sha(src)
            cmd([TOOL / 'clang.exe', *FLAGS, '-x', 'c', *extra, '-c', src, '-o', obj])
            objects[label] = obj
        control_args = [str(x) for x in [TOOL / 'clang.exe', *FLAGS, '-mno-riscv-attribute', '-x', 'c', '-c', d / 'base.c', '-o', d / 'no_attributes.o']]
        control = subprocess.run(control_args, capture_output=True, text=True)
        failed_control = {'args': control_args, 'returncode': control.returncode, 'stdout': control.stdout, 'stderr': control.stderr}
        if control.returncode == 0 or 'unknown argument' not in control.stderr or '-mno-riscv-attribute' not in control.stderr:
            raise ValueError('unexpected attribute-free compiler control result')
        outputs = {}
        for label, inputs in [('one', ['base']), ('two', ['base', 'tiny']), ('reverse', ['tiny', 'base']),
                              ('mixed_one', ['mixed']), ('mixed_two', ['mixed', 'tiny']),
                              ('asm_one', ['base_asm']), ('asm_two', ['base_asm', 'tiny_asm']),
                              ('mixed_attributes', ['base_asm', 'tiny']), ('different_arch', ['base_asm', 'tiny_rv32i'])]:
            out = d / (label + '.o')
            cmd([TOOL / 'ld.lld.exe', '-r', '--no-relax', *[objects[x] for x in inputs], '-o', out])
            outputs[label] = out
        result = {'tools': PINS, 'decoder_sha256': DECODER_SHA256, 'failed_control': failed_control, 'flags': FLAGS, 'source_sha256': source_hashes, 'commands': commands,
                  'inputs': {k: inspect(v) for k, v in objects.items()},
                  'outputs': {k: inspect(v) for k, v in outputs.items()}}
    for name, pin in PINS.items():
        if sha(TOOL / name) != pin:
            raise ValueError('tool changed: ' + name)
    return result


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
