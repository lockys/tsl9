#!/usr/bin/env python3
"""Hash verifier bytes before loading; never execute target code."""
import contextlib, hashlib, io, sys, types
from pathlib import Path
HERE = Path(__file__).resolve().parent
VERIFY_SHA = 'fa61b0b209eed6bcb2993f77dfb5e37b8e27303344e6ab75de8db00fb13427e5'

def load(path):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != VERIFY_SHA: raise ValueError('identity')
    module=types.ModuleType('closure_verifier'); module.__file__=str(path)
    module.SELF_SHA=VERIFY_SHA
    exec(compile(raw,'closure_verifier.py','exec'),module.__dict__)
    return module

def main():
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            module=load(HERE/'verify.py')
        return module.main()
    except Exception:
        print('INCOMPLETE_FAIL_CLOSED: verification failed (details withheld)',file=sys.stderr)
        return 1
if __name__=='__main__': sys.exit(main())
