#!/usr/bin/env python3
"""Isolated static link probe; never runs target code or modifies src."""
import argparse
import json
import os
from pathlib import Path
import runpy
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
check = runpy.run_path(str(HERE / 'verify.py'))
p = argparse.ArgumentParser()
p.add_argument('--ndk-bin', type=Path, default=check['TOOLS'])
a = p.parse_args()
suffix = '.exe' if os.name == 'nt' else ''
clang = a.ndk_bin / ('clang' + suffix)
ld = a.ndk_bin / ('ld.lld' + suffix)
manifest = json.loads((ROOT / 'src/source-build-manifest.json').read_text(encoding='utf-8'))
unit = next(x for x in manifest['native_units'] if x['curated_unit'] == 'src/native/receive/state_leaf_reads.c')
profiles = manifest['code_profiles'][unit['profile']]
reference = check['reference'](check['REFERENCE'].read_bytes())
src = (HERE / 'leaf.c').read_text(encoding='utf-8')
if src.count('!= 0') != 1 or src.count('leaf_a968') != 1:
    raise ValueError('source mutation or symbol anchor missing/ambiguous')
# Give both function and variable C linkage, preserving the builder's symbol name.
src = 'extern "C" {\n' + src + '\n}\n'
src = src.replace('leaf_a968', 'tsl9_state_leaf_entry_a968')

def run(args):
    subprocess.run([str(x) for x in args], check=True, capture_output=True)

with tempfile.TemporaryDirectory(prefix='a968-integration-') as tmp:
    d = Path(tmp)
    script = d / 'layout.ld'
    source = d / 'leaf.c'
    obj = d / 'leaf.o'
    elf = d / 'leaf.elf'
    for mode in ('c', 'cpp'):
        text = src if mode == 'cpp' else src.removeprefix('extern "C" {\n').removesuffix('\n}\n')
        for case, pic, address, code in (
            ('production-profile', False, 0x2000bed1, text),
            ('profile-plus-pic', True, 0x2000bed1, text),
            ('wrong-address', True, 0x2001bef1, text),
            ('inverted', True, 0x2000bed1, text.replace('!= 0', '== 0')),
        ):
            source.write_text(code, encoding='utf-8')
            script.write_text('state_byte = %#x; SECTIONS { .text 0xa968 : { *(.text*) } }' % address, encoding='utf-8')
            run([clang, *profiles[mode], *(['-fpic'] if pic else []), '-c', source, '-o', obj])
            run([ld, '--no-relax', '-T', script, '-o', elf, obj])
            got = check['section'](elf.read_bytes())
            equal = got == reference
            print(mode, case, got.hex(), 'equal=', equal)
            if equal != (case == 'profile-plus-pic'):
                raise ValueError('unexpected comparison result: ' + mode + ' ' + case)
