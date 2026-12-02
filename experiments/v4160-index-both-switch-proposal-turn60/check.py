"""Strict, read-only byte-level check of the fixed two-file proposal."""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(r'C:\Users\locky\.agents\reverse-skill')
NAMES = ('skills/scripts/lib/ToolDiscovery.ps1', 'skills/scripts/refresh-tool-index.ps1')
HERE = Path(__file__).resolve().parent
PATCH = HERE / 'proposal.patch'
PATCH_SHA256 = '6f9432fb7dd4637edf86d66e48e5e6f0f1f2fef8d2f8dfae6860a5d6e1d8e015'
CONTROL = HERE.parent / 'v4160-tool-index-crlf-proposal-turn55' / 'proposal.patch'
CONTROL_SHA256 = 'bd8165c4cd22c09318f5ccaff030278c24736d26a2e16d292ed6575c4827596a'
OLD = b'+if ($NoVersion) {\r\n'
NEW = b'+if ($NoVersion -or $NoCapabilityProbes) {\r\n'
HEADER = re.compile(rb'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@\n\Z')
LIMIT = 1024 * 1024


def records(data):
    if len(data) > LIMIT or (data and not data.endswith(b'\n')):
        raise ValueError('size limit or unterminated line')
    result = [x + b'\n' for x in data.split(b'\n')[:-1]]
    if len(result) > 20000:
        raise ValueError('line limit')
    return result


def apply(patch, originals):
    p = records(patch)
    seen, result, i, total = set(), {}, 0, 0
    while i < len(p):
        if not p[i].startswith(b'--- a/'):
            raise ValueError(f'patch line {i+1}: expected file header')
        try:
            name = p[i][6:-1].decode('ascii')
        except UnicodeError as exc:
            raise ValueError('invalid path') from exc
        if name not in originals or name in seen:
            raise ValueError('unknown or duplicate path')
        seen.add(name)
        i += 1
        if i >= len(p) or p[i] != b'+++ b/' + name.encode('ascii') + b'\n':
            raise ValueError('mismatched path')
        i += 1
        source, out, cursor, count = records(originals[name]), [], 0, 0
        while i < len(p) and not p[i].startswith(b'--- a/'):
            m = HEADER.fullmatch(p[i])
            if not m:
                raise ValueError(f'patch line {i+1}: invalid hunk header')
            a, ac, b, bc = (int(x) if x is not None else 1 for x in m.groups())
            if max(a, ac, b, bc) > 20000 or (ac and not a) or (bc and not b):
                raise ValueError('invalid hunk range')
            pos, newpos = (a - 1 if ac else a), (b - 1 if bc else b)
            if pos < cursor or pos > len(source):
                raise ValueError('overlapping or out-of-range hunk')
            out.extend(source[cursor:pos])
            if newpos != len(out):
                raise ValueError('new position mismatch')
            cursor = pos
            i += 1
            count += 1
            total += 1
            if total > 200:
                raise ValueError('hunk limit')
            oldn = newn = 0
            while oldn < ac or newn < bc:
                if i >= len(p) or p[i][:1] not in (b' ', b'-', b'+'):
                    raise ValueError(f'patch line {i+1}: hunk underrun')
                op, text = p[i][:1], p[i][1:]
                oldn += op != b'+'
                newn += op != b'-'
                if oldn > ac or newn > bc:
                    raise ValueError('hunk count mismatch')
                if op != b'+':
                    if cursor >= len(source) or source[cursor] != text:
                        raise ValueError(f'{name}: exact mismatch at original line {cursor+1}')
                    cursor += 1
                if op != b'-':
                    out.append(text)
                i += 1
            if not (ac or bc):
                raise ValueError('empty hunk')
        if not count:
            raise ValueError('file without hunks')
        out.extend(source[cursor:])
        result[name] = b''.join(out)
    if seen != set(originals):
        raise ValueError('missing file')
    return result


def read(path):
    with path.open('rb') as f:
        data = f.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError('size limit')
    return data


def sha(data):
    return hashlib.sha256(data).hexdigest()


def check(paths, args=()):
    report = {'passed': False, 'global_passed': False, 'local_apply': False, 'errors': []}
    if args:
        report['errors'].append('arguments not supported')
    snapshots, projection = {}, None
    before = {name: None for name in paths}
    after_hashes = {name: None for name in paths}
    report['before'], report['after'] = before, after_hashes
    try:
        for name, path in paths.items():
            try:
                snapshots[name] = read(path)
                before[name] = sha(snapshots[name])
            except (OSError, ValueError):
                report['errors'].append('input unreadable or too large')
        if len(snapshots) == len(paths):
            try:
                control = snapshots['control.patch']
                proposal = snapshots['proposal.patch']
                if (sha(control) != CONTROL_SHA256 or sha(proposal) != PATCH_SHA256
                        or control.count(OLD) != 1 or proposal.count(NEW) != 1
                        or control.replace(OLD, NEW) != proposal):
                    raise ValueError('proposal derivation mismatch')
                originals = {n: snapshots[n] for n in NAMES}
                projected_control = apply(control, originals)
                projection = apply(proposal, originals)
                refresh = NAMES[1]
                old = OLD[1:]
                new = NEW[1:]
                if (projected_control[refresh].count(old) != 1
                        or projected_control[refresh].replace(old, new) != projection[refresh]
                        or projected_control[NAMES[0]] != projection[NAMES[0]]):
                    raise ValueError('projected difference mismatch')
            except ValueError:
                report['errors'].append('proposal verification or application failed')
    finally:
        for name, path in paths.items():
            try:
                after = read(path)
                after_hashes[name] = sha(after)
                if name not in snapshots or after != snapshots[name]:
                    report['errors'].append('input changed or unreadable before')
            except (OSError, ValueError):
                report['errors'].append('input unreadable or too large')
    if projection is not None and not report['errors']:
        report['local_apply'] = True
        report['projected_sha256'] = {n: sha(projection[n]) for n in NAMES}
    return report


def main():
    paths = {'proposal.patch': PATCH, 'control.patch': CONTROL, **{n: ROOT / n for n in NAMES}}
    print(json.dumps(check(paths, sys.argv[1:]), indent=2, ensure_ascii=False))
    return 1  # Textual applicability is never global success.


if __name__ == '__main__':
    sys.exit(main())
