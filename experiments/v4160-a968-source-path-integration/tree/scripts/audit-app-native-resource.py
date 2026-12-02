#!/usr/bin/env python3
"""Measure one APP native TU's actual C/C++ compiler dependencies, offline."""
import argparse
import hashlib
import json
import runpy
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = 'src/native/clock/clock_original.c'
parse_depfile = runpy.run_path(str(ROOT / 'scripts/scan-native-dependencies.py'))['parse_depfile']


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_pin(pin):
    for item in [pin['compiler'], *[d for mode in pin['modes'].values() for d in mode['dependencies']]]:
        try:
            actual = sha(Path(item['path']))
        except OSError as exc:
            raise ValueError('pinned input missing: ' + item['path']) from exc
        if actual != item['sha256']:
            raise ValueError('pinned input changed: ' + item['path'])


def measure(clang):
    clang = clang.resolve(strict=True)
    compiler_hash = sha(clang)
    version = subprocess.check_output([str(clang), '--version'], text=True).strip()
    resource = Path(subprocess.check_output([str(clang), '-print-resource-dir'], text=True).strip()).resolve(strict=True)
    sysroot = (clang.parent.parent / 'sysroot').resolve(strict=True)
    manifest_path = ROOT / 'src/source-build-manifest.json'
    manifest_hash = sha(manifest_path)
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    unit = next(u for u in manifest['native_units'] if u['curated_unit'] == SOURCE)
    source = (ROOT / SOURCE).resolve(strict=True)
    modes = {}
    with tempfile.TemporaryDirectory() as tmp:
        for mode in ('c', 'cpp'):
            flags = manifest['code_profiles'][unit['profile']][mode]
            dep, obj = Path(tmp) / 'unit.d', Path(tmp) / 'unit.o'
            subprocess.run([str(clang), *flags, '-MD', '-MF', str(dep), '-MT', 'unit.o', '-c', str(source), '-o', str(obj)], check=True, capture_output=True)
            paths = [Path(p).resolve(strict=True) for p in parse_depfile(dep.read_text(encoding='utf-8'))]
            if source not in paths or len(paths) != len(set(paths)):
                raise ValueError('missing source or duplicate dependency')
            entries = []
            for path in paths:
                if path.is_relative_to(resource):
                    origin = 'compiler-resource'
                elif path.is_relative_to(sysroot):
                    origin = 'ndk-sysroot'
                elif path.is_relative_to(ROOT / 'src/native'):
                    origin = 'native'
                else:
                    raise ValueError('dependency outside permitted roots: ' + str(path))
                entries.append({'path': str(path), 'origin': origin, 'sha256': sha(path)})
            if not any(e['origin'] in ('compiler-resource', 'ndk-sysroot') for e in entries):
                raise ValueError('TU did not consume a compiler/NDK header in ' + mode)
            modes[mode] = {'flags': flags, 'dependencies': sorted(entries, key=lambda e: e['path'])}
    result = {'schema': 'app-native-resource-v1', 'source': SOURCE,
              'scope': 'one native APP TU, not whole APP or linked image',
              'compiler': {'path': str(clang), 'sha256': compiler_hash, 'version': version},
              'manifest': {'path': str(manifest_path), 'sha256': manifest_hash},
              'resource_dir': str(resource), 'sysroot': str(sysroot), 'sysroot_injected': False, 'modes': modes}
    check_pin(result)
    if sha(manifest_path) != manifest_hash:
        raise ValueError('manifest changed during measurement')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool-dir', type=Path, required=True)
    parser.add_argument('--compare', type=Path)
    args = parser.parse_args()
    clang = args.tool_dir / ('clang.exe' if (args.tool_dir / 'clang.exe').is_file() else 'clang')
    pin = json.loads(args.compare.read_text(encoding='utf-8')) if args.compare else None
    if pin:
        check_pin(pin)
        if sha(Path(pin['manifest']['path'])) != pin['manifest']['sha256']:
            raise ValueError('manifest pin changed')
    result = measure(clang)
    if pin and result != pin:
        raise ValueError('measurement differs from pin')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
