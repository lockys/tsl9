#!/usr/bin/env python3
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('proposal', HERE / 'probe.py')
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def rejected(fn, reason):
    try:
        fn()
    except ValueError as exc:
        check(str(exc) == reason, 'wrong rejection: ' + str(exc))
        return
    raise RuntimeError('expected rejection: ' + reason)


def main():
    raw = p.baseline_source()
    candidate = p.transform(raw)
    p.validate_candidate(raw, candidate, p.LEAF)
    rejected(lambda: p.transform(raw.replace(p.OLD, b'')), '10402 original block count')
    rejected(lambda: p.transform(raw + p.OLD), '10402 original block count')
    rejected(lambda: p.transform(p.BASE.read_bytes()), '10408 declaration count')
    rejected(lambda: p.transform(raw.replace(p.NEIGHBOR, b'polluted')), '10408 declaration count')
    rejected(lambda: p.transform(raw.replace(p.BETWEEN, p.BETWEEN + b'pollution\n')), '10402/10408 adjacency')
    rejected(lambda: p.transform(raw + b'extra'), 'eight source bytes pin')
    rejected(lambda: p.validate_candidate(raw, candidate + b'extra', p.LEAF), 'candidate extra source changes')
    rejected(lambda: p.validate_candidate(raw, candidate.replace(p.NEIGHBOR, b'polluted'), p.LEAF), 'candidate 10402/10408 adjacency')
    rejected(lambda: p.validate_candidate(raw, candidate, p.LEAF.replace(b'volatile unsigned short', b'volatile signed short')), 'leaf target must be volatile unsigned short')
    rejected(lambda: p.validate_candidate(raw, candidate, p.LEAF.replace(b'volatile unsigned short', b'volatile unsigned int')), 'leaf target must be volatile unsigned short')
    rejected(lambda: p.validate_candidate(raw, candidate, p.LEAF + b'extra'), 'leaf exact bytes')
    ref = p.REFERENCE.read_bytes()
    p.reference(ref)
    rejected(lambda: p.reference(ref[:-1] + bytes([ref[-1] ^ 1])), 'reference full hash/length')
    # Preserve the parent's optimization level in every child, including fault injection.
    python = [sys.executable] + (['-' + 'O' * sys.flags.optimize] if sys.flags.optimize else []) + ['-B']

    def run(out, injection=None):
        if injection:
            code = ('import runpy, sys; from pathlib import Path; ' + injection +
                    '; sys.argv = [sys.argv[1], "--out", sys.argv[2]]; '
                    'runpy.run_path(sys.argv[0], run_name="__main__")')
            cmd = python + ['-c', code, str(HERE / 'probe.py'), str(out)]
        else:
            cmd = python + [str(HERE / 'probe.py'), '--out', str(out)]
        return subprocess.run(cmd, capture_output=True, text=True)

    def error(r):
        check(r.returncode == 1 and not r.stdout, 'error exit/stdout')
        data = json.loads(r.stderr)
        check(data['passed'] is False and data['optimize'] == sys.flags.optimize, 'error JSON')

    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        existing = Path(tmp)
        marker = existing / 'failure.json'
        marker.write_text('do not overwrite', encoding='utf-8')
        error(run(existing))
        check(marker.read_text(encoding='utf-8') == 'do not overwrite', 'existing receipt changed')
        nested = existing / 'nested'
        error(run(nested))
        check(not nested.exists() and marker.read_text(encoding='utf-8') == 'do not overwrite', 'nested output changed')

    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        # A fresh direct-child name, removed before invoking the CLI.
        out = Path(tmp)
    try:
        r = run(out)
        check(r.returncode == 1 and not r.stderr, 'normal exit/stderr')
        result = json.loads(r.stdout)
        check(result['passed'] is False and result['bounded_candidate_transformation_check'] is True, 'bounded status')
        check(result['optimize'] == sys.flags.optimize, 'child optimization')
        check(json.loads((out / 'failure.json').read_text(encoding='utf-8')) == result, 'receipt mismatch')
    finally:
        if out.exists():
            (out / 'failure.json').unlink(missing_ok=True)
            out.rmdir()

    # Trigger real filesystem errors through the OS, not fabricated exceptions.
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        occupied = Path(tmp) / 'occupied'
        occupied.write_text('untouched', encoding='utf-8')
        for injection in (
            'Path.mkdir = lambda self: __import__("os").mkdir(target)',
            'Path.write_text = lambda self, *a, **kw: open(target, "w")',
        ):
            with tempfile.TemporaryDirectory(dir=HERE) as name:
                out = Path(name)
            code = ('import runpy, sys; from pathlib import Path; target = sys.argv[3]; ' + injection +
                    '; sys.argv = [sys.argv[1], "--out", sys.argv[2]]; '
                    'runpy.run_path(sys.argv[0], run_name="__main__")')
            # mkdir existing file fails; opening an existing directory for writing fails.
            target = occupied if 'mkdir' in injection else Path(tmp)
            try:
                r = subprocess.run(python + ['-c', code, str(HERE / 'probe.py'), str(out), str(target)], capture_output=True, text=True)
                error(r)
                check(not (out / 'failure.json').exists(), 'misleading receipt after I/O failure')
                check(occupied.read_text(encoding='utf-8') == 'untouched', 'existing file changed')
            finally:
                if out.exists():
                    out.rmdir()
    r = subprocess.run(python + [str(HERE / 'probe.py')], capture_output=True, text=True)
    check(r.returncode == 2 and 'usage:' in r.stderr, 'argparse usage exit')
    print('bounded candidate transformation mutation tests passed; no tree or build')


if __name__ == '__main__':
    main()
