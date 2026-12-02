#!/usr/bin/env python3
"""Local preprocessor observation, never a formal build or target execution."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
NDK = Path('C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64')
CLANG = NDK / 'bin/clang.exe'
PATHS = {'receipt': ROOT / 'experiments/tsl9-feature-state-records/build/native-v1/measurement.json', 'source': ROOT / 'experiments/tsl9-feature-state-records/src/feature_state_records.v1.c', 'header': NDK / 'lib/clang/18/include/stdint.h'}
PINS = {'receipt': '60ad17d54a1a916c82c3a8145d29eb79363db703709a350b4d4178b5757efc26', 'source': '19a1c39ee7831f42960454d02393512520c425ea1ad90f9e08b0f8d4e3b32db3', 'header': '7ce5540d5fb6e8da9760928e76cbdd5ebef329d701ad598d30d8e6f9d5d78b34', 'clang': '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6'}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def snapshot():
    return {name: path.read_bytes() for name, path in PATHS.items()}


def checked_flags(snap):
    for name in PATHS:
        if sha(snap[name]) != PINS[name]:
            raise ValueError(name + ' snapshot hash mismatch')
    receipt = json.loads(snap['receipt'])
    # Exact pinned header has one include_next, guarded by hosted && has_include_next.
    header = snap['header'].decode('utf-8')
    imports = re.findall(r'^\s*#\s*(include_next|include|import)\b([^\n]*)', header, re.M)
    if imports != [('include_next', ' <stdint.h>')] or '#if __STDC_HOSTED__ && __has_include_next(<stdint.h>)' not in header or re.search(r'\\\r?\n\s*#', header):
        raise ValueError('unsupported header import closure')
    flags = {}
    for mode, lang, std in [('c', 'c', '-std=c11'), ('cpp', 'c++', '-std=c++17')]:
        argv = receipt['modes'][mode]['commands'][0]['argv']
        required = ['--target=riscv32-unknown-elf', '-march=rv32imac_zicsr', '-mabi=ilp32', '-ffreestanding', '-fno-builtin', std]
        if mode == 'cpp':
            required.append('-fno-exceptions')
        if any(argv.count(x) != 1 for x in required) or argv.count('-x') != 1 or argv[argv.index('-x') + 1] != lang:
            raise ValueError('receipt flags mismatch: ' + mode)
        source = '${PROJECT_ROOT}\\experiments\\tsl9-feature-state-records\\src\\feature_state_records.v1.c'
        if argv.count('-c') != 1 or argv.count(source) != 1 or any(arg.startswith('@') for arg in argv):
            raise ValueError('unsupported receipt command: ' + mode)
        filtered = []
        i = 1  # compiler executable is replaced with the pinned local compiler
        while i < len(argv):
            arg = argv[i]
            if arg in ('-o', '-MF', '-MT'):
                if i + 1 >= len(argv):
                    raise ValueError('missing receipt operand: ' + arg)
                i += 2
            else:
                if arg not in ('-c', source):
                    filtered.append(arg)
                i += 1
        flags[mode] = filtered
    return flags


def run_one(flags, cwd, env, input_bytes, extra):
    argv = [str(CLANG)] + flags + ['-nostdinc', '-isystem', str(cwd / 'include')] + extra + ['-']
    p = subprocess.run(argv, input=input_bytes, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=str(cwd), env=env, timeout=30, check=False)
    return {'argv': argv, 'exit': p.returncode, 'stdout': p.stdout.decode('utf-8', 'strict'), 'stderr': p.stderr.decode('utf-8', 'strict')}


def macros(text):
    definitions = {}
    for line in text.splitlines():
        match = re.match(r'^#define[ \t]+([A-Za-z_][A-Za-z_0-9]*)(?:[ \t]+(.*))?$', line)
        if match:
            name, value = match.groups()
            if name in definitions:
                raise ValueError('duplicate macro definition: ' + name)
            definitions[name] = value or ''
    return definitions


def observe(snap):
    out = {'passed': False, 'status': 'stopped', 'modes': {}, 'limitations': ['Local host/tool hashes are local trust, not historical provenance.', 'Snapshots, pre/post hashes and process creation are non-atomic; host, DLLs and compiler children are not sandboxed or authenticated.', 'No target execution or formal compilation; -nostdinc is an added experimental constraint.']}
    try:
        flags = checked_flags(snap)
        pre = sha(CLANG.read_bytes())
        out['clang'] = {'path': str(CLANG), 'expected_sha256': PINS['clang'], 'pre_sha256': pre}
        if pre != PINS['clang']:
            raise ValueError('clang pre hash mismatch')
        with tempfile.TemporaryDirectory(prefix='freestanding-observe-') as tmp:
            cwd = Path(tmp).resolve()
            inc = cwd / 'include'
            inc.mkdir()
            (inc / 'stdint.h').write_bytes(snap['header'])
            if sha((inc / 'stdint.h').read_bytes()) != PINS['header']:
                raise ValueError('copied header mismatch')
            systemroot = os.environ.get('SystemRoot')
            if not systemroot or not Path(systemroot).is_absolute():
                raise ValueError('absolute SystemRoot unavailable')
            env = {'SystemRoot': systemroot, 'PATH': str(cwd), 'TEMP': str(cwd), 'TMP': str(cwd)}
            for mode in ('c', 'cpp'):
                entry = {'receipt_flags': flags[mode], 'added_flags': ['-nostdinc', '-isystem', str(inc)]}
                out['modes'][mode] = entry
                m = run_one(flags[mode], cwd, env, b'', ['-E', '-dM'])
                entry['macros_command'] = m
                if m['exit'] != 0:
                    raise ValueError(mode + ' macro preprocessing failed')
                defs = macros(m['stdout'])
                entry['observed'] = {key: defs.get(key) for key in ('__STDC_HOSTED__', '__STDC_VERSION__', '__cplusplus', '__EXCEPTIONS', '__riscv', '__riscv_xlen')}
                if defs.get('__STDC_HOSTED__') != '0':
                    raise ValueError(mode + ' hosted branch not disabled')
                # Only the pinned, audited header is copied; no other include directory exists.
                dep = cwd / (mode + '.d')
                sample = b'#include <stdint.h>\n'
                p = run_one(flags[mode], cwd, env, sample, ['-E', '-H', '-MD', '-MF', str(dep), '-MT', 'sample'])
                entry['sample_command'] = p
                if p['exit'] != 0 or not dep.is_file():
                    raise ValueError(mode + ' sample preprocessing failed')
                raw = dep.read_text(encoding='utf-8').replace('\\\r\n', ' ').replace('\\\n', ' ')
                entry['depfile'] = raw
                # Fail closed on make escaping/whitespace in paths rather than misparse.
                if not raw.startswith('sample:') or '\\' in raw:
                    raise ValueError('unsupported depfile encoding')
                deps = raw[len('sample:'):].split()
                entry['dependency_list'] = deps
                expected = (inc / 'stdint.h').as_posix()
                if deps != [expected]:
                    raise ValueError(mode + ' unexpected dependencies')
                lines = p['stderr'].splitlines()
                entry['include_trace'] = lines
                if len(lines) != 1 or not lines[0].startswith('. ') or Path(lines[0][2:]).resolve() != (inc / 'stdint.h').resolve():
                    raise ValueError(mode + ' unexpected include trace')
            out['status'] = 'observed'
    except (OSError, ValueError, KeyError, TypeError, UnicodeError, subprocess.SubprocessError) as exc:
        out['error'] = str(exc)
    finally:
        if 'clang' in out:
            try:
                post = sha(CLANG.read_bytes())
                out['clang']['post_sha256'] = post
                if post != PINS['clang'] and out.get('error') != 'clang pre hash mismatch':
                    out['status'] = 'stopped'
                    out['error'] = 'clang post hash mismatch'
            except OSError as exc:
                out['status'] = 'stopped'
                out['error'] = 'clang post hash unavailable: ' + str(exc)
    return out


def main():
    try:
        result = observe(snapshot())
    except OSError as exc:
        result = {'passed': False, 'status': 'stopped', 'error': str(exc)}
    print(json.dumps(result, indent=2))
    return 1


if __name__ == '__main__':
    sys.exit(main())
