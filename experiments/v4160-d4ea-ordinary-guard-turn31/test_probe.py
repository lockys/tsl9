import contextlib
import importlib.util
import io
import json
import subprocess
import sys
from pathlib import Path

path = Path(__file__).with_name('probe.py')
spec = importlib.util.spec_from_file_location('probe', path)
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)
data = p.snapshot()
for name, pin in p.PINS.items():
    if p.digest(data[name]) != pin:
        raise RuntimeError('pin mismatch: ' + name)
baseline = p.analyze(data)

# Mutate actual policy bytes, bypassing outer pins; compare against fixed AST templates.
for old, new in [
    (b"sha(dest) == item['sha256']", b"sha(dest) != item['sha256']"),
    (b"dest.read_bytes() == expected.encode('utf-8')", b"dest.read_bytes() != expected.encode('utf-8')"),
    (b"expected.count(old) == 1", b"expected.count(old) != 1"),
    (b"sha(ROOT / unit['origin_unit']) == unit['origin_unit_sha256']", b"sha(ROOT / unit['origin_unit']) != unit['origin_unit_sha256']"),
    (b"for old, new in item['replacements']:", b"for new, old in item['replacements']:"),
    (b"        need(dest.read_bytes() == expected.encode('utf-8'), 'Exact recorded adaptations: ' + item['destination'])\n", b'')]:
    if data[p.GUARD].count(old) != 1:
        raise RuntimeError('mutation not unique')
    changed = dict(data)
    changed[p.GUARD] = data[p.GUARD].replace(old, new, 1)
    try:
        p.analyze(changed)
    except ValueError:
        pass
    else:
        raise RuntimeError('policy mutation accepted: ' + repr(old))

# Independent manifest/source invariants, without relying on policy extraction or pins.
for key in ('sha256', 'origin_sha256', 'replacements'):
    m = json.loads(data[p.MAN])
    f = next(x for x in m['files'] if x['destination'] == p.SRC)
    f[key] = ['bad'] if key == 'replacements' else 'bad'
    changed = dict(data, **{p.MAN: json.dumps(m).encode()})
    try:
        p.analyze(changed)
    except ValueError:
        pass
    else:
        raise RuntimeError('manifest mutation accepted: ' + key)
changed = dict(data, **{p.SRC: data[p.SRC] + b'\n'})
try:
    p.analyze(changed)
except ValueError:
    pass
else:
    raise RuntimeError('source mutation accepted')

# Simulate a late failure in memory: evidence must not leak from successful analysis.
original = p.snapshot
calls = [0]
def unstable():
    calls[0] += 1
    if calls[0] == 1:
        return data
    return dict(data, **{p.SRC: data[p.SRC] + b'x'})
p.snapshot = unstable
out = io.StringIO()
with contextlib.redirect_stdout(out):
    code = p.main()
p.snapshot = original
report = json.loads(out.getvalue())
if code != 1 or report['evidence'] is not None or report['prepost_sha256']['identical']:
    raise RuntimeError('partial evidence on failure')

# Every input is attempted in both phases, even when a read fails.  Exception
# details must not expose host paths or other OS-provided information.
original_read = Path.read_bytes
for phase in (0, 1):
    for missing_path in p.PINS:
        for exception, status in ((FileNotFoundError, 'missing'), (PermissionError, 'read-error')):
            attempted = []
            def failing_read(self):
                name = self.relative_to(p.ROOT).as_posix()
                current_phase = len(attempted) // len(p.PINS)
                attempted.append(name)
                if current_phase == phase and name == missing_path:
                    raise exception('sensitive host detail')
                return original_read(self)
            Path.read_bytes = failing_read
            try:
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    code = p.main()
            finally:
                Path.read_bytes = original_read
            report = json.loads(out.getvalue())
            expected = dict(p.hashes(data), **{missing_path: status})
            snapshots = report['prepost_sha256']
            bad_phase = 'before' if phase == 0 else 'after'
            good_phase = 'after' if phase == 0 else 'before'
            error = ('pre' if phase == 0 else 'post') + '-read: ' + missing_path + ': ' + status
            if (attempted != list(p.PINS) * 2 or code != 1 or report['passed'] is not False
                    or report['model_complete'] is not False or report['evidence'] is not None
                    or snapshots[bad_phase] != expected or snapshots[good_phase] != p.hashes(data)
                    or snapshots['identical'] is not False or report.get('error') != error):
                raise RuntimeError('read failure report mismatch: ' + repr((phase, missing_path, status, report)))

for opt in ([], ['-O']):
    run = subprocess.run([sys.executable, *opt, '-B', str(path)], capture_output=True, text=True)
    report = json.loads(run.stdout)
    if run.returncode != 1 or report['passed'] is not False or report['model_complete'] is not False or report['evidence'] != baseline or not report['prepost_sha256']['identical']:
        raise RuntimeError('CLI mismatch: ' + run.stderr)
    if report['prepost_sha256']['before'] != p.hashes(data) or report['prepost_sha256']['after'] != p.hashes(data):
        raise RuntimeError('hash snapshot mismatch')
if p.snapshot() != data:
    raise RuntimeError('inputs changed')
print('ok: actual-policy mutations, independent invariants, failure atomicity, normal/-O CLI')
