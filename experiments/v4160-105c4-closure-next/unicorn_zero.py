#!/usr/bin/env python3
"""Fail-closed availability probe; this is not a differential executor."""
import hashlib
import importlib
import json
import sys
from pathlib import Path

BIN = (Path(__file__).resolve().parents[2] /
       'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin')
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'


def probe(raw):
    if len(raw) != 76800 or hashlib.sha256(raw).hexdigest() != SHA:
        raise ValueError('image identity')
    try:
        unicorn = importlib.import_module('unicorn')
    except ModuleNotFoundError as exc:
        if exc.name != 'unicorn':
            raise
        return {'status': 'UNAVAILABLE', 'reason': 'unicorn not installed for this Python'}
    return {'status': 'INCOMPLETE', 'version': getattr(unicorn, '__version__', 'unknown'),
            'reason': 'availability alone is not RV32IC execution or a differential comparison'}


def main():
    try:
        result = probe(BIN.read_bytes())
    except (OSError, ValueError, ImportError) as exc:
        result = {'status': 'ERROR', 'reason': str(exc)}
    print(json.dumps(result, sort_keys=True))
    return 1  # No complete differential execution can pass this probe.


if __name__ == '__main__':
    sys.exit(main())
