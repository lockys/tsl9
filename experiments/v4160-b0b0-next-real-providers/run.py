#!/usr/bin/env python3
"""Pinned, fail-closed entry point for the offline verifier."""
import contextlib, hashlib, io, sys, types
from pathlib import Path

HERE = Path(__file__).resolve().parent
VERIFY_SHA256 = 'aab98b6aca8aad6348673fbc9f94f60fc19313975c8c9487d7ebb59c22fea02e'

def load(path, expected):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError('verifier identity')
    module = types.ModuleType('verified_experiment')
    module.__file__ = str(path)
    exec(compile(raw, str(path), 'exec'), module.__dict__)
    return module

def main():
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            module = load(HERE/'verify.py', VERIFY_SHA256)
        return module.main()
    except Exception:
        print('INCOMPLETE_FAIL_CLOSED: verification failed (details withheld)', file=sys.stderr)
        return 1

if __name__ == '__main__':
    sys.exit(main())
