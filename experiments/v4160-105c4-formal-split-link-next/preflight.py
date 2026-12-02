#!/usr/bin/env python3
"""Fail-closed identity preflight; does not invoke the compiler or linker."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PINS = {
    'owner': ('src/native/receive/feature_state_records.c', '19a1c39ee7831f42960454d02393512520c425ea1ad90f9e08b0f8d4e3b32db3'),
    'candidate': ('experiments/v4160-105c4-formal-transform-proof/leaf.c', 'f017d1ac69286547a4dd2e723788a2be870e0b4f181b8c5a38a133681c5efead'),
    'different_candidate': ('experiments/v4160-new-leaf-turn/leaf.c', 'e358a04a1c0d57589107315751ac0daf33cad9c53e104da80a7598da983396ff'),
    'manifest': ('src/source-build-manifest.json', '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739'),
}


def audit(root=ROOT):
    snapshots = {}
    for name, (relative, expected) in PINS.items():
        try:
            digest = hashlib.sha256((root / relative).read_bytes()).hexdigest()
            snapshots[name] = {'path': relative, 'sha256': digest, 'match': digest == expected}
        except OSError as exc:
            snapshots[name] = {'path': relative, 'match': False, 'error': str(exc)}
    return {
        'passed': False,
        'status': 'BLOCKED_UNPINNED_DEPENDENCIES',
        'identity_checks_passed': all(item['match'] for item in snapshots.values()),
        'snapshots': snapshots,
        'blocked': ['formal compiler predefined macros, include search paths and transitive header closure are not pinned',
                    'compiler/linker loaded dependencies and execution environment are not pinned'],
        'compiler_or_linker_executed': False,
        'fresh_split_comparison_performed': False,
    }


if __name__ == '__main__':
    print(json.dumps(audit(), indent=2))
    sys.exit(1)
