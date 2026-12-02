#!/usr/bin/env python3
"""Compile isolated same-TU declarations; no objects are executed or linked."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / 'src/source-build-manifest.json'
CLANG = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe')
OWNER_SOURCE = ROOT / 'src/native/receive/feature_state_records.c'
LEAF_SOURCE = ROOT / 'experiments/v4160-new-leaf-turn/leaf.c'
PINS = {OWNER_SOURCE: '19a1c39ee7831f42960454d02393512520c425ea1ad90f9e08b0f8d4e3b32db3',
        LEAF_SOURCE: 'e358a04a1c0d57589107315751ac0daf33cad9c53e104da80a7598da983396ff',
        MANIFEST: '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739',
        CLANG: '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6'}
NAME = 'tsl9_feature_state_records_provider_105c4'
OWNER = f'void {NAME}(void);'
CANDIDATE = f'unsigned {NAME}(const volatile unsigned char *);'
CASES = {'conflict': (OWNER, CANDIDATE, False),
         'reverse_conflict': (CANDIDATE, OWNER, False),
         'return_conflict': (OWNER, f'unsigned {NAME}(void);', False),
         'parameter_conflict': (OWNER, f'void {NAME}(const volatile unsigned char *);', False),
         'owner_control': (OWNER, OWNER, True),
         'candidate_control': (CANDIDATE, CANDIDATE, True)}


def need(condition, message):
    if not condition:
        raise ValueError(message)


def check_pins():
    for path, expected in PINS.items():
        need(hashlib.sha256(path.read_bytes()).hexdigest() == expected, 'pin mismatch: ' + str(path))


def source(first, second):
    # C language linkage ensures C++ tests redeclarations rather than overloads.
    return '#ifdef __cplusplus\nextern "C" {\n#endif\n' + first + '\n' + second + '\n#ifdef __cplusplus\n}\n#endif\n'


def validate(result, success, object_exists, language='c', case='conflict'):
    if success:
        need(result.returncode == 0 and object_exists, 'control did not compile')
        need(not result.stderr and not result.stdout, 'unexpected control diagnostics')
    else:
        need(result.returncode != 0 and not object_exists, 'conflict unexpectedly compiled')
        text = result.stderr.decode('utf-8', 'replace')
        diagnostic = ('error: functions that differ only in their return type cannot be overloaded'
                      if language == 'cpp' and case != 'parameter_conflict'
                      else "error: conflicting types for '" + NAME + "'")
        need(diagnostic in text and NAME in text and
             'note: previous declaration is here' in text and
             first_line(text, 5) and first_line(text, 4), 'missing conflict diagnostics: ' + text)


def first_line(text, line):
    return any(f':{line}:' in part for part in text.splitlines())


def run():
    check_pins()
    need(('REGION ' + OWNER[:-1]).encode() in OWNER_SOURCE.read_bytes(), 'owner declaration missing')
    need(b'unsigned leaf(const volatile unsigned char *p)' in LEAF_SOURCE.read_bytes(), 'leaf declaration missing')
    profiles = json.loads(MANIFEST.read_bytes())['code_profiles']['queue-consumer-a0-a5']
    need(set(profiles) == {'c', 'cpp'}, 'unexpected profiles')
    report = {'profiles': profiles, 'cases': {}}
    with tempfile.TemporaryDirectory(prefix='type-contract-') as tmp:
        cwd = Path(tmp)
        env = {k: os.environ[k] for k in ('SystemRoot', 'WINDIR') if k in os.environ}
        env.update(TEMP=tmp, TMP=tmp, TMPDIR=tmp)
        for language in ('c', 'cpp'):
            for case, (first, second, success) in CASES.items():
                src = cwd / (language + '_' + case + '.c')
                obj = src.with_suffix('.o')
                src.write_text(source(first, second), encoding='utf-8', newline='\n')
                argv = [str(CLANG), *profiles[language], '-c', str(src), '-o', str(obj)]
                result = subprocess.run(argv, cwd=cwd, env=env, capture_output=True, timeout=30)
                report['cases'][language + '_' + case] = {'source': source(first, second), 'argv': argv,
                    'exit': result.returncode, 'stdout': result.stdout.decode('utf-8', 'replace'),
                    'stderr': result.stderr.decode('utf-8', 'replace'), 'object_exists': obj.exists()}
                validate(result, success, obj.exists(), language, case)
    check_pins()
    return report


if __name__ == '__main__':
    try:
        print(json.dumps(run(), indent=2))
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print('FAIL: ' + str(exc), file=sys.stderr)
        sys.exit(1)
