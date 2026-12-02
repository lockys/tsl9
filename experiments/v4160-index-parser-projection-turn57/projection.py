"""Strict, read-only byte-level check of the fixed two-file proposal."""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(r'C:\Users\locky\.agents\reverse-skill')
NAMES = ('skills/scripts/lib/ToolDiscovery.ps1', 'skills/scripts/refresh-tool-index.ps1')
HERE = Path(__file__).resolve().parent
PATCH = HERE.parent / 'v4160-tool-index-crlf-proposal-turn55' / 'proposal.patch'
PINS = {
    NAMES[0]: '90b23fd17680349f6d14053835b6936bbb81e32b103725953e8ceb4654324eda',
    NAMES[1]: '2439a5f12a5bfc1d7daf24e3371bd46773c70518d97359377ef0796379c1d236',
}
PROJECTED = {
    NAMES[0]: '1416d5aa2a712e9f62cf274b77e0b9ed18cd29437ef2c7fed0ac35153444fb72',
    NAMES[1]: 'd77514954ffe63209a058e46d6badfe481e582178b9f6bdf517ed06763b9cd40',
}
PATCH_SHA256 = 'bd8165c4cd22c09318f5ccaff030278c24736d26a2e16d292ed6575c4827596a'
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
    failure = {'passed': False, 'global_passed': False, 'local_apply': False}
    if args or set(paths) != {'helper', 'proposal.patch', *NAMES}:
        return failure
    snapshots, projection, failed = {}, None, False
    try:
        for name, path in paths.items():
            snapshots[name] = read(path)
        if sha(snapshots['proposal.patch']) != PATCH_SHA256 or any(
                sha(snapshots[n]) != PINS[n] for n in NAMES):
            raise ValueError('pin mismatch')
        projection = apply(snapshots['proposal.patch'], {n: snapshots[n] for n in NAMES})
        if set(projection) != set(NAMES) or any(sha(projection[n]) != PROJECTED[n] for n in NAMES):
            raise ValueError('projection mismatch')
        text = {n: projection[n].decode('utf-8-sig', errors='strict') for n in NAMES}
    except Exception:
        failed = True
    finally:
        for name, path in paths.items():
            try:
                if name not in snapshots or read(path) != snapshots[name]:
                    failed = True
            except Exception:
                failed = True
    if failed:
        return failure
    return {'passed': False, 'global_passed': False, 'local_apply': True,
            'before_sha256': {n: sha(snapshots[n]) for n in paths},
            'after_sha256': {n: sha(snapshots[n]) for n in paths},
            'projected_sha256': dict(PROJECTED), 'projection': text}


def main():
    paths = {'helper': Path(__file__).resolve(), 'proposal.patch': PATCH,
             **{n: ROOT / n for n in NAMES}}
    try:
        result = check(paths, sys.argv[1:])
        output = json.dumps(result, ensure_ascii=True, separators=(',', ':'))
    except Exception:
        result = {'local_apply': False}
        output = '{"passed":false,"global_passed":false,"local_apply":false}'
    print(output)
    return 0 if result['local_apply'] else 1


if __name__ == '__main__':
    sys.exit(main())
