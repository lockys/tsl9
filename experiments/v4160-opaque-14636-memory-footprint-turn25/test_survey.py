import contextlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

script = Path(__file__).with_name('survey.py')


def mocked_cases():
    spec = importlib.util.spec_from_file_location('survey', script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    source = module.SOURCE.read_bytes()
    original_read = Path.read_bytes
    missing = FileNotFoundError('mock missing source')
    for reads, expected in (([missing, missing], 'source pre-pin'),
                            ([source, missing], 'posthash mismatch'),
                            ([source, source + b' \n'], 'posthash mismatch'),
                            ([source + b' \n', source + b' \n'], 'source pre-pin')):
        values = iter(reads)

        def read_bytes(path):
            if path == module.SOURCE:
                value = next(values)
                if isinstance(value, Exception):
                    raise value
                return value
            return original_read(path)

        output = io.StringIO()
        with patch.object(Path, 'read_bytes', read_bytes), contextlib.redirect_stdout(output):
            code = module.main()
        report = json.loads(output.getvalue())
        if code != 1 or report != {'bounded_passed': False, 'passed': False, 'error': expected}:
            raise RuntimeError((code, report))
        if next(values, None) is not None:
            raise RuntimeError('source was not read twice')


if '--mock' in sys.argv:
    mocked_cases()
    raise SystemExit(0)

for flags in ([], ['-O']):
    p = subprocess.run([sys.executable, '-B', *flags, str(script)], capture_output=True, text=True)
    if p.returncode != 1:
        raise RuntimeError((p.returncode, p.stdout, p.stderr))
    report = json.loads(p.stdout)
    if report.get('passed') is not False or report.get('bounded_passed') is not True:
        raise RuntimeError(report)
    if len(report['instructions']) != 14 or len(report['memory']) != 6 or report['mutation_cases'] != 6:
        raise RuntimeError(report)
    p = subprocess.run([sys.executable, '-B', *flags, __file__, '--mock'], capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError((p.returncode, p.stdout, p.stderr))
print('normal and -O: bounded checks and source failure cases pass, global false, exit 1')
