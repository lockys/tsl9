#!/usr/bin/env python3
"""Offline checks. Run from an x64 MSVC developer environment; no target execution."""
import hashlib
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
EVIDENCE = HERE.parent / 'v4160-bf13-c364-clear-evidence'
PIN = '470757c5975065a6dfd8037516ad23ef48ef53d639c39ecdb0bf983f3343ce50'
TEST_PIN = '062d8152c08b198cf6b33d558db21a52c991a1311fec6eabf4cce061df892cda'
IDS = ('real_pin_and_window', 'bad_pin', 'bad_windows', 'branch_offset',
       'direct_call_target', 'memory_width_and_registers', 'pcrel_and_indirect',
       'stale_timestamp_cache')


def need(ok, msg):
    if not ok:
        raise RuntimeError(msg)


def verified_bytes(path, pin):
    raw = path.read_bytes()
    need(hashlib.sha256(raw).hexdigest() == pin, f'source hash mismatch: {path}')
    return raw


def source(path, name, raw):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    exec(compile(raw, str(path), 'exec'), module.__dict__)
    return module


def evidence_tests(e, raw, test_raw, evidence_path, test_path):
    # The pinned test's top-level loader normally rereads evidence.py. Supply the
    # verified bytes and the *same* module; its loader re-executes those bytes.
    original_read = Path.read_bytes
    original_module = importlib.util.module_from_spec
    def read(path):
        if path == evidence_path:
            return raw
        return original_read(path)
    def module(spec):
        if spec.name == 'evidence' and Path(spec.origin) == evidence_path:
            return e
        return original_module(spec)
    previous = sys.modules.get('evidence')
    try:
        with patch.object(Path, 'read_bytes', read), patch.object(importlib.util, 'module_from_spec', module):
            t = source(test_path, '_c364_evidence_tests_source', test_raw)
        need(t.e is e and sys.modules.get('evidence') is e, 'evidence module substitution failed')
        funcs = tuple(getattr(t, name) for name in IDS)
        need(len(set(funcs)) == len(IDS) and tuple(t.TESTS) == funcs,
             'evidence test IDs mismatch')
        codes = {f.__code__: name for name, f in zip(IDS, funcs)}
        need(len(codes) == len(IDS), 'evidence test code collision')
        calls, returns = [], []
        def profile(frame, event, arg):
            name = codes.get(frame.f_code)
            if name is not None:
                if event == 'call': calls.append(name)
                elif event == 'return': returns.append(name)
        old_profile = sys.getprofile()
        try:
            sys.setprofile(profile)
            t.main()
        finally:
            sys.setprofile(old_profile)
        need(tuple(calls) == IDS and tuple(returns) == IDS,
             f'evidence tests not executed exactly once: calls={calls}, returns={returns}')
        need(t.e is e and sys.modules.get('evidence') is e, 'evidence module changed during tests')
    finally:
        if previous is None:
            sys.modules.pop('evidence', None)
        else:
            sys.modules['evidence'] = previous


def run(cmd, cwd, expected=0, marker=None):
    print('+', subprocess.list2cmdline([str(x) for x in cmd]), flush=True)
    p = subprocess.run([str(x) for x in cmd], cwd=cwd, text=True,
                       encoding='utf-8', errors='replace',
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    print(p.stdout, end='', flush=True)
    if expected == 0:
        need(p.returncode == 0, f'command failed: {p.returncode}')
    else:
        need(p.returncode != 0, 'broken candidate unexpectedly passed')
        need(marker in p.stdout, 'broken candidate failed for an unrelated reason')


def main():
    evidence_path = EVIDENCE / 'evidence.py'
    test_path = EVIDENCE / 'test_evidence.py'
    raw = verified_bytes(evidence_path, PIN)
    test_raw = verified_bytes(test_path, TEST_PIN)
    e = source(evidence_path, '_c364_evidence_source', raw)
    e.run()
    evidence_tests(e, raw, test_raw, evidence_path, test_path)
    clang = os.environ.get('C364_CLANG', 'clang')
    cl = os.environ.get('C364_CL', 'cl')
    files = [HERE / 'candidate.c', HERE / 'test_candidate.c']
    with tempfile.TemporaryDirectory(prefix='c364-host-') as tmp:
        run([clang, '--target=x86_64-pc-windows-msvc', '-std=c11', '-Wall', '-Wextra', '-Werror', '-D_CRT_SECURE_NO_WARNINGS', '-fsyntax-only', *files], tmp)
        run([cl, '/nologo', '/std:c11', '/W4', '/WX', '/D_CRT_SECURE_NO_WARNINGS', '/Zs', *files], tmp)
        for compiler in ('clang', 'msvc'):
            for ndebug in (False, True):
                for mutation, marker in (
                    (None, None),
                    ('C364_INTENTIONAL_BUG', 'FAIL redirect-nonzero-fixed-zero-store'),
                    ('C364_INTENTIONAL_STORE_ON_ZERO', 'FAIL redirect-zero-fixed-nonzero-no-store'),
                    ('C364_INTENTIONAL_SKIP_REDIRECT_STORE', 'FAIL redirect-nonzero-fixed-zero-store'),
                ):
                    name = f'{compiler}-{int(ndebug)}-{mutation or "normal"}'
                    exe = Path(tmp) / (name + '.exe')
                    defines = (['NDEBUG'] if ndebug else []) + ([mutation] if mutation else [])
                    if compiler == 'clang':
                        objects = []
                        for i, file in enumerate(files):
                            obj = Path(tmp) / f'{name}-{i}.obj'
                            run([clang, '--target=x86_64-pc-windows-msvc', '-fms-runtime-lib=static', '-std=c11',
                                 '-Wall', '-Wextra', '-Werror', '-D_CRT_SECURE_NO_WARNINGS',
                                 *['-D' + d for d in defines], '-c', file, '-o', obj], tmp)
                            objects.append(obj)
                        run([cl, '/nologo', *objects, '/Fe:' + str(exe)], tmp)
                    else:
                        run([cl, '/nologo', '/std:c11', '/W4', '/WX', '/D_CRT_SECURE_NO_WARNINGS',
                             *['/D' + d for d in defines], *files, '/Fe:' + str(exe)], tmp)
                    run([exe], tmp, expected=1 if mutation else 0, marker=marker)
    print('PASS evidence and all compiler/host/negative configurations')


if __name__ == '__main__':
    main()
