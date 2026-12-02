#!/usr/bin/env python3
"""Bounded, read-only same-path investigation; emit aggregate counts only."""
import collections
import hashlib
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REV = 'b68672237cd1fd58ff6509b3b0f34506a55ce38d'
MAX_COMMITS = 600
MAX_REVISIONS = 600
MAX_BLOB = 50_000_000
ENV = dict(os.environ, GIT_OPTIONAL_LOCKS='0', GIT_NO_REPLACE_OBJECTS='1', GIT_TERMINAL_PROMPT='0')


def git(root, *args):
    return subprocess.run(['git', '-C', root, *args], env=ENV, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, check=True).stdout


def digest(data):
    return hashlib.sha256(data).hexdigest()


def difference(old, current):
    if old == current:
        return 'identical'
    if old.replace(b'\r\n', b'\n') == current.replace(b'\r\n', b'\n'):
        return 'crlf_only'
    return 'other_bytes'


def investigate(root, rev, expected_entries=None):
    if int(git(root, 'rev-list', '--count', rev)) > MAX_COMMITS:
        raise ValueError('commit limit')
    entries = json.loads(git(root, 'show', rev + ':publication-manifest.json'))['files']
    if (expected_entries is not None and len(entries) != expected_entries) or len({e['path'] for e in entries}) != len(entries):
        raise ValueError('inventory')
    tree = {}
    for record in git(root, 'ls-tree', '-r', '-z', '--full-tree', rev).split(b'\0'):
        if record:
            meta, path = record.split(b'\t', 1)
            mode, typ, oid = meta.split()
            tree[path.decode('utf-8')] = (mode, typ, oid.decode())
    proc = subprocess.Popen(['git', '-C', root, 'cat-file', '--batch'], env=ENV,
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    def blob(oid):
        proc.stdin.write((oid + '\n').encode()); proc.stdin.flush()
        header = proc.stdout.readline().split()
        if len(header) != 3 or header[1] != b'blob' or int(header[2]) > MAX_BLOB:
            raise ValueError('invalid blob')
        size = int(header[2])
        data = proc.stdout.read(size)
        if len(data) != size or proc.stdout.read(1) != b'\n':
            raise ValueError('incomplete blob')
        return data
    counts = collections.Counter()
    manifests = {}
    try:
        for entry in entries:
            item = tree.get(entry['path'])
            if not item or item[0] not in (b'100644', b'100755') or item[1] != b'blob':
                counts['snapshot_missing_or_nonregular'] += 1
                continue
            current = blob(item[2])
            if digest(current) != entry['sha256'] or len(current) == entry['bytes']:
                continue
            counts['selected'] += 1
            path = entry['path']
            commits = git(root, 'log', '--full-history', '--format=%H', '-n', str(MAX_REVISIONS + 1), rev, '--', ':(literal)' + path).splitlines()
            if len(commits) > MAX_REVISIONS:
                counts['history_limit'] += 1
                continue
            found = []
            old_manifest_matches = False
            for commit in commits:
                # ls-tree distinguishes absent/deleted paths from Git errors and refuses directories.
                records = git(root, 'ls-tree', '-z', commit.decode(), '--', ':(literal)' + path).split(b'\0')
                records = [r for r in records if r]
                if not records:
                    continue
                if len(records) != 1:
                    raise ValueError('ambiguous path')
                meta, actual = records[0].split(b'\t', 1)
                mode, typ, oid = meta.split()
                if actual.decode('utf-8') != path or mode not in (b'100644', b'100755') or typ != b'blob':
                    raise ValueError('nonregular history')
                old = blob(oid.decode())
                if len(old) == entry['bytes']:
                    found.append(old)
                    c = commit.decode()
                    if c not in manifests:
                        manifest_item = git(root, 'ls-tree', '-z', c, '--', ':(literal)publication-manifest.json')
                        if not manifest_item:
                            manifests[c] = {}
                        else:
                            m = json.loads(git(root, 'show', c + ':publication-manifest.json'))['files']
                            if len({e['path'] for e in m}) != len(m):
                                raise ValueError('duplicate historical manifest path')
                            manifests[c] = {e['path']: e for e in m}
                    historical = manifests[c].get(path)
                    if historical and historical['bytes'] == len(old) and historical['sha256'] == digest(old):
                        old_manifest_matches = True
            if not found:
                counts['not_found_bounded'] += 1
                continue
            counts['found'] += 1
            counts['historical_manifest_matches_candidate' if old_manifest_matches else 'no_matching_manifest_at_candidate_revisions'] += 1
            unique = {digest(data): data for data in found}
            counts['multiple_distinct_candidates' if len(unique) > 1 else 'one_distinct_candidate'] += 1
            # Each category is per path, not per commit; categories may overlap.
            for kind in {difference(data, current) for data in unique.values()}:
                counts['candidate_' + kind] += 1
    finally:
        proc.stdin.close()
        status = proc.wait()
        proc.stdout.close()
        if status != 0:
            raise ValueError('batch failed')
    return dict(counts)


def main():
    result = investigate(ROOT, REV, 3080)
    print(json.dumps({'snapshot': REV, 'counts': result,
                      'scope': 'reachable ancestry, exact path, no renames; 600 commits and revisions; 50MB blobs',
                      'note': 'length matches are candidates; original hashes verified only against manifest at candidate revisions; difference categories overlap',
                      'contents_and_paths_printed': False}, indent=2, sort_keys=True))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, UnicodeError, subprocess.SubprocessError):
        print('FAIL: incomplete bounded investigation; no negative inference', file=sys.stderr)
        sys.exit(1)
