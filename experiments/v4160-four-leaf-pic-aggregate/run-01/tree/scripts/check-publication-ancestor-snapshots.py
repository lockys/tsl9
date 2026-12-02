#!/usr/bin/env python3
"""Read only Git objects; report aggregate consistency for five historical snapshots."""
import collections
import hashlib
import importlib.util
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location('history', os.path.join(ROOT, 'scripts', 'diagnose-publication-common-history.py'))
history = importlib.util.module_from_spec(spec)
spec.loader.exec_module(history)
ANCHOR = 'e3406c69dc76db553eec685f4b9fa2fafa344646'
CANDIDATES = ('a812ae142ef01df7090bee63a164ef2ddc69a7b9', '59763ac20e09b997945a0a662059e4ff858e72ce', '90fad38a5440478b15f1f84b0e3de2cbf702e10b', 'aff3f10bda76ebaf39d57f904663b5d766f567ee', '2f15d25bee22c1c192e2cf9c8bdf545116c29236')


def compare(entries, tree, content, expected):
    if len(entries) != expected:
        raise ValueError('inventory')
    counts = collections.Counter(entries=len(entries))
    for path, entry in entries.items():
        if not path or path.startswith('/') or '\\' in path or any(part in ('', '.', '..') for part in path.split('/')):
            raise ValueError('invalid path')
        item = tree.get(path)
        if not item:
            counts['missing'] += 1
        elif item[0] not in (b'100644', b'100755') or item[1] != b'blob':
            counts['nonregular'] += 1
        else:
            size, sha = content(item[2])
            length_ok = size == entry['bytes']
            hash_ok = sha == entry['sha256']
            counts['length_mismatch'] += not length_ok
            counts['hash_mismatch'] += not hash_ok
            counts['exact'] += length_ok and hash_ok
    for key in ('missing', 'nonregular', 'length_mismatch', 'hash_mismatch', 'exact'):
        counts[key] += 0
    return dict(counts)


def investigate(root, candidate, anchor, expected=3080):
    history.git(root, 'merge-base', '--is-ancestor', candidate, anchor)
    tree = history.tree(root, candidate)
    manifest_item = tree.get('publication-manifest.json')
    if not manifest_item or manifest_item[0] not in (b'100644', b'100755') or manifest_item[1] != b'blob':
        raise ValueError('manifest missing or nonregular')
    proc = subprocess.Popen(['git', '-C', root, 'cat-file', '--batch'], env=history.ENV,
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    cache = {}
    def read(oid):
        proc.stdin.write((oid + '\n').encode()); proc.stdin.flush()
        header = proc.stdout.readline().split()
        if len(header) != 3 or header[0].decode() != oid or header[1] != b'blob':
            raise ValueError('invalid blob')
        size = int(header[2])
        if size < 0 or size > history.MAX_BLOB:
            raise ValueError('blob limit')
        data = proc.stdout.read(size)
        if len(data) != size or proc.stdout.read(1) != b'\n':
            raise ValueError('incomplete blob')
        return data
    try:
        entries = history.manifest(read(manifest_item[2]))
        def content(oid):
            if oid not in cache:
                data = read(oid)
                cache[oid] = len(data), hashlib.sha256(data).hexdigest()
            return cache[oid]
        return compare(entries, tree, content, expected)
    finally:
        proc.stdin.close()
        status = proc.wait()
        proc.stdout.close()
        if status:
            raise ValueError('batch failed')


def main():
    results = {candidate: investigate(ROOT, candidate, ANCHOR) for candidate in CANDIDATES}
    print(json.dumps({'results': results, 'paths_contents_hashes_printed': False}, indent=2))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, UnicodeError, subprocess.SubprocessError):
        print('FAIL: incomplete investigation; no negative inference', file=sys.stderr)
        sys.exit(1)
