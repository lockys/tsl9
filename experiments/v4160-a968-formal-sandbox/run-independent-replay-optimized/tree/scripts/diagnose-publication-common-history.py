#!/usr/bin/env python3
"""Compare a single historical manifest and tree, emitting aggregate counts only."""
import collections
import hashlib
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SNAPSHOT = 'b68672237cd1fd58ff6509b3b0f34506a55ce38d'
CANDIDATE = 'e3406c69dc76db553eec685f4b9fa2fafa344646'
ENV = dict(os.environ, GIT_OPTIONAL_LOCKS='0', GIT_NO_REPLACE_OBJECTS='1', GIT_TERMINAL_PROMPT='0')
MAX_BLOB = 50_000_000


def git(root, *args):
    return subprocess.run(['git', '-C', root, *args], env=ENV, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, check=True).stdout


def tree(root, rev):
    result = {}
    for record in git(root, 'ls-tree', '-r', '-z', '--full-tree', rev).split(b'\0'):
        if record:
            meta, path = record.split(b'\t', 1)
            mode, typ, oid = meta.split()
            result[path.decode('utf-8')] = (mode, typ, oid.decode())
    return result


def manifest(data):
    entries = json.loads(data)['files']
    result = {}
    for entry in entries:
        path, size, sha = entry['path'], entry['bytes'], entry['sha256']
        if not isinstance(path, str) or path in result or type(size) is not int or size < 0 or not isinstance(sha, str) or len(sha) != 64 or any(c not in '0123456789abcdef' for c in sha):
            raise ValueError('invalid manifest')
        result[path] = entry
    return result


def investigate(root, snapshot, candidate, expected_entries=None):
    # Verify ancestry rather than combining unrelated historical observations.
    git(root, 'merge-base', '--is-ancestor', candidate, snapshot)
    trees = [tree(root, snapshot), tree(root, candidate)]
    proc = subprocess.Popen(['git', '-C', root, 'cat-file', '--batch'], env=ENV,
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    cache = {}
    def content(item):
        if not item or item[0] not in (b'100644', b'100755') or item[1] != b'blob':
            return None
        oid = item[2]
        if oid not in cache:
            proc.stdin.write((oid + '\n').encode()); proc.stdin.flush()
            header = proc.stdout.readline().split()
            if len(header) != 3 or header[1] != b'blob' or int(header[2]) > MAX_BLOB:
                raise ValueError('invalid blob')
            size = int(header[2]); data = proc.stdout.read(size)
            if len(data) != size or proc.stdout.read(1) != b'\n':
                raise ValueError('incomplete blob')
            cache[oid] = (len(data), hashlib.sha256(data).hexdigest())
        return cache[oid]
    try:
        manifests = []
        for rev in (snapshot, candidate):
            raw = git(root, 'show', rev + ':publication-manifest.json')
            if len(raw) > MAX_BLOB:
                raise ValueError('manifest limit')
            manifests.append(manifest(raw))
        current, historic = manifests
        if expected_entries is not None and len(current) != expected_entries:
            raise ValueError('inventory')
        counts = collections.Counter()
        for path, entry in current.items():
            actual = content(trees[0].get(path))
            if actual is None:
                counts['snapshot_missing_or_nonregular'] += 1
                continue
            if actual[1] != entry['sha256'] or actual[0] == entry['bytes']:
                continue
            counts['selected'] += 1
            old_entry = historic.get(path)
            if old_entry is None:
                counts['selected_missing_historical_entry'] += 1
                continue
            old_actual = content(trees[1].get(path))
            if old_actual is None:
                counts['selected_missing_historical_blob'] += 1
                continue
            if (old_entry['bytes'], old_entry['sha256']) != old_actual:
                counts['selected_historical_entry_mismatch'] += 1
                continue
            if old_actual[0] != entry['bytes']:
                counts['selected_historical_length_mismatch'] += 1
                continue
            counts['selected_verified'] += 1
        for path, entry in historic.items():
            actual = content(trees[1].get(path))
            if actual is None:
                counts['historical_missing_or_nonregular'] += 1
            elif actual == (entry['bytes'], entry['sha256']):
                counts['historical_exact'] += 1
            else:
                counts['historical_mismatch'] += 1
        counts['historical_entries'] = len(historic)
        return dict(counts)
    finally:
        proc.stdin.close()
        status = proc.wait()
        proc.stdout.close()
        if status:
            raise ValueError('batch failed')


def main():
    result = investigate(ROOT, SNAPSHOT, CANDIDATE, 3080)
    print(json.dumps({'snapshot': SNAPSHOT, 'candidate': CANDIDATE, 'counts': result,
                      'contents_paths_and_hashes_printed': False}, indent=2, sort_keys=True))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, UnicodeError, subprocess.SubprocessError):
        print('FAIL: incomplete investigation; no negative inference', file=sys.stderr)
        sys.exit(1)
