#!/usr/bin/env python3
"""Measure the original TX alternate's compiler dependencies; never build an image."""
import argparse
import hashlib
import json
import runpy
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / 'experiments/tsl9-tx-whole-inline/tx.c'
parse_depfile = runpy.run_path(str(ROOT / 'scripts/scan-native-dependencies.py'))['parse_depfile']


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def measure(clang):
    clang = clang.resolve(strict=True)
    tool_before = sha(clang)
    version = subprocess.check_output([str(clang), '--version'], text=True).strip()
    resource = Path(subprocess.check_output([str(clang), '-print-resource-dir'], text=True).strip()).resolve(strict=True)
    sysroot = (clang.parent.parent / 'sysroot').resolve(strict=True)
    results = {}
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for mode, lang, standard in [('c', 'c', 'c11'), ('cpp', 'c++', 'c++17')]:
            dep, obj = tmp / 'unit.d', tmp / 'unit.o'
            flags = ['--target=riscv32-unknown-elf', '-march=rv32imac_zicsr', '-mabi=ilp32', '-mno-relax', '-ffreestanding', '-x', lang, '-std=' + standard]
            cmd = [str(clang), *flags, '-MD', '-MF', str(dep), '-MT', 'unit.o', '-c', str(SOURCE), '-o', str(obj)]
            subprocess.run(cmd, check=True, capture_output=True)
            paths = [Path(p).resolve(strict=True) for p in parse_depfile(dep.read_text(encoding='utf-8'))]
            if SOURCE.resolve() not in paths or len(paths) != len(set(paths)):
                raise ValueError('missing primary source or duplicate dependency')
            entries = []
            for path in paths:
                if path.is_relative_to(ROOT):
                    origin = 'project'
                elif path.is_relative_to(resource):
                    origin = 'compiler-resource'
                elif path.is_relative_to(sysroot):
                    origin = 'ndk-sysroot'
                else:
                    raise ValueError('dependency outside permitted roots: ' + str(path))
                entries.append({'path': str(path), 'origin': origin, 'sha256': sha(path)})
            results[mode] = {'flags': flags, 'dependencies': sorted(entries, key=lambda x: x['path'])}
    for result in results.values():
        for entry in result['dependencies']:
            if sha(Path(entry['path'])) != entry['sha256']:
                raise ValueError('dependency changed during measurement: ' + entry['path'])
    if sha(clang) != tool_before:
        raise ValueError('compiler changed during measurement')
    return {'schema': 'original-tx-dependencies-v1', 'scope': 'TX alternate TU only; not whole APP source proof',
            'compiler': {'path': str(clang), 'sha256': tool_before, 'version': version},
            'resource_dir': str(resource), 'ndk_sysroot': str(sysroot), 'sysroot_injected': False,
            'modes': results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool-dir', type=Path, required=True)
    parser.add_argument('--compare', type=Path, help='previous JSON measurement; reject any difference')
    args = parser.parse_args()
    clang = args.tool_dir / ('clang.exe' if (args.tool_dir / 'clang.exe').is_file() else 'clang')
    receipt = measure(clang)
    if args.compare and json.loads(args.compare.read_text(encoding='utf-8')) != receipt:
        raise ValueError('dependency measurement differs from pin (including same-version changes)')
    print(json.dumps(receipt, indent=2, ensure_ascii=True))


if __name__ == '__main__':
    main()
