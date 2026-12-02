#!/usr/bin/env python3
"""Pinned, read-only static examination of the 105c4 translation-unit records."""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'experiments/tsl9-feature-state-records/build/native-v1'
SOURCE = ROOT / 'experiments/tsl9-feature-state-records/src/feature_state_records.v1.c'
FORMAL = ROOT / 'src/native/receive/feature_state_records.c'
HEADER = Path('C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/lib/clang/18/include/stdint.h')
PINS = {'receipt': '60ad17d54a1a916c82c3a8145d29eb79363db703709a350b4d4178b5757efc26', 'source': '19a1c39ee7831f42960454d02393512520c425ea1ad90f9e08b0f8d4e3b32db3', 'header': '7ce5540d5fb6e8da9760928e76cbdd5ebef329d701ad598d30d8e6f9d5d78b34', 'c_dep': 'ea30962117b38b16f67c0c6bdc07674ce3f189bc60f1cbd312cbb0e8fb5d064d', 'cpp_dep': 'ea30962117b38b16f67c0c6bdc07674ce3f189bc60f1cbd312cbb0e8fb5d064d'}
PINS['formal'] = '19a1c39ee7831f42960454d02393512520c425ea1ad90f9e08b0f8d4e3b32db3'
SOURCE_KEY = '${PROJECT_ROOT}\\experiments\\tsl9-feature-state-records\\src\\feature_state_records.v1.c'
HEADER_KEY = '${CLANG_RESOURCE}\\include\\stdint.h'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def directives(raw):
    # Translation phase 2 precedes directive recognition, including within
    # directive names. Retain physical start lines for the bounded checks.
    lines, pending, start = [], '', 1
    for n, line in enumerate(raw.decode('utf-8').splitlines(keepends=True), 1):
        if not pending:
            start = n
        if re.search(r'\\\r?\n$', line):
            pending += re.sub(r'\\\r?\n$', '', line)
            continue
        lines.append((start, pending + line))
        pending = ''
    if pending:
        lines.append((start, pending))
    found = []
    known = {'if', 'ifdef', 'ifndef', 'elif', 'else', 'endif', 'define', 'undef', 'error', 'warning', 'pragma', 'line'}
    for n, line in lines:
        m = re.match(r'^\s*#\s*([A-Za-z_]\w*)(.*)', line)
        if not m:
            continue
        kind, operand = m.group(1), m.group(2).strip()
        if kind in ('include', 'include_next'):
            if not re.fullmatch(r'<[^<>\n]+>|"[^"\n]+"', operand):
                raise ValueError('macro or unsupported include operand')
            found.append({'line': n, 'kind': kind, 'operand': operand})
        elif kind not in known:
            raise ValueError('unsupported directive: ' + kind)
    return found


def analyze(snap):
    result = {'passed': False, 'pins': {}, 'analysis': 'unavailable'}
    for name, pin in PINS.items():
        data = snap.get(name)
        actual = sha(data) if data is not None else None
        result['pins'][name] = {'expected': pin, 'actual': actual, 'match': actual == pin}
    if not all(item['match'] for item in result['pins'].values()):
        return result
    if snap['source'] != snap['formal']:
        result['analysis'] = 'invalid: curated and formal source bytes differ'
        return result
    result.update(analyze_semantics(snap))
    return result


def analyze_semantics(snap):
    """Examine supplied bytes without pin checks; never certifies a snapshot."""
    result = {'passed': False, 'analysis': 'unavailable'}
    try:
        receipt = json.loads(snap['receipt'])
        src_includes, header_includes = directives(snap['source']), directives(snap['header'])
        if src_includes != [{'line': 1, 'kind': 'include', 'operand': '<stdint.h>'}]:
            raise ValueError('source include layout differs')
        if header_includes != [{'line': 52, 'kind': 'include_next', 'operand': '<stdint.h>'}]:
            raise ValueError('header include_next layout differs')
        header_lines = snap['header'].decode('utf-8').splitlines()
        if len(header_lines) < 63 or header_lines[19] != '#if __STDC_HOSTED__ && __has_include_next(<stdint.h>)' or header_lines[62] != '#else':
            raise ValueError('header include_next guard differs')
        modes = {}
        for mode in ('c', 'cpp'):
            entry = receipt['modes'][mode]
            dep = snap[mode + '_dep'].decode('utf-8').replace('\\\r\n', ' ').replace('\\\n', ' ')
            if not dep.startswith('unit.o:') or '\\' in dep:
                raise ValueError(mode + ' unsupported depfile')
            paths = dep[len('unit.o:'):].split()
            expected_paths = ['C:/Users/locky/Documents/projects/tsl9-reversed/experiments/tsl9-feature-state-records/src/feature_state_records.v1.c', 'C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/lib/clang/18/include/stdint.h']
            if paths != expected_paths:
                raise ValueError(mode + ' depfile paths differ')
            if entry['dependencies'] != {SOURCE_KEY: PINS['source'], HEADER_KEY: PINS['header']}:
                raise ValueError(mode + ' dependency record differs')
            if entry['artifacts']['unit.d'] != {'bytes': len(snap[mode + '_dep']), 'sha256': PINS[mode + '_dep']}:
                raise ValueError('depfile artifact record differs')
            for key, name in ((SOURCE_KEY, 'source'), (HEADER_KEY, 'header')):
                if receipt['inputs'][key] != {'bytes': len(snap[name]), 'sha256': PINS[name]}:
                    raise ValueError('input record differs')
            cmd = entry['commands'][0]
            argv = cmd['argv']
            build = '${PROJECT_ROOT}\\experiments\\tsl9-feature-state-records\\build\\native-v1\\' + mode + '\\unit.'
            expected = ['${LLVM_BIN}\\clang.exe', '--target=riscv32-unknown-elf', '-march=rv32imac_zicsr', '-mabi=ilp32', '-Oz', '-mllvm', '-enable-machine-outliner=never', '-ffreestanding', '-fno-builtin', '-fno-stack-protector', '-fno-unwind-tables', '-fno-asynchronous-unwind-tables', '-mno-relax', '-ffunction-sections', '-fdata-sections', '-Wall', '-Wextra', '-Werror', '-x', 'c' if mode == 'c' else 'c++', '-std=c11' if mode == 'c' else '-std=c++17']
            if mode == 'cpp':
                expected.append('-fno-exceptions')
            expected += ['-ffixed-x' + str(i) for i in (*range(1, 10), *range(16, 32))]
            expected += ['-MD', '-MF', build + 'd', '-MT', 'unit.o', '-c', SOURCE_KEY, '-o', build + 'o']
            if cmd['label'] != 'compile' or cmd['exit'] != 0 or argv != expected:
                raise ValueError(mode + ' compile record differs')
            modes[mode] = {'depfile_paths': paths, 'recorded_compile_argv': argv, 'recorded_compile_exit': cmd['exit'], 'flags_are_claims': True}
        result.update({'analysis': 'snapshot_matched', 'modes': modes, 'source_includes': src_includes, 'header_includes': header_includes, 'header_branch': {'line_20': '__STDC_HOSTED__ && __has_include_next(<stdint.h>)', 'include_next_line': 52, 'else_line': 63, 'status': 'unresolved', 'reason': 'recorded -ffreestanding suggests __STDC_HOSTED__=0, but historical predefined macros and actual include search are not independently observed'}, 'source_requirements': {'line_2': '!defined(__riscv) || __riscv_xlen != 32 triggers #error', 'status': 'unresolved', 'reason': 'target flag is recorded, not proof of historical builtins'}, 'other_header_conditionals': 'unresolved; macro-dependent type and limit branches are not evaluated', 'closure': 'unresolved: unit.d is a recorded dependency list, not proof of all historically read inputs'})
    except (ValueError, KeyError, TypeError, UnicodeError) as exc:
        result['analysis'] = 'invalid: ' + str(exc)
    return result


def main():
    paths = {'receipt': BASE / 'measurement.json', 'source': SOURCE, 'formal': FORMAL, 'header': HEADER, 'c_dep': BASE / 'c/unit.d', 'cpp_dep': BASE / 'cpp/unit.d'}
    snap, errors = {}, {}
    for name, path in paths.items():
        try:
            snap[name] = path.read_bytes()
        except OSError as exc:
            errors[name] = str(exc)
    result = analyze(snap)
    result['read_errors'] = errors
    result['limitations'] = ['Local pins are not an external trust root; reads are sequential and not atomic.', 'No old scripts, compiler, target or hardware executed.', 'Textual include scan applies only to these exact pinned snapshots; builtins and conditional paths remain unresolved.']
    print(json.dumps(result, indent=2))
    return 1


if __name__ == '__main__':
    sys.exit(main())
