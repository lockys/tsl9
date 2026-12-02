#!/usr/bin/env python3
"""Compile an isolated AB72 C candidate; not firmware or device validation."""
import hashlib
import importlib.util
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OTHER = HERE.parent / 'v4160-8202-offline-leaf'
sys.path.insert(0, str(OTHER))
import verify
spec = importlib.util.spec_from_file_location('v8202_compiler', OTHER / 'verify_compiled.py')
helper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helper)
PC, TARGET = 0xab72, 0x2000bee7
EXPECTED = bytes.fromhex('17150020034555378280')
SECTION = '.text.tsl9_ab72'
IMAGE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
TOOL = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
PINS = {'clang.exe': '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6',
        'ld.lld.exe': 'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f'}


def experiment():
    require = verify.require
    image = IMAGE.read_bytes()
    require(hashlib.sha256(image).hexdigest() == verify.IMAGE_SHA256, 'firmware SHA-256')
    original = image[PC-verify.IMAGE_BASE:PC-verify.IMAGE_BASE+len(EXPECTED)]
    require(original == EXPECTED, 'original bytes')
    old_pc = verify.PC
    try:
        verify.PC = PC
        require(verify.decode(original) == TARGET, 'decoded target')
    finally:
        verify.PC = old_pc
    for name, digest in PINS.items():
        require(hashlib.sha256((TOOL/name).read_bytes()).hexdigest() == digest, 'tool identity: ' + name)
    source = (HERE/'candidate.c').read_text(encoding='utf-8')
    variants = {'original': source,
                'signed': source.replace('unsigned char tsl9_ab72_data', 'signed char tsl9_ab72_data'),
                'increment': source.replace('return tsl9_ab72_data;', 'return tsl9_ab72_data + 1;'),
                'constant': source.replace('return tsl9_ab72_data;', 'return 0;')}
    require(len(set(variants.values())) == 4, 'mutation anchors')
    results = {}
    with tempfile.TemporaryDirectory(prefix='tsl9-ab72-') as tmp:
        root = Path(tmp)
        for lang, std in [('c','c11'), ('c++','c++17')]:
            rows = {}
            for name, content in variants.items():
                src, obj, elf, script = (root/'unit.c',root/'unit.o',root/'unit.elf',root/'layout.ld')
                src.write_text(content, encoding='utf-8')
                helper.run([TOOL/'clang.exe', '--target=riscv32-unknown-elf', '-march=rv32imac_zicsr',
                            '-mabi=ilp32', '-Oz', '-fpic', '-mno-relax', '-ffreestanding', '-fno-builtin',
                            '-x',lang,'-std='+std,'-c',src,'-o',obj])
                for label,address in ([('correct',TARGET),('wrong-address',TARGET+1)]
                                      if name == 'original' else [('correct',TARGET)]):
                    script.write_text(f'tsl9_ab72_data = {address:#x};\nSECTIONS {{ {SECTION} {PC:#x} : {{ *({SECTION}) }} }}\n',encoding='ascii')
                    helper.run([TOOL/'ld.lld.exe','--no-relax','-T',script,obj,'-o',elf])
                    old_pc = verify.PC
                    try:
                        verify.PC = PC
                        leaf = helper.executable_section(elf.read_bytes())
                    finally:
                        verify.PC = old_pc
                    match = leaf == original
                    require(match == (name == 'original' and label == 'correct'),lang+' '+name+' '+label)
                    rows[name+'-'+label] = {'bytes':leaf.hex(),'matches':match}
            results[lang] = rows
    for name,digest in PINS.items():
        require(hashlib.sha256((TOOL/name).read_bytes()).hexdigest() == digest, 'tool changed: ' + name)
    require(hashlib.sha256(IMAGE.read_bytes()).hexdigest() == verify.IMAGE_SHA256, 'image changed')
    return {'isolated_checks_passed':True,'passed':False,'pc':hex(PC),'target':hex(TARGET),
            'cases':results,'limitations':['numeric witness, no runtime RAM proof',
            'isolated section only; no original owner or caller integration',
            'compiler dependencies not fully pinned', 'not flashable or device tested']}


if __name__ == '__main__':
    import json
    try:
        print(json.dumps(experiment(),indent=2))
    except (OSError,ValueError) as error:
        print(json.dumps({'passed':False,'error':str(error)}))
    raise SystemExit(1)
