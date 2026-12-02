#!/usr/bin/env python3
"""Read-only, size-filtered search for the runtime-loop sealed README.

Run from any directory: python -B scripts/search-runtime-loop-readme.py
Scans this repository's Git object database (reachable and unreachable objects)
without replacement objects, and regular files below the repository root,
including nested worktrees and ignored files. Does not follow symlinks or inspect
archive contents. Output identifies filesystem matches by SHA-256 of their
relative path, not by path, to avoid disclosing local names.
"""
import hashlib
import os
from pathlib import Path
import stat
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent.parent
SIZE = 10617
TARGET = '0850bd8a3994bbf2d5d2c455a6586561216692a054355a7e445f1f06d9ed5530'
ENV = dict(os.environ, GIT_NO_REPLACE_OBJECTS='1', GIT_OPTIONAL_LOCKS='0')
TIMEOUT = 300
MAX_FILES = 1000000


def git(*args, input=None):
    return subprocess.run(['git', *args], cwd=ROOT, env=ENV, input=input,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          check=True, timeout=TIMEOUT).stdout


def main():
    errors = 0
    try:
        listing = git('cat-file', '--batch-all-objects', '--batch-check=%(objectname) %(objecttype) %(objectsize)')
        candidates = [line.split()[0] for line in listing.splitlines()
                      if line.split()[1:] == [b'blob', str(SIZE).encode()]]
        print(f'git: objects={len(listing.splitlines())} size-matching-blobs={len(candidates)}')
        # One invocation per candidate avoids parsing untrusted binary batch payloads.
        for oid in candidates:
            data = git('cat-file', 'blob', oid.decode('ascii'))
            if len(data) == SIZE and hashlib.sha256(data).hexdigest() == TARGET:
                print('git match blob=' + oid.decode('ascii'))
    except (subprocess.SubprocessError, OSError, ValueError):
        print('git scan incomplete (command failed or timed out)', file=sys.stderr)
        errors += 1

    files = candidates_fs = matches = 0
    deadline = time.monotonic() + TIMEOUT
    stopped = False
    def onerror(_error):
        nonlocal errors
        errors += 1

    for directory, dirs, names in os.walk(ROOT, followlinks=False, onerror=onerror):
        if time.monotonic() > deadline or files >= MAX_FILES:
            stopped = True
            break
        # Git objects are scanned separately; avoid symlink/junction traversal.
        dirs[:] = [d for d in dirs if d != '.git' and not (Path(directory) / d).is_symlink()]
        for name in names:
            if time.monotonic() > deadline or files >= MAX_FILES:
                stopped = True
                break
            path = Path(directory) / name
            try:
                info = path.lstat()
                if not stat.S_ISREG(info.st_mode):
                    continue
                files += 1
                if info.st_size != SIZE:
                    continue
                candidates_fs += 1
                with path.open('rb') as stream:
                    data = stream.read(SIZE + 1)
                if len(data) == SIZE and hashlib.sha256(data).hexdigest() == TARGET:
                    matches += 1
                    rel = path.relative_to(ROOT).as_posix().encode('utf-8', 'surrogateescape')
                    print('filesystem match relative-path-sha256=' + hashlib.sha256(rel).hexdigest())
            except OSError:
                errors += 1
    if stopped:
        errors += 1
        print('filesystem scan incomplete (limit reached)', file=sys.stderr)
    print(f'filesystem: regular-files={files} size-matching-files={candidates_fs} matches={matches} errors={errors}')
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
