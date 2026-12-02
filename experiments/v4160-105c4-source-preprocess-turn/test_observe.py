import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest import mock

script = Path(__file__).with_name('observe.py')
spec = importlib.util.spec_from_file_location('observe', script)
observe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(observe)

def check(condition):
    if not condition:
        raise RuntimeError('test check failed')

# Exercise make syntax without touching files, including a drive colon in the target.
check(observe.parse_depfile('C:/obj/unit.o: C:/a\\ b/unit.c C:/a\\ b/include/stdint.h\n') == (
    'C:/obj/unit.o', ['C:/a b/unit.c', 'C:/a b/include/stdint.h']))
check(observe.parse_depfile('unit.o: a\\\\b.c \\\n c.h') == ('unit.o', ['a\\b.c', 'c.h']))
check(observe.parse_depfile('unit.o: C:/cash$$box/unit.c C:/cash$$box/include/stdint.h') == (
    'unit.o', ['C:/cash$box/unit.c', 'C:/cash$box/include/stdint.h']))
check(observe.trace_path('\\\\server\\share\\file') == '//server/share/file')
check(observe.trace_path('\\server\\share\\file') == '/server/share/file')
check(observe.trace_path('\\\\server\\share\\file') != observe.trace_path('\\server\\share\\file'))
for bad in ('unit.o: a\\q', 'unit.o: a\\', 'unit.o a.c', 'unit.o: a$b', 'unit.o: a$', 'unit.o: a\\$b'):
    try:
        observe.parse_depfile(bad)
    except ValueError:
        pass
    else:
        raise RuntimeError(('accepted malformed depfile', bad))

# Run the real compiler in a real directory containing spaces. Intercept only
# returned trace bytes or the depfile read, never the subprocess or its output path.
real_tempdir = tempfile.TemporaryDirectory
real_run = subprocess.run
real_read_text = Path.read_text

def spaced_tempdir(*args, **kwargs):
    kwargs['prefix'] = 'tsl9 preprocess $ test '
    return real_tempdir(*args, **kwargs)

def exercise(trace_separator=None, foreign=False, dollar_mismatch=False):
    commands = []
    def run_compiler(cmd, **kwargs):
        commands.append(cmd)
        result = real_run(cmd, **kwargs)
        if trace_separator is not None and result.returncode == 0:
            lines = result.stderr.decode('utf-8').splitlines()
            result.stderr = ('\n'.join(line.replace('/', trace_separator).replace('\\', trace_separator) for line in lines) + '\n').encode()
        return result
    def read_text(path, *args, **kwargs):
        text = real_read_text(path, *args, **kwargs)
        if path.name == 'out.d':
            if foreign:
                text += ' foreign.h'
            if dollar_mismatch:
                if '$$' not in text:
                    raise RuntimeError('compiler did not escape dollar in dependency path')
                text = text.replace('$$', '$$attacker', 1)
        return text
    with mock.patch.object(observe.tempfile, 'TemporaryDirectory', side_effect=spaced_tempdir), \
         mock.patch.object(observe.subprocess, 'run', side_effect=run_compiler), \
         mock.patch.object(Path, 'read_text', read_text):
        report = observe.run()
    if foreign or dollar_mismatch:
        if report['passed'] is not False or report['source_preprocess_checks_passed'] is not False or not report['error'].startswith('c unexpected dependencies:'):
            raise RuntimeError(report)
    else:
        if report['passed'] is not False or report['source_preprocess_checks_passed'] is not True:
            raise RuntimeError(report.get('error'))
        check(len(commands) == 2)
        for mode, cmd in zip(('c', 'cpp'), commands):
            check('-E' in cmd and '-c' not in cmd and '-o' not in cmd)
            check(' ' in cmd[-1] and '$' in cmd[-1] and Path(cmd[-1]).name == 'unit.c')
            check(Path(cmd[-1]).parent != observe.SOURCE.parent)
            check({observe.canonical(p) for p in report['modes'][mode]['dependencies']} == {
                observe.canonical(cmd[-1]), observe.canonical(Path(cmd[-1]).parent / 'include' / 'stdint.h')})
    return report

# Mutate bytes in memory only: every identity must be checked before JSON
# parsing or starting a compiler, even when the mutated JSON is still valid.
real_read_bytes = Path.read_bytes
for name in ('SOURCE', 'BASELINE', 'CURATED', 'RECEIPT', 'CLANG', 'HEADER'):
    changed = getattr(observe, name)
    def mutated_read(path, _changed=changed):
        data = real_read_bytes(path)
        return data + b' ' if path == _changed else data
    with mock.patch.object(Path, 'read_bytes', mutated_read), \
         mock.patch.object(observe.json, 'loads', side_effect=RuntimeError('parsed before pin')) as parse, \
         mock.patch.object(observe.subprocess, 'run', side_effect=RuntimeError('executed before pin')) as execute:
        report = observe.run()
    if (report['passed'] is not False or report['source_preprocess_checks_passed'] is not False
            or report.get('error') not in ('formal/baseline source mismatch', 'pinned input mismatch')
            or parse.called or execute.called):
        raise RuntimeError((name, report))

exercise()
if os.name == 'nt':
    exercise('\\')
    exercise('\\\\')
exercise(foreign=True)
exercise(dollar_mismatch=True)
with mock.patch.object(observe, 'run', return_value={'passed': False}), \
     mock.patch.object(sys, 'argv', [str(script)]), mock.patch('builtins.print'):
    if observe.main() != 1:
        raise RuntimeError('main did not fail closed')
for optimize in (False, True):
    for negative in (None, 'hosted', 'missing-header', 'foreign-dep', 'environment'):
        command = [sys.executable, '-B'] + (['-O'] if optimize else []) + [str(script)]
        env = os.environ.copy()
        if negative == 'environment':
            env['CPATH'] = 'injected'
        elif negative:
            command += ['--negative', negative]
        result = subprocess.run(command, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=120)
        report = json.loads(result.stdout)
        if negative is None:
            if result.returncode != 1 or report['passed'] is not False or report['source_preprocess_checks_passed'] is not True or set(report['modes']) != {'c', 'cpp'} or 'error' in report:
                raise RuntimeError((optimize, result.returncode, report.get('error'), result.stderr))
        else:
            if result.returncode != 1 or report['passed'] is not False or report['source_preprocess_checks_passed'] is not False:
                raise RuntimeError((optimize, negative, result.returncode, report.get('error')))
            error = report.get('error', '')
            expected = {'hosted': ('preprocess failed', 'not freestanding'), 'missing-header': ('preprocess failed',), 'foreign-dep': ('unexpected include trace',), 'environment': ('environment injection',)}[negative]
            if not any(s in error for s in expected):
                raise RuntimeError((negative, error))
        print(('optimized' if optimize else 'normal'), negative or 'positive', 'ok')
