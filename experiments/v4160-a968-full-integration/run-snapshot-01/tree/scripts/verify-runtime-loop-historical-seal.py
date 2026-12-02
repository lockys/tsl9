#!/usr/bin/env python3
"""Check the public runtime-loop source seal against Git blobs, without replaying proof."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys

COMMIT = 'f23f6bd2b943da416e3e595cefe407fe52554505'
DIRECTORY = 'analysis/v4160-runtime-loop-2026-10-21/source'
SEAL = DIRECTORY + '/final-audit.json'
SEAL_SHA256 = '3c898051d64296b42a04f06cbead6a4ef8803d33e38287b545e758e0e0c53f46'
ROOT = Path(__file__).resolve().parent.parent


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify(read_blob, read_worktree=None):
    raw = read_blob(SEAL)
    if digest(raw) != SEAL_SHA256:
        raise ValueError('historical seal identity mismatch')
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError('duplicate JSON key')
            result[key] = value
        return result
    seal = json.loads(raw, object_pairs_hook=unique)
    members = seal['members']
    if not isinstance(members, list) or len(members) != 5:
        raise ValueError('unexpected member inventory')
    seen = set()
    for member in members:
        name, size, expected = member['path'], member['bytes'], member['sha256']
        if not isinstance(name, str) or not re.fullmatch(r'[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*', name) or any(p in ('.', '..') for p in PurePosixPath(name).parts) or name in seen:
            raise ValueError('unsafe or duplicate member path')
        seen.add(name)
        if type(size) is not int or size < 0 or not isinstance(expected, str) or not re.fullmatch(r'[0-9a-f]{64}', expected):
            raise ValueError('invalid member metadata')
        path = DIRECTORY + '/' + name
        data = read_blob(path)
        if len(data) != size or digest(data) != expected:
            raise ValueError('historical member mismatch: ' + path)
        if read_worktree is not None and read_worktree(path) != data:
            raise ValueError('working tree differs: ' + path)
    if read_worktree is not None and read_worktree(SEAL) != raw:
        raise ValueError('working tree differs: ' + SEAL)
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
        raise ValueError('not a commit')
    def read(path):
        spec = commit + ':' + path
        if git('cat-file', '-t', spec).strip() != b'blob':
            raise ValueError('not a blob: ' + path)
        return git('cat-file', 'blob', spec)
    return read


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
    parser.add_argument('--require-working-tree-match', action='store_true', help='compare only the seal and named members with the working tree')
    args = parser.parse_args()
    try:
        count = verify(git_reader(ROOT), worktree_reader(ROOT) if args.require_working_tree_match else None)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print('FAIL: ' + str(exc), file=sys.stderr)
        return 1
    print(json.dumps({'historical_snapshot_consistent': True, 'commit': COMMIT, 'seal_sha256': SEAL_SHA256, 'members': count, 'working_tree_members_compared': args.require_working_tree_match, 'current_tree_verified': False, 'original_proof_rerun': False, 'hardware_verified': False}))
    return 0


if __name__ == '__main__':
    sys.exit(main())
