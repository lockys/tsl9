#!/usr/bin/env python3
"""Fail-closed preliminary input snapshot; not yet a compilation experiment."""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
NDK = Path.home() / 'AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64'
INPUTS = {
    'receipt': (ROOT / 'experiments/tsl9-feature-state-records/build/native-v1/measurement.json', '60ad17d54a1a916c82c3a8145d29eb79363db703709a350b4d4178b5757efc26'),
    'formal': (ROOT / 'src/native/receive/feature_state_records.c', '19a1c39ee7831f42960454d02393512520c425ea1ad90f9e08b0f8d4e3b32db3'),
    'curated': (ROOT / 'experiments/tsl9-feature-state-records/src/feature_state_records.v1.c', '19a1c39ee7831f42960454d02393512520c425ea1ad90f9e08b0f8d4e3b32db3'),
    'header': (NDK / 'lib/clang/18/include/stdint.h', '7ce5540d5fb6e8da9760928e76cbdd5ebef329d701ad598d30d8e6f9d5d78b34'),
    'clang': (NDK / 'bin/clang.exe', '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6'),
}


def run():
    result = {'passed': False, 'stage': 'input snapshots', 'inputs': {}}
    snapshots = {}
    try:
        for name, (path, expected) in INPUTS.items():
            data = path.read_bytes()
            actual = hashlib.sha256(data).hexdigest()
            result['inputs'][name] = {'path': str(path), 'sha256': actual, 'expected': expected, 'match': actual == expected}
            if actual != expected:
                raise ValueError(name + ' SHA-256 mismatch')
            snapshots[name] = data
        if snapshots['formal'] != snapshots['curated']:
            raise ValueError('formal and curated sources differ')
        result['formal_equals_curated'] = True
        result['stage'] = 'not implemented'
        result['error'] = ('Preprocessing closure, compiler invocation, ELF inspection and negative controls are not implemented; '
                           'no compilation or comparison was attempted.')
    except (OSError, ValueError) as exc:
        result['error'] = str(exc)
    return result


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
    sys.exit(1)
