#!/usr/bin/env python3
"""Verify a mixed-provenance historical seal using Git objects only."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
DIRECTORY = 'analysis/v4160-runtime-loop-2026-10-21/source/'
OLD = 'f23f6bd2b943da416e3e595cefe407fe52554505'
README_COMMIT = '99de4f9d4da22f0cd28e039e0197defebf48fb72'
SEAL_SHA256 = '3c898051d64296b42a04f06cbead6a4ef8803d33e38287b545e758e0e0c53f46'
# Each pair identifies the commit containing this path and the expected blob at that path.
SOURCES = {
    'final-audit.json': (OLD, '406111d8c2e67d4a3a675b71f2aa78b47dbe6449'),
    'inspect-source.py': (OLD, '02bdf028e167d62e7d561f94b26a853f5566882b'),
    'retained-source.json': (OLD, '2531febf3c17390f34a35731e3b89568c4cc2068'),
    'source-map.json': (OLD, '69cd89a2c96904aff6e91882fac0b9b3568a76bf'),
    'contract.json': (OLD, 'df512df48551004fa52398fde46ed935f92a3867'),
    'README.md': (README_COMMIT, '120f840654062d21bad5246a6d736f01f4089cef'),
}


def git_reader(root):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith('GIT_')}
    env.update(GIT_NO_REPLACE_OBJECTS='1', GIT_OPTIONAL_LOCKS='0', GIT_TERMINAL_PROMPT='0')
    def git(*args):
        result = subprocess.run(['git', '-C', str(root), '--no-replace-objects', *args],
                                env=env, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        if result.returncode:
            raise ValueError('Git object unavailable or invalid')
        return result.stdout
    def read(name, commit, blob):
        if git('cat-file', '-t', commit).strip() != b'commit':
            raise ValueError('source is not a commit')
        spec = commit + ':' + DIRECTORY + name
        if git('rev-parse', '--verify', spec).strip().decode('ascii') != blob:
            raise ValueError('commit/path provenance mismatch: ' + name)
        if git('cat-file', '-t', blob).strip() != b'blob':
            raise ValueError('source is not a blob')
        return git('cat-file', 'blob', blob)
    return read


def verify(read, sources=SOURCES):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError('duplicate seal key')
            result[key] = value
        return result
    raw = read('final-audit.json', *sources['final-audit.json'])
    if hashlib.sha256(raw).hexdigest() != SEAL_SHA256:
        raise ValueError('seal hash mismatch')
    seal = json.loads(raw, object_pairs_hook=unique)
    members = seal['members']
    expected_names = set(sources) - {'final-audit.json'}
    if not isinstance(members, list) or len(members) != len(expected_names):
        raise ValueError('member inventory mismatch')
    seen = set()
    for member in members:
        name = member['path']
        if not isinstance(name, str) or name not in expected_names or name in seen:
            raise ValueError('member inventory mismatch')
        seen.add(name)
        data = read(name, *sources[name])
        if type(member['bytes']) is not int or len(data) != member['bytes'] or hashlib.sha256(data).hexdigest() != member['sha256']:
            raise ValueError('sealed member mismatch: ' + name)
    if seen != expected_names:
        raise ValueError('member inventory mismatch')
    return len(seen)


def main():
    try:
        count = verify(git_reader(ROOT))
    except (ValueError, KeyError, TypeError, OSError) as exc:
        # Never print Git stderr or blob contents.
        print('FAIL: verification failed (' + type(exc).__name__ + ')', file=sys.stderr)
        return 1
    print(json.dumps({'mixed_source_seal_verified': True, 'members': count,
                      'sources': {name: {'commit': pair[0], 'blob': pair[1]} for name, pair in SOURCES.items()},
                      'seal_sha256': SEAL_SHA256, 'single_commit_snapshot': False,
                      'current_proof': False, 'proof_executed': False}))
    return 0


if __name__ == '__main__':
    sys.exit(main())
