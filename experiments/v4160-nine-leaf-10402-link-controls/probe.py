#!/usr/bin/env python3
"""Offline linked controls; never executes the RV32 output."""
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
DEPENDENCY = ROOT / 'experiments/v4160-nine-leaf-10402-link-minimal/probe.py'
DEPENDENCY_SHA = 'fbf54c096445f6d9912fc7302e4be5e0b607e460f48955184de6b6efa034b84a'
TOOLS = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
CASES = {
    'normal': (0x20004000, 0x20004050, '03d501058280'),
    'witness_plus_2': (0x20004000, 0x20004052, '03d521058280'),
    'gp_plus_2': (0x20004002, 0x20004050, '03d5e1048280'),
    'both_plus_2': (0x20004002, 0x20004052, '03d501058280'),
    'shifted_pair': (0x20004100, 0x20004150, '03d501058280'),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_symbols(data, gp, witness):
    # The pinned linked() has already checked the ELF and section table bounds.
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
    sections = [struct.unpack_from('<10I', data, h[6] + i * 40) for i in range(h[12])]
    found = {'__global_pointer$': [], 'tsl9_witness_10402': []}
    for sec in sections:
        if sec[1] != 2:
            continue
        require(sec[9] == 16 and sec[5] % 16 == 0 and sec[6] < len(sections), 'invalid symtab')
        strings = sections[sec[6]]
        require(strings[1] == 3 and strings[4] + strings[5] <= len(data) and sec[4] + sec[5] <= len(data), 'invalid symbol bounds')
        names = data[strings[4]:strings[4] + strings[5]]
        for off in range(sec[4], sec[4] + sec[5], 16):
            n, value, size, info, other, shndx = struct.unpack_from('<IIIBBH', data, off)
            require(n < len(names) and b'\0' in names[n:], 'invalid symbol name')
            name = names[n:].split(b'\0', 1)[0]
            for key in found:
                if name == key.encode('ascii'):
                    found[key].append((value, size, info, other, shndx))
    require(found['__global_pointer$'] == [(gp, 0, 0x10, 0, 0xfff1)], 'GP symbol identity')
    require(found['tsl9_witness_10402'] == [(witness, 0, 0, 2, 0xfff1)], 'witness symbol identity')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--ndk-bin', type=Path, default=TOOLS)
    args = p.parse_args()
    result = {'passed': False, 'controls_passed': False, 'python_optimize': sys.flags.optimize,
              'dependency_sha256': DEPENDENCY_SHA, 'cases': {}, 'commands': [],
              'trust_boundary': 'Tool binaries and filesystem are trusted, not authenticated; subprocess path execution is subject to TOCTOU.',
              'NOT VERIFIED': ['missing witness diagnostic', 'ET_REL and relocations', 'tool provenance', 'full firmware integration', 'runtime behavior']}
    try:
        data = DEPENDENCY.read_bytes()
        require(hashlib.sha256(data).hexdigest() == DEPENDENCY_SHA, 'dependency SHA-256 mismatch')
        dep = {'__file__': str(DEPENDENCY), '__name__': 'pinned_link_minimal'}
        exec(compile(data, str(DEPENDENCY), 'exec'), dep)
        leaf = dep['extract']()
        original = dep['BIN'].read_bytes()
        digest = hashlib.sha256(original).hexdigest()
        require(digest == '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667', 'BIN SHA-256 mismatch')
        require(len(original) == 76800, 'BIN length mismatch')
        reference = original[0x10402 - 0x8000:0x10408 - 0x8000]
        require(reference.hex() == '03d501058280', 'BIN reference mismatch')
        result['bin'] = {'sha256': digest, 'size': len(original), 'offset': hex(0x10402 - 0x8000), 'bytes': reference.hex()}
        suffix = '.exe' if os.name == 'nt' else ''
        clang, ld = (args.ndk_bin / (name + suffix) for name in ('clang', 'ld.lld'))
        def run(cmd, output):
            require(not output.exists(), f'output already exists: {output}')
            argv = list(map(str, cmd))
            result['commands'].append(argv)
            r = subprocess.run(argv, capture_output=True, text=True, timeout=120)
            require(r.returncode == 0 and not r.stdout and not r.stderr,
                    f'{cmd!r}: exit {r.returncode}, stdout={r.stdout!r}, stderr={r.stderr!r}')
            require(output.is_file(), f'command did not create output: {output}')
        with tempfile.TemporaryDirectory(prefix='link-controls-') as tmp:
            d = Path(tmp)
            source = d / 'leaf.c'
            source.write_bytes(leaf)
            for lang, std in [('c', 'c11'), ('c++', 'c++17')]:
                obj = d / (std + '.o')
                run([clang, '--target=riscv32-unknown-elf', '-x', lang, '-std='+std,
                     '-march=rv32imac_zicsr', '-mabi=ilp32', '-ffreestanding', '-fno-stack-protector',
                     '-Oz', '-fno-pic', '-msmall-data-limit=8', '-c', source, '-o', obj], obj)
                for name, (gp, witness, expected) in CASES.items():
                    script, elf = d / (std + '-' + name + '.ld'), d / (std + '-' + name + '.elf')
                    script.write_text(f'__global_pointer$ = 0x{gp:x};\ntsl9_witness_10402 = 0x{witness:x};\n'
                        'PHDRS { leaf PT_LOAD FLAGS(5); }\nSECTIONS { .text.tsl9_state_leaf_entry_10402 0x10402 : '
                        '{ *(.text.tsl9_state_leaf_entry_10402) } :leaf }\n', encoding='ascii')
                    run([ld, '--relax', '--relax-gp', '-e', 'tsl9_state_leaf_entry_10402', '-T', script, '-o', elf, obj], elf)
                    payload = elf.read_bytes()
                    if witness - gp == 0x50:
                        require(bytes.fromhex(expected) == reference, 'equal-offset expected bytes differ from BIN')
                    evidence = dep['linked'](payload, reference if witness - gp == 0x50 else bytes.fromhex(expected))
                    check_symbols(payload, gp, witness)
                    evidence.update({'gp': hex(gp), 'witness': hex(witness), 'expected_bytes': expected})
                    result['cases'][std + '/' + name] = evidence
        result['controls_passed'] = True
        result['reason'] = 'Five controls per language passed; overall integration and runtime are not verified.'
    except (OSError, ValueError, SyntaxError, TypeError, struct.error, subprocess.TimeoutExpired) as exc:
        result['reason'] = 'Experiment failed: ' + str(exc)
    print(json.dumps(result, indent=2))
    return 1


if __name__ == '__main__':
    sys.exit(main())
