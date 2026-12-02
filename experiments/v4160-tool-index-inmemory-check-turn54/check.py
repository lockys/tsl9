"""Bounded, byte-exact unified-diff checker; never writes its inputs or projections."""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(r'C:\Users\locky\.agents\reverse-skill')
NAMES = ('skills/scripts/lib/ToolDiscovery.ps1', 'skills/scripts/refresh-tool-index.ps1')
PATCH = Path(__file__).resolve().parent.parent / 'v4160-tool-index-proposal-turn52' / 'proposal.patch'
MAX_BYTES = 1024 * 1024
MAX_LINES = 20000
MAX_HUNKS = 200
HEADER = re.compile(rb'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@\n\Z')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_bounded(path):
    with path.open('rb') as f:
        data = f.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError('input exceeds byte limit')
    return data


def lines(data):
    result = data.splitlines(keepends=True)
    if len(result) > MAX_LINES:
        raise ValueError('line limit exceeded')
    # Only LF-terminated records; CR is preserved as a byte, never normalized.
    if b''.join(result) != data or any(not x.endswith(b'\n') or b'\n' in x[:-1] for x in result):
        raise ValueError('unsupported line endings or unterminated line')
    return result


def apply(patch, originals):
    p = lines(patch)
    i = 0
    seen = set()
    projected = {}
    hunks = 0
    while i < len(p):
        if not p[i].startswith(b'--- a/') or not p[i].endswith(b'\n'):
            raise ValueError(f'line {i+1}: expected old file header')
        try:
            name = p[i][6:-1].decode('ascii')
        except UnicodeDecodeError:
            raise ValueError(f'line {i+1}: non-ASCII path')
        if name not in originals:
            raise ValueError(f'line {i+1}: unknown path {name!r}')
        if name in seen:
            raise ValueError(f'line {i+1}: duplicate path {name}')
        seen.add(name)
        i += 1
        if i >= len(p) or p[i] != b'+++ b/' + name.encode('ascii') + b'\n':
            raise ValueError(f'line {i+1}: mismatched new path')
        i += 1
        source = lines(originals[name])
        out = []
        cursor = 0
        file_hunks = 0
        while i < len(p) and not p[i].startswith(b'--- a/'):
            match = HEADER.fullmatch(p[i])
            if not match:
                raise ValueError(f'line {i+1}: unsupported or malformed hunk header')
            old_start, old_count, new_start, new_count = (int(x) if x is not None else 1 for x in match.groups())
            if any(x > MAX_LINES for x in (old_start, old_count, new_start, new_count)):
                raise ValueError(f'line {i+1}: hunk range limit exceeded')
            if (old_count and not old_start) or (new_count and not new_start):
                raise ValueError(f'line {i+1}: invalid hunk start')
            old_index = old_start - 1 if old_count else old_start
            new_index = new_start - 1 if new_count else new_start
            if old_index < cursor or old_index > len(source):
                raise ValueError(f'line {i+1}: overlapping or out-of-range hunk')
            out.extend(source[cursor:old_index])
            if new_index != len(out):
                raise ValueError(f'line {i+1}: inconsistent new hunk position')
            cursor = old_index
            i += 1
            hunks += 1
            file_hunks += 1
            if hunks > MAX_HUNKS:
                raise ValueError('hunk limit exceeded')
            body = []
            actual_old = actual_new = 0
            while actual_old < old_count or actual_new < new_count:
                if i >= len(p) or p[i][:1] not in (b' ', b'+', b'-'):
                    raise ValueError(f'line {i+1}: hunk body underrun')
                record = p[i]
                actual_old += record[:1] != b'+'
                actual_new += record[:1] != b'-'
                if actual_old > old_count or actual_new > new_count:
                    raise ValueError(f'line {i+1}: malformed hunk counts')
                body.append(record)
                i += 1
            if not body:
                raise ValueError(f'line {i+1}: empty hunk')
            for record in body:
                op, text = record[:1], record[1:]
                if op != b'+':
                    if cursor >= len(source) or source[cursor] != text:
                        raise ValueError(f'{name}: exact context mismatch at original line {cursor+1} (no BOM or line-ending normalization)')
                    cursor += 1
                if op != b'-':
                    out.append(text)
        if not file_hunks:
            raise ValueError(f'{name}: no hunks')
        out.extend(source[cursor:])
        projected[name] = b''.join(out)
    if seen != set(originals):
        raise ValueError(f'missing paths: {sorted(set(originals) - seen)}')
    return projected


def characteristics(data):
    return {'sha256': digest(data), 'bytes': len(data), 'utf8_bom': data.startswith(b'\xef\xbb\xbf'),
            'crlf_count': data.count(b'\r\n'), 'lf_count': data.count(b'\n'), 'bare_cr_count': data.count(b'\r') - data.count(b'\r\n')}


def selftest():
    name = 'x'
    base = {name: b'a\nb\n'}
    good = b'--- a/x\n+++ b/x\n@@ -1,2 +1,2 @@\n a\n-b\n+c\n'
    assert apply(good, base)[name] == b'a\nc\n'
    header_like = b'--- a/x\n+++ b/x\n@@ -1 +1 @@\n--- a/\n+++ b/\n'
    assert apply(header_like, {name: b'-- a/\n'})[name] == b'++ b/\n'
    bad_cases = [good + good, good.replace(b'-b\n', b'-missing\n'),
                 good.replace(b'-b\n', b''), good.replace(b'-b\n', b'-b\n-b\n'),
                 good.replace(b' a\n', b' z\n'), good.replace(b'a/x', b'a/y', 1),
                 good.replace(b' a\n', b' a\r\n'), good.replace(b' a\n', b' \xef\xbb\xbfa\n')]
    for case in bad_cases:
        try:
            apply(case, base)
        except ValueError:
            continue
        raise AssertionError('invalid patch accepted')
    try:
        apply(b'', base)
    except ValueError:
        return len(bad_cases) + 3
    raise AssertionError('missing path accepted')


def main():
    paths = {'proposal.patch': PATCH, **{n: ROOT / n for n in NAMES}}
    report = {'passed': False, 'local_apply': False, 'normalization': 'none; byte-exact LF records, CR and BOM preserved',
              'limits': {'bytes_per_input': MAX_BYTES, 'lines_per_input': MAX_LINES, 'hunks': MAX_HUNKS},
              'before': {}, 'after': {}, 'projected_sha256': None, 'errors': []}
    snapshots = {}
    projections = None
    if len(sys.argv) != 1:
        report['errors'].append('no command-line arguments supported')
    try:
        for name, path in paths.items():
            try:
                snapshots[name] = read_bounded(path)
                report['before'][name] = characteristics(snapshots[name])
            except (OSError, ValueError) as exc:
                report['errors'].append(f'before {name}: {exc}')
        try:
            report['synthetic_tests_passed'] = selftest()
        except (AssertionError, ValueError) as exc:
            report['errors'].append(f'synthetic tests: {exc}')
        if len(snapshots) == len(paths):
            try:
                projections = apply(snapshots['proposal.patch'], {n: snapshots[n] for n in NAMES})
            except ValueError as exc:
                report['errors'].append(f'actual patch: {exc}')
    finally:
        for name, path in paths.items():
            try:
                report['after'][name] = characteristics(read_bounded(path))
                if name in report['before'] and report['after'][name]['sha256'] != report['before'][name]['sha256']:
                    report['errors'].append(f'input changed during check: {name}')
            except (OSError, ValueError) as exc:
                report['errors'].append(f'after {name}: {exc}')
    if projections is not None and not report['errors']:
        report['projected_sha256'] = {n: digest(projections[n]) for n in NAMES}
        report['local_apply'] = True
        report['passed'] = True
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
