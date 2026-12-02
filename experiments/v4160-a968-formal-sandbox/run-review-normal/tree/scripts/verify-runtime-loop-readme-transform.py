#!/usr/bin/env python3
"""Check the narrowly defined README redaction and sealed source members; not a proof."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location('runtime_loop_mixed_seal', ROOT / 'scripts/verify-runtime-loop-mixed-seal.py')
mixed = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mixed)

PREFIX = b'--verify-historical --workspace '
OLD_LINE_SHA256 = 'b0212ad5ff6746a866e77021e4d041afbbef5f9fd6cf6bbe7a066bebb837297d'
NEW_LINE = b'--verify-historical --workspace "$env:TSL9_ANALYSIS_WORKSPACE"\n'


def transform(data):
    lines = data.splitlines(keepends=True)
    matches = [i for i, line in enumerate(lines) if line.startswith(PREFIX)]
    if len(matches) != 1:
        raise ValueError('historical command inventory mismatch')
    index = matches[0]
    if len(lines[index]) != 109 or hashlib.sha256(lines[index]).hexdigest() != OLD_LINE_SHA256:
        raise ValueError('historical command identity mismatch')
    lines[index] = NEW_LINE
    return b''.join(lines)


def verify(read, directory):
    # Verify the pinned seal and every historical blob before using the preimage.
    count = mixed.verify(read)
    directory = Path(directory)
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError('invalid source directory')
    # Reject extra entries, including directories and links; never follow member links.
    if {p.name for p in directory.iterdir()} != set(mixed.SOURCES):
        raise ValueError('working directory inventory mismatch')
    for name, provenance in mixed.SOURCES.items():
        path = directory / name
        if path.is_symlink() or not path.is_file():
            raise ValueError('invalid working member')
        historical = read(name, *provenance)
        expected = transform(historical) if name == 'README.md' else historical
        if path.read_bytes() != expected:
            raise ValueError('working member mismatch')
    return count


def main():
    try:
        # Reject symlinked ancestors as well as a symlinked source directory.
        directory = ROOT
        for part in mixed.DIRECTORY.strip('/').split('/'):
            directory = directory / part
            if directory.is_symlink():
                raise ValueError('symlinked source path')
        count = verify(mixed.git_reader(ROOT), directory)
    except (ValueError, KeyError, TypeError, OSError):
        print('FAIL: README transformation or sealed members do not match', file=sys.stderr)
        return 1
    print(json.dumps({'readme_transform_verified': True, 'sealed_members': count,
                      'mixed_historical_sources': True, 'full_proof': False,
                      'original_gate_passed': False, 'hardware_verified': False}))
    return 0


if __name__ == '__main__':
    sys.exit(main())
