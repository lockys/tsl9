#!/usr/bin/env python3
"""Offline object-only diagnostic. Never reports firmware equivalence."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import types

ROOT = Path(__file__).resolve().parents[2]
INPUTS = {
    'experiments/v4160-cf96-prefix-host/model.c': 'ced4a85362f48b70793ce7de36accfcd5a93b0676d677df1e5a3bc2a6557ffcb',
    'experiments/v4160-cf96-prefix-host/model.h': '213f71b56fb26d5488f3641bb50592223a2f3099cd2b7d0aa51cf951f392f8f8',
    'src/source-build-manifest.json': '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739',
    'experiments/v4160-bf13-backed-release/elf.py': '6d42c704af3a9553aa6a632b8a6923c62c861315ee54cdcb894c7949a90c7818',
    'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin': '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
}
CLANG_HASH = '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6'
DEFAULT_TOOLS = r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin'
INPUT_LIMIT = 2 * 1024 * 1024
OBJECT_LIMIT = 1024 * 1024


def bounded_read(path, limit):
    with path.open('rb') as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError('file exceeds byte limit: ' + str(path))
    return data


def checked(path, expected):
    data = bounded_read(path, INPUT_LIMIT)
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError('SHA-256 mismatch: ' + str(path))
    return data


def checked_file_hash(path, expected):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    if digest.hexdigest() != expected:
        raise ValueError('SHA-256 mismatch: ' + str(path))


def validate_function_metadata(sym, sec):
    # SHT_PROGBITS, SHF_ALLOC and SHF_EXECINSTR are all required.
    if (sym['section'] != sec['index'] or sym['info'] != 0x12
            or sec['type'] != 1 or sec['flags'] & 6 != 6
            or sec['flags'] & 0x800):
        raise ValueError('unexpected function metadata')


def main():
    report = {'status': 'INCOMPLETE_FAIL_CLOSED', 'passed': False, 'commands': []}
    try:
        inputs = {name: checked(ROOT / name, digest) for name, digest in INPUTS.items()}
        image = inputs[next(k for k in INPUTS if k.endswith('.bin'))]
        if len(image) != 76800:
            raise ValueError('reference length mismatch')
        reference = image[0xcf96 - 0x8000:0xcfc8 - 0x8000]
        if len(reference) != 50:
            raise ValueError('reference window length mismatch')
        tools = os.environ.get('TSL9_NDK_BIN', DEFAULT_TOOLS)
        if not tools:
            raise ValueError('TSL9_NDK_BIN must not be empty')
        clang = Path(tools).resolve() / 'clang.exe'
        checked_file_hash(clang, CLANG_HASH)
        manifest = json.loads(inputs['src/source-build-manifest.json'])
        flags = manifest['code_profiles']['queue-consumer-a0-a5']['c']
        if not isinstance(flags, list) or not all(isinstance(x, str) for x in flags):
            raise ValueError('invalid profile')
        reader = types.ModuleType('bounded_elf')
        exec(compile(inputs['experiments/v4160-bf13-backed-release/elf.py'], 'pinned elf.py', 'exec'), reader.__dict__)
        with tempfile.TemporaryDirectory(prefix='tsl9-cf96-codegen-') as temp:
            d = Path(temp)
            for name in ('model.c', 'model.h'):
                (d / name).write_bytes(inputs['experiments/v4160-cf96-prefix-host/' + name])
            obj = d / 'model.o'
            cmd = [str(clang), '--no-default-config', *flags, '-c', str(d / 'model.c'), '-o', str(obj)]
            report['commands'].append(cmd)
            # Do not inherit include search paths or compiler option variables.
            env = {key: os.environ[key] for key in ('SystemRoot', 'TEMP', 'TMP') if key in os.environ}
            env['PATH'] = str(clang.parent)
            proc = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8',
                                  errors='replace', timeout=60, env=env)
            report['compiler_exit'] = proc.returncode
            report['compiler_stdout'] = proc.stdout
            report['compiler_stderr'] = proc.stderr
            if proc.returncode:
                raise ValueError('compiler failed')
            elf = reader.ELF(bounded_read(obj, OBJECT_LIMIT))
            if elf.header[0] != 1:
                raise ValueError('expected ET_REL')
            symbols = [s for s in elf.symbols if s['name'] == 'cf96_prefix']
            if len(symbols) != 1:
                raise ValueError('missing or ambiguous function')
            sym = symbols[0]
            sec = elf.section('.text.cf96_prefix')
            validate_function_metadata(sym, sec)
            code = elf.data(sec)
            if sym['size'] == 0 or sym['value'] > len(code) or sym['size'] > len(code) - sym['value']:
                raise ValueError('invalid function bounds')
            code = code[sym['value']:sym['value'] + sym['size']]
            relocs = [{'offset': r['offset'], 'type': r['type'], 'symbol': elf.symbols[r['symbol']]['name'], 'addend': r['addend']} for r in elf.relocations if r['section'] == sec['index']]
            if relocs:
                raise ValueError('relocations targeting function section are unsupported')
            report.update({'reference_address': '[0xcf96,0xcfc8)', 'reference_hex': reference.hex(),
                           'symbol': sym, 'object_function_hex': code.hex(), 'object_function_length': len(code),
                           'object_section_relocations': relocs,
                           'equivalence_comparison': 'unavailable: placement and ABI differ',
                           'checks_completed': True,
                           'note': 'ET_REL bytes are unlinked and relocation-sensitive; abstract struct-return ABI differs from the target prefix. This is not an in-place or semantic equivalence proof.'})
    except (OSError, ValueError, KeyError, IndexError, TypeError, subprocess.SubprocessError) as exc:
        report['error'] = str(exc)
        report['checks_completed'] = False
    print(json.dumps(report, indent=2))
    return 2


if __name__ == '__main__':
    sys.exit(main())
