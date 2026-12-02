#!/usr/bin/env python3
"""Bounded offline D472 experiment; target code is never executed."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import struct
import sys
import tempfile
import types

ROOT = Path(__file__).resolve().parents[2]
PRIOR = ROOT / 'experiments/v4160-d472-pic-pure-c-turn7'
MANIFEST = ROOT / 'src/source-build-manifest.json'
FORMAL = ROOT / 'src/native/receive/state_leaf_reads.c'
REFERENCE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
DEFAULT_TOOLS = r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin'
PINS = {
    MANIFEST: '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739',
    FORMAL: '28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487',
    PRIOR / 'leaf.c': 'b88c01e117dce41e28d09b866edd04314a2ab945989acc52766efe16390f7556',
    PRIOR / 'verify.py': '4a44f950b4617dde98c4a64755767cc0ae9ace3be73f9551ecad520d5271a620',
    REFERENCE: '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
}
TOOL_PINS = {'clang.exe': '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6',
             'ld.lld.exe': 'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f'}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def profile(manifest):
    units = [u for u in manifest['native_units'] if u['curated_unit'] == 'src/native/receive/state_leaf_reads.c']
    require(len(units) == 1 and units[0]['name'] == 'state-leaf-reads' and units[0]['profile'] == 'queue-consumer-a0-a5', 'formal unit identity')
    files = [f for f in manifest['files'] if f['destination'] == 'src/native/receive/state_leaf_reads.c']
    require(len(files) == 1 and files[0]['sha256'] == PINS[FORMAL], 'formal file identity')
    return manifest['code_profiles'][units[0]['profile']]


def validate_leaf_symbol(data, section_index, section_size):
    """Require one global function named leaf covering the entire linked section."""
    header = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
    sections = [struct.unpack_from('<10I', data, header[6] + i * header[11])
                for i in range(header[12])]
    tables = [s for s in sections if s[1] == 2]
    require(len(tables) == 1, 'leaf symbol table identity')
    table = tables[0]
    require(table[9] == 16 and table[5] % 16 == 0 and table[6] < len(sections), 'leaf symbol table bounds')
    strings = sections[table[6]]
    require(strings[1] == 3 and strings[4] + strings[5] <= len(data) and table[4] + table[5] <= len(data), 'leaf symbol bounds')
    names = data[strings[4]:strings[4] + strings[5]]
    found = []
    for i in range(table[5] // 16):
        name, value, size, info, other, section = struct.unpack_from('<IIIBBH', data, table[4] + i * 16)
        require(name < len(names) and b'\0' in names[name:], 'leaf symbol name bounds')
        if names[name:].split(b'\0', 1)[0] == b'leaf':
            found.append((value, size, info, other, section))
    require(found == [(0xd472, section_size, 0x12, 0, section_index)], 'leaf symbol identity')


def command(args, cwd, env):
    p = subprocess.run([str(x) for x in args], cwd=cwd, env=env, capture_output=True, text=True, timeout=30)
    if p.returncode:
        raise RuntimeError('command failed (%d): %s\n%s%s' % (p.returncode, args, p.stdout, p.stderr))
    return p.stdout + p.stderr


def main():
    snapshot = {p: p.read_bytes() for p in PINS}
    for p, expected in PINS.items():
        require(sha(snapshot[p]) == expected, 'input digest mismatch: ' + str(p))
    require(len(snapshot[REFERENCE]) == 76800, 'reference length')
    ref = snapshot[REFERENCE][0xd472 - 0x8000:0xd47c - 0x8000]
    require(len(ref) == 10, 'reference bounds')
    flags = profile(json.loads(snapshot[MANIFEST]))
    tool_dir = os.environ.get('TSL9_NDK_BIN', DEFAULT_TOOLS)
    require(bool(tool_dir), 'empty TSL9_NDK_BIN')
    tools = {name: Path(tool_dir).resolve() / name for name in TOOL_PINS}
    for name, path in tools.items():
        require(sha(path.read_bytes()) == TOOL_PINS[name], 'tool digest mismatch: ' + name)
    # Reuse the previous pinned bounded ELF validator for ET_EXEC only.
    prior = types.ModuleType('prior_validator')
    prior.__file__ = str(PRIOR / 'verify.py')
    exec(compile(snapshot[PRIOR / 'verify.py'], prior.__file__, 'exec'), prior.__dict__)
    rows = []
    with tempfile.TemporaryDirectory(prefix='d472-formal-') as tmp:
        d = Path(tmp)
        env = {'PATH': str(Path(tool_dir).resolve()), 'TEMP': tmp, 'TMP': tmp}
        if os.name == 'nt':
            require(bool(os.environ.get('SystemRoot')), 'missing SystemRoot')
            env['SystemRoot'] = os.environ['SystemRoot']
        versions = {name: command([path, '--version'], d, env).splitlines()[0] for name, path in tools.items()}
        source = d / 'leaf.c'
        source.write_bytes(snapshot[PRIOR / 'leaf.c'])
        for language in ('c', 'cpp'):
            obj = d / (language + '.o')
            compile_cmd = [tools['clang.exe'], *flags[language], '-c', source, '-o', obj]
            command(compile_cmd, d, env)
            results = []
            for address in (0x2000bf62, 0x2000bf64):
                script = d / 'layout.ld'
                script.write_text('witness = 0x%x; SECTIONS { .leaf 0xd472 : { KEEP(*(.leaf)) } }\n' % address, encoding='ascii')
                linked = d / 'leaf.elf'
                link_cmd = [tools['ld.lld.exe'], '--no-relax', '-T', script, '-o', linked, obj]
                command(link_cmd, d, env)
                linked_bytes = linked.read_bytes()
                section_index, actual = prior.elf(linked_bytes, 2)
                validate_leaf_symbol(linked_bytes, section_index, len(actual))
                results.append(actual)
            require(results[0] != results[1], 'witness +2 did not change linked bytes')
            rows.append({'language': language, 'compile_flags': flags[language], 'nominal_hex': results[0].hex(),
                         'nominal_matches_reference': results[0] == ref, 'plus_2_hex': results[1].hex(),
                         'plus_2_matches_reference': results[1] == ref})
        require(all(p.read_bytes() == data for p, data in snapshot.items()), 'input changed during run')
        require(all(sha(p.read_bytes()) == TOOL_PINS[n] for n, p in tools.items()), 'tool changed during run')
    return {'status': 'INCOMPLETE_FAIL_CLOSED', 'passed': False, 'formal_unit': 'state-leaf-reads',
            'profile': 'queue-consumer-a0-a5', 'manifest_sha256': PINS[MANIFEST],
            'candidate_sha256': PINS[PRIOR / 'leaf.c'], 'reference_sha256': PINS[REFERENCE],
            'reference_address': '0xd472', 'reference_hex': ref.hex(),
            'witness': '0x2000bf62 (artificial absolute linker symbol; not formal provenance)',
            'link_flags': ['--no-relax'], 'tools': TOOL_PINS, 'versions': versions, 'cases': rows}


if __name__ == '__main__':
    try:
        print(json.dumps(main(), indent=2))
        sys.exit(2)
    except Exception as exc:
        print(json.dumps({'status': 'ERROR_FAIL_CLOSED', 'passed': False, 'error': str(exc)}, indent=2))
        sys.exit(1)
