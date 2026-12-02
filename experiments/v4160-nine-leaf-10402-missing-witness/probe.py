#!/usr/bin/env python3
"""Bounded offline LLD diagnostic; never executes target code."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
TOOLS = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def load(relative, digest):
    path = ROOT / relative
    data = path.read_bytes()
    require(hashlib.sha256(data).hexdigest() == digest, 'proof pin mismatch: ' + relative)
    namespace = {'__file__': str(path), '__name__': 'pinned_proof'}
    exec(compile(data, str(path), 'exec'), namespace)
    return namespace


def check_diagnostic(code, stdout, stderr, obj):
    # Replace only the exact absolute object path, not general text or line content.
    require(obj.is_absolute(), 'object path not absolute')
    normalized = stderr.replace(str(obj), '<OBJECT>')
    expected = ('ld.lld: error: undefined hidden symbol: tsl9_witness_10402\n'
                '>>> referenced by leaf.c\n'
                '>>>               <OBJECT>:(tsl9_state_leaf_entry_10402)\n'
                '>>> referenced by leaf.c\n'
                '>>>               <OBJECT>:(tsl9_state_leaf_entry_10402)\n')
    require(code == 1 and stdout == '' and normalized == expected,
            f'unexpected diagnostic: exit={code}, stdout={stdout!r}, stderr={normalized!r}')
    return normalized


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--ndk-bin', type=Path, default=TOOLS)
    args = parser.parse_args()
    result = {'passed': False, 'missing_witness_passed': False, 'python_optimize': sys.flags.optimize,
              'cases': {}, 'commands': [],
              'trust_boundary': 'Pinned Python proofs run in-process and are trusted; tools, filesystem and same-privilege actors are trusted, not authenticated; TOCTOU remains.',
              'not_verified': ['full integration', 'runtime', 'hardware', 'tool provenance']}
    try:
        et = load('experiments/v4160-nine-leaf-10402-etrel-proof/probe.py', '3a0db6c7d9aaa7e853698e405d7350f38afb6ee8fd6158aea4ede27270b6d555')
        minimal = load('experiments/v4160-nine-leaf-10402-link-minimal/probe.py', 'fbf54c096445f6d9912fc7302e4be5e0b607e460f48955184de6b6efa034b84a')
        controls = load('experiments/v4160-nine-leaf-10402-link-controls/probe.py', '6700b036494eca9eb4b9542e8200d5a12b699b8d844ba02539304ff508845b06')
        _, leaf = et['extract']()
        original = minimal['BIN'].read_bytes()
        require(len(original) == 76800 and hashlib.sha256(original).hexdigest() == '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667', 'BIN pin mismatch')
        reference = original[0x8402:0x8408]
        require(reference.hex() == '03d501058280', 'reference mismatch')
        suffix = '.exe' if os.name == 'nt' else ''
        clang, ld = (args.ndk_bin / (name + suffix) for name in ('clang', 'ld.lld'))
        def run(cmd):
            argv = list(map(str, cmd)); result['commands'].append(argv)
            return subprocess.run(argv, capture_output=True, text=True, timeout=120)
        def success(r):
            require(r.returncode == 0 and not r.stdout and not r.stderr, f'command failed: {r.returncode}, {r.stdout!r}, {r.stderr!r}')
        with tempfile.TemporaryDirectory(prefix='missing-witness-') as tmp:
            d = Path(tmp).resolve(); source = d / 'leaf.c'; source.write_bytes(leaf)
            require(source.read_bytes() == leaf, 'source mismatch')
            for lang, std in [('c', 'c11'), ('c++', 'c++17')]:
                obj = d / (std + '.o')
                success(run([clang, '--target=riscv32-unknown-elf', '-x', lang, '-std='+std, '-march=rv32imac_zicsr', '-mabi=ilp32', '-ffreestanding', '-fno-stack-protector', '-Oz', '-fno-pic', '-msmall-data-limit=8', '-c', source, '-o', obj]))
                object_evidence = et['audit'](obj.read_bytes())
                layout = 'PHDRS { leaf PT_LOAD FLAGS(5); }\nSECTIONS { .text.tsl9_state_leaf_entry_10402 0x10402 : { *(.text.tsl9_state_leaf_entry_10402) } :leaf }\n'
                positive, negative = d / (std+'-positive.ld'), d / (std+'-negative.ld')
                positive.write_text('__global_pointer$ = 0x20004000;\ntsl9_witness_10402 = 0x20004050;\n'+layout, encoding='ascii')
                negative.write_text('__global_pointer$ = 0x20004000;\n'+layout, encoding='ascii')
                elf = d / (std+'.elf')
                base = [ld, '--no-undefined', '--relax', '--relax-gp', '-e', 'tsl9_state_leaf_entry_10402']
                success(run(base + ['-T', positive, '-o', elf, obj]))
                payload = elf.read_bytes()
                mapping = minimal['linked'](payload, reference)
                controls['check_symbols'](payload, 0x20004000, 0x20004050)
                badelf = d / (std+'-missing.elf')
                r = run(base + ['--no-check-sections', '-T', negative, '-o', badelf, obj])
                diagnostic = check_diagnostic(r.returncode, r.stdout, r.stderr, obj)
                require(not badelf.exists(), 'negative link unexpectedly produced output')
                result['cases'][std] = {'et_rel': object_evidence, 'positive_mapping': mapping, 'diagnostic': diagnostic, 'exit': r.returncode}
        result['missing_witness_passed'] = True
        result['reason'] = 'Both bounded missing-witness diagnostics verified; overall proof incomplete.'
    except (OSError, ValueError, SyntaxError, TypeError, struct.error, subprocess.TimeoutExpired) as exc:
        result['reason'] = 'Experiment failed: ' + str(exc)
    print(json.dumps(result, indent=2))
    return 1


if __name__ == '__main__':
    sys.exit(main())
