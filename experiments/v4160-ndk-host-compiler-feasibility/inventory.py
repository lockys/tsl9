#!/usr/bin/env python3
"""Static, fail-closed inventory. This program never starts a child process."""
import hashlib
import json
from pathlib import Path

NDK = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64')
MSVC = Path(r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Tools\MSVC\14.44.35207')
SDK = Path(r'C:\Program Files (x86)\Windows Kits\10')
# These paths are documented by earlier experiments, not inferred from PATH.
PATHS = {
    'clang': NDK / 'bin/clang.exe',
    'ndk_bin': NDK / 'bin',
    'clang_resources': NDK / 'lib/clang',
    'resource_stdint': NDK / 'lib/clang/18/include/stdint.h',
    'resource_include': NDK / 'lib/clang/18/include',
    'msvc_header': MSVC / 'include/vcruntime.h',
    'msvc_lib': MSVC / 'lib/x64/libcmt.lib',
    'msvc_lib_dir': MSVC / 'lib/x64',
    'sdk_header': SDK / 'Include/10.0.26100.0/ucrt/stdio.h',
    'sdk_lib': SDK / 'Lib/10.0.26100.0/ucrt/x64/ucrt.lib',
    'sdk_lib_dir': SDK / 'Lib/10.0.26100.0',
}
PINS = {'clang': '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6',
        'resource_stdint': '7ce5540d5fb6e8da9760928e76cbdd5ebef329d701ad598d30d8e6f9d5d78b34',
        'msvc_header': 'a2fe9117dc2640e243f91fa94e1d05fc35083218c2a67a446db9e34cece779b5',
        'msvc_lib': '8fe40dd342b90b35d62b8f5d55b4e92df7785c122976618365cfe3b014cc857a',
        'sdk_header': '06cbab3a501306fdd9176a00a83e5bb92ea4d7863cfd666355743527cf99edc6',
        'sdk_lib': '7ef4eac926bf597d2f243f16cdfed7e0db22cb3ca34a1d7e088a84c994a03d66'}

def snapshot(paths=PATHS):
    result = {}
    for name, path in paths.items():
        item = {'path': str(path), 'exists': path.exists()}
        try:
            if path.is_file():
                item['sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
                if name in PINS:
                    item['matches_prior_observation'] = item['sha256'] == PINS[name]
            elif path.is_dir():
                item['entries'] = sorted(p.name for p in path.iterdir())
        except OSError as exc:
            item['error'] = str(exc)
        result[name] = item
    return result

def report(paths=PATHS):
    return {'passed': False, 'exit_status': 1, 'mode': 'static inventory only',
            'subprocesses_started': 0, 'compile_link_execute': False,
            'closure': False, 'external_trust_root': False,
            'reason': 'Full clang resource tree, driver/linker behavior, Windows library and transitive dependency closure and tool authenticity are not established; no execution authorized.',
            'environment': 'No child environment constructed or inherited; no subprocesses.',
            'observations': snapshot(paths)}

def main():
    print(json.dumps(report(), indent=2, ensure_ascii=False))
    return 1

if __name__ == '__main__':
    raise SystemExit(main())
