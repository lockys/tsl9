#!/usr/bin/env python3
"""Offline safety controls; no linker, firmware execution, or writes to runs."""
import ast
import re
import subprocess
import sys
import tempfile
from pathlib import Path

here = Path(__file__).resolve().parent
source = (here / 'verify-linked.py').read_text(encoding='utf-8')
module = ast.parse(source)
fn = next(n for n in module.body if isinstance(n, ast.FunctionDef) and n.name == 'parse')
witness = {'state_byte': 0, 'other': 0}
namespace = {'re': re, 'witness': witness}
exec(compile(ast.Module(body=[fn], type_ignores=[]), str(here / 'verify-linked.py'), 'exec'), namespace)
parse = namespace['parse']
valid = 'ld.lld: error: undefined hidden symbol: state_byte\nld.lld: error: undefined symbol: other\n'
if parse(valid) != ['other', 'state_byte']:
    raise RuntimeError('valid diagnostic rejected')
invalids = (valid + 'ld.lld: error: unrelated linker failure\n',
            valid + 'ld.lld: fatal: unrelated failure\n',
            valid + 'ld.lld: fatal error: unrelated failure\n',
            valid + 'ld.lld: ERROR: unrelated failure\n',
            valid + 'ld.lld: failure: unrelated failure\n',
            valid + 'ld.lld: error: undefined symbol: other\n',
            valid + 'ld.lld: error: undefined hidden symbol: state_byte\n',
            valid + 'ld.lld: error: undefined symbol: state_byte\n',
            valid.replace('symbol: other', 'symbol: unexpected'))
for invalid in invalids:
    try:
        parse(invalid)
    except ValueError:
        pass
    else:
        raise RuntimeError('mutated diagnostic accepted')
# Exercise the diagnostic code injected by probe independently of running probe.
probe = ast.parse((here / 'probe.py').read_text(encoding='utf-8'))
guards = [n for n in probe.body if isinstance(n, ast.If)
          and any(isinstance(x, ast.Call) and isinstance(x.func, ast.Attribute)
                  and x.func.attr == 'count' and isinstance(x.func.value, ast.Name)
                  and x.func.value.id == 'raw' for x in ast.walk(n.test))
          and any(isinstance(x, ast.Name) and x.id == 'old' for x in ast.walk(n.test))]
if len(guards) != 3:
    raise RuntimeError('expected three shadow builder uniqueness guards')
for guard in guards:
    guard_code = compile(ast.Module(body=[guard], type_ignores=[]), 'guard', 'exec')
    exec(guard_code, {'raw': 'needle', 'old': 'needle'})
    for raw in ('', 'needleneedle'):
        try:
            exec(guard_code, {'raw': raw, 'old': 'needle'})
        except ValueError:
            pass
        else:
            raise RuntimeError('shadow builder accepted non-unique replacement')
injected = next(n.value.value for n in probe.body if isinstance(n, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == 'new' for t in n.targets)
                and isinstance(n.value, ast.Constant) and 'errors = ' in n.value.value)
code = compile('def check(strict):\n' + injected + '\n    return missing\n', 'injected', 'exec')
ns = {'re': re}
exec(code, ns)
class Strict:
    def __init__(self, stderr):
        self.stderr = stderr
if ns['check'](Strict(valid)) != set(witness):
    raise RuntimeError('injected diagnostic rejected valid input')
for invalid in invalids[:-1]:
    try:
        ns['check'](Strict(invalid))
    except ValueError:
        pass
    else:
        raise RuntimeError('injected diagnostic accepted mutation')

refusal = 'output must be a new direct child of this experiment\n'
cases = [('advance.py', [], 'advance disabled: unsafe non-atomic pin update; use no existing run\n'),
         ('continue-first-retry.py', [], 'continue-first-retry disabled: would modify an existing run\n'),
         ('retry-parser.py', [], 'retry-parser disabled: would modify an existing run\n'),
         ('check-witness.py', [str(here / 'run-01'), '.', str(here / 'run-01')], refusal),
         ('verify-linked.py', [str(here / 'run-01'), str(here / 'run-01')], refusal)]
for script, args, expected in cases:
    for opt in ([], ['-O']):
        result = subprocess.run([sys.executable, '-B', *opt, str(here / script), *args], capture_output=True, text=True)
        if (result.returncode, result.stdout, result.stderr) != (1, '', expected):
            raise RuntimeError(f'{script} unexpected refusal: {result.returncode}, {result.stdout!r}, {result.stderr!r}')

# Run each real output-preflight prefix in a fresh subprocess with a new direct
# child; stop immediately after mkdir, before reading evidence or invoking tools.
for script in ('check-witness.py', 'verify-linked.py'):
    text = (here / script).read_text(encoding='utf-8')
    prefix = text[:text.index('out.mkdir()') + len('out.mkdir()')]
    with tempfile.TemporaryDirectory(dir=here, prefix='safety-') as temp:
        # Reserve a unique name, then remove it so the real preflight creates it.
        out = Path(temp)
        out.rmdir()
        args = ['unused', 'unused', str(out)] if script == 'check-witness.py' else ['unused', str(out)]
        for opt in ([], ['-O']):
            result = subprocess.run([sys.executable, '-B', *opt, '-c',
                                     "import sys; sys.argv = sys.argv[1:]; __file__ = sys.argv[0]\n" + prefix + "\nprint('created')", str(here / script), *args],
                                    capture_output=True, text=True)
            if (result.returncode, result.stdout, result.stderr) != (0, 'created\n', '') or not out.is_dir():
                raise RuntimeError(f'{script} fresh output preflight failed: {result.stderr!r}')
            out.rmdir()
print('safety controls passed (normal and -O; fresh output preflight only)')
