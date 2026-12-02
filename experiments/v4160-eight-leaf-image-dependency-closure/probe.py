"""Narrow trusted-code experiment; not a sandbox and never invokes the image probe."""
import hashlib
import os
from pathlib import Path
import stat

ROOT = Path(__file__).absolute().parents[2]
SCRIPT = ROOT / 'scripts/verify-tx-branch-images.py'
PIN = '6b0954f381c8cfa2b81f8c7f9c25d04ffaafd7327d24cf2e2de9b2bc77f268a8'


def snapshot(path):
    path = Path(path).absolute()
    for item in reversed((path, *path.parents)):
        info = item.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
            raise ValueError('symlink/reparse')
        if item != path and not stat.S_ISDIR(info.st_mode):
            raise ValueError('not directory')
    if not stat.S_ISREG(info.st_mode):
        raise ValueError('not regular file')
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != PIN:
        raise ValueError('script pin mismatch')
    return data


def branch_check(data, ref, candidate):
    # The real checker receives slices of bytes images for both arguments.
    # Reject subclasses too, before hashing or executing any verified code.
    if type(data) is not bytes or type(ref) is not bytes or type(candidate) is not bytes:
        raise TypeError('data, ref and candidate must be exact bytes')
    if hashlib.sha256(data).hexdigest() != PIN:
        raise ValueError('script pin mismatch')
    # Exact known local script only. __name__ prevents its CLI, with no path import.
    namespace = {'__name__': '_pinned_branch_checker'}
    exec(compile(data, '<pinned-branch-checker>', 'exec'), namespace)
    checker = namespace.get('check_branches')
    if not callable(checker):
        raise ValueError('missing callable check_branches')
    checker(ref, candidate)
    return 'branch check passed'


def main():
    data = snapshot(SCRIPT)
    print(branch_check(data, bytes.fromhex('63618504'), bytes.fromhex('637f8500')))


if __name__ == '__main__':
    main()
