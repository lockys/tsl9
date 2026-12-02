#!/usr/bin/env python3
"""Verify one public derived seal from its Git commit; never check out files."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys

COMMIT = 'f23f6bd2b943da416e3e595cefe407fe52554505'
DIRECTORY = 'analysis/v4160-register-contract-2026-10-22/abi-review'
SEAL_SHA256 = 'c234e40107ae5358b0ce4bb7d85f5b486b3efda5480b8e57718d75f768db9ec4'
ROOT = Path(__file__).resolve().parent.parent


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify(read_blob, compare_worktree=None):
    raw = read_blob(DIRECTORY + '/seal.json')
    if digest(raw) != SEAL_SHA256:
        raise ValueError('historical seal identity mismatch')
    def unique(pairs):
        result = {}
        for k, v in pairs:
            if k in result:
                raise ValueError('duplicate JSON key')
            result[k] = v
        return result
    seal = json.loads(raw, object_pairs_hook=unique)
    members = seal['members']
    if not isinstance(members, dict) or len(members) != 25:
        raise ValueError('unexpected member inventory')
    for name, expected in members.items():
        if not isinstance(name, str) or not re.fullmatch(r'[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*', name) or any(p in ('.', '..') for p in PurePosixPath(name).parts):
            raise ValueError('unsafe member path')
        if not isinstance(expected, str) or not re.fullmatch(r'[0-9a-f]{64}', expected):
            raise ValueError('invalid member digest')
        path = DIRECTORY + '/' + name
        data = read_blob(path)
        if digest(data) != expected:
            raise ValueError('historical member mismatch: ' + path)
        if compare_worktree is not None and compare_worktree(path) != data:
            raise ValueError('working tree differs: ' + path)
    if compare_worktree is not None and compare_worktree(DIRECTORY + '/seal.json') != raw:
        raise ValueError('working tree differs: seal.json')
    return len(members)


def git_reader(root, commit=COMMIT):
    if not re.fullmatch(r'[0-9a-f]{40}', commit):
        raise ValueError('expected full commit ID')
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith('GIT_')}
    env.update(GIT_NO_REPLACE_OBJECTS='1', GIT_OPTIONAL_LOCKS='0', GIT_TERMINAL_PROMPT='0')
    def git(*args):
        result = subprocess.run(['git', '-C', str(root), '--no-replace-objects', *args], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if result.returncode:
            raise ValueError('git read failed: ' + result.stderr.decode(errors='replace').strip())
        return result.stdout
    if git('cat-file', '-t', commit).strip() != b'commit':
        raise ValueError('missing commit')
    def read_blob(path):
        spec = commit + ':' + path
        if git('cat-file', '-t', spec).strip() != b'blob':
            raise ValueError('not a blob: ' + path)
        return git('cat-file', 'blob', spec)
    return read_blob


def worktree_reader(root):
    def read(path):
        current = root
        for part in PurePosixPath(path).parts:
            current = current / part
            if current.is_symlink():
                raise ValueError('working tree symlink: ' + path)
        try:
            return current.read_bytes()
        except OSError as exc:
            raise ValueError('working tree unreadable: ' + path) from exc
    return read


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--require-working-tree-match', action='store_true', help='also require exact working-tree bytes for the sealed members')
    args = parser.parse_args()
    try:
        count = verify(git_reader(ROOT), worktree_reader(ROOT) if args.require_working_tree_match else None)
    except (ValueError, KeyError, OSError) as exc:
        print('FAIL: ' + str(exc), file=sys.stderr)
        return 1
    print(json.dumps({'passed': True, 'commit': COMMIT, 'seal_sha256': SEAL_SHA256, 'members': count, 'historical_snapshot_only': not args.require_working_tree_match, 'working_tree_members_compared': args.require_working_tree_match, 'current_tree_verified': False, 'hardware_verified': False}))
    return 0


if __name__ == '__main__':
    sys.exit(main())
