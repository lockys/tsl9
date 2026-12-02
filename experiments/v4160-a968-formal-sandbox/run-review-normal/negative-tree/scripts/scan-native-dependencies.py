#!/usr/bin/env python3
"""Offline partial include closure for the compact source aggregate's native jobs."""
import argparse
import hashlib
import json
import re
import runpy
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def parse_depfile(text):
    text = re.sub(r'\\\r?\n', ' ', text)
    target, sep, tail = text.partition(':')
    if not sep or target != 'unit.o':
        raise ValueError('unexpected dependency target')
    return [re.sub(r'\\([ #:$\\])', r'\1', token)
            for token in re.findall(r'(?:\\[ #:$\\]|[^\s])+', tail)]


def jobs(manifest):
    return ([(u, mode, 'code') for u in manifest['native_units'] for mode in ('c', 'cpp')] +
            [(u, mode, 'data') for u in manifest['native_data_units'] + [manifest['window'], manifest['opaque']] for mode in ('c', 'cpp')])


# These pins bind the copied TX flags, storage profile selection, and builder
# invocation to reviewed scripts. Any change requires reviewing this scan too.
TX_CONTRACT = {
    'src/native/tx_candidate/verify.py': 'db1076e5b209a8ef84543ec188257c110d9a41971c83c0b56bce1f980f3c8d90',
    'src/native/tx_candidate/verify-linked.py': '4dffc9d984e09d50062602b43d56d53d9f1821decb4db641f7b75f2ef5dd5a09',
    'scripts/verify-conditional-tx-storage.py': '90bc4c10a6cd5c15b5727b82e8aa46ec7432463b46fe0fb4e301308667d2a7c8',
    'scripts/source-build-support.py': '50d8e229a2f95128197a9dccd1a04c187ac98a192d911c74e20305d6e1d5fadd',
    'src/source-build-manifest.json': '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739',
}


def check_tx_contract(root):
    for name, expected in TX_CONTRACT.items():
        try:
            digest = hashlib.sha256((root / name).read_bytes()).hexdigest()
        except OSError as exc:
            raise ValueError('TX/storage build contract missing: ' + name) from exc
        if digest != expected:
            raise ValueError('TX/storage build contract changed: ' + name)


def collect(root, clang, sysroot, include_fragments=True, include_tx=True):
    manifest = json.loads((root / 'src/source-build-manifest.json').read_text(encoding='utf-8'))
    if manifest['schema'] != 'tsl9-source-build-v1':
        raise ValueError('unknown manifest')
    resource = Path(subprocess.check_output([str(clang), '-print-resource-dir'], text=True).strip()).resolve()
    if not (sysroot / 'usr/include').is_dir() or not resource.is_dir():
        raise ValueError('missing NDK sysroot or clang resource directory')
    files = {}
    encoding = runpy.run_path(str(ROOT / 'scripts/scan-candidate-source-encodings.py'))
    scan = encoding['scan']
    fragment_paths = []
    if include_fragments:
        # Validates the helper and builder hashes as well as the discovered inputs.
        fragment_paths = [x['path'] for x in encoding['inventory'](root) if x['origin'] == 'builder-fragment']
    work = [(u['name'], mode, u['curated_unit'], manifest['code_profiles' if kind == 'code' else 'data_profiles'][u['profile']][mode])
            for u, mode, kind in jobs(manifest)]
    fragment_flags = ['--target=riscv32-unknown-elf', '-march=rv32imac', '-mabi=ilp32', '-ffreestanding', '-Os']
    work += [(path, mode, path, [*fragment_flags, '-x', 'c' if mode == 'c' else 'c++'])
             for path in fragment_paths for mode in ('c', 'cpp')]
    if include_tx:
        check_tx_contract(root)
        # verify-linked.py invokes tx_candidate/verify.py; conditional storage uses
        # the input-counter-data profile in verify-conditional-tx-storage.py.
        allowed = {1, 2, 5, 6, 7, *range(10, 18), *range(28, 32)}
        common = ['--target=riscv32-unknown-elf', '-march=rv32imac_zicsr', '-mabi=ilp32', '-Oz', '-mllvm', '-enable-machine-outliner=never', '-ffreestanding', '-fno-builtin', '-fno-stack-protector', '-fno-unwind-tables', '-fno-asynchronous-unwind-tables', '-mno-relax', '-ffunction-sections', '-fdata-sections', '-Wall', '-Wextra', '-Werror'] + ['-ffixed-x'+str(i) for i in range(1, 32) if i not in allowed]
        counter = next(u for u in manifest['native_data_units'] if u['name'] == 'input-counter-data')
        for mode in ('c', 'cpp'):
            flags = common + ['-x', 'c' if mode == 'c' else 'c++', '-std=c11' if mode == 'c' else '-std=c++17'] + (['-fno-exceptions'] if mode == 'cpp' else [])
            for part in ('entry', 'valid_body', 'return_leaf'):
                path = 'src/native/tx_candidate/' + part + '.c'
                work.append((path, mode, path, flags))
            path = 'src/native/tx_candidate/conditional_storage.c'
            work.append((path, mode, path, manifest['data_profiles'][counter['profile']][mode]))
    with tempfile.TemporaryDirectory() as tmp:
        dep = Path(tmp) / 'unit.d'
        for name, mode, source_name, flags in work:
            source = root / source_name
            # Same profile as verify-source-aggregate.py; -M runs only its preprocessor.
            cmd = [str(clang), *flags, '-M', '-MF', str(dep), '-MT', 'unit.o', str(source)]
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode:
                raise ValueError(f"{name} {mode}: {result.stderr}")
            for name in parse_depfile(dep.read_text(encoding='utf-8')):
                path = Path(name).resolve()
                if path.is_relative_to(root / 'src/reference'):
                    raise ValueError('reference source entered compilation closure: ' + str(path))
                if path.is_relative_to(root / 'src/native'):
                    key = path.relative_to(root).as_posix()
                    origin = 'native'
                elif path.is_relative_to(resource) or path.is_relative_to(sysroot):
                    continue  # compiler/NDK headers are explicitly outside report coverage
                else:
                    raise ValueError('dependency outside native, resource and sysroot: ' + str(path))
                digest = hashlib.sha256(path.read_bytes()).hexdigest()
                files[key] = {'path': key, 'sha256': digest, 'origin': origin,
                              'matches': scan(path.read_text(encoding='utf-8'))}
    return {'scope': 'compact aggregate' + (', direct OTA fragments' if include_fragments else '') + (', TX candidate and conditional storage' if include_tx else '') + ' preprocessing dependencies; C and C++',
            'excluded': ['reference (rejected if encountered)', 'original TX alternative experiment', 'compiler and NDK headers', 'generated inputs including diagnostic .byte assembly', 'link and postpass inputs', 'untracked builder entry points or environment-dependent flags; contract pins require review on any change'],
            'jobs': len(work), 'fragment_sources': len(fragment_paths), 'ndk_sysroot_not_injected': str(sysroot), 'files': sorted(files.values(), key=lambda x: x['path'])}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tool-dir', type=Path, required=True, help='NDK LLVM prebuilt bin directory')
    args = p.parse_args()
    tool = args.tool_dir.resolve()
    clang = tool / ('clang.exe' if (tool / 'clang.exe').is_file() else 'clang')
    sysroot = tool.parent / 'sysroot'
    print(json.dumps(collect(ROOT.resolve(), clang, sysroot), indent=2))


if __name__ == '__main__':
    main()
