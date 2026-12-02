#!/usr/bin/env python3
"""Fail-closed preflight, not an argv audit or a rebuild."""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / 'experiments/v4160-seven-leaf-aggregate/run-normal'
TOOLS = {
    'clang': '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6',
    'ld.lld': 'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f',
    'llvm-objcopy': 'e5590a8f45e93f322f0829b91dbddb74e8c1eb91436d13161abc773aebf64469',
}
OBJECTS = {
    'NOT-FLASHABLE-candidate-aliases-c.o': '13510b3a3f28de73aaacdaa7d8d23eb962b1a9d7dd2dc20aabcc0e1b1de87058',
    'NOT-FLASHABLE-candidate-aliases-cpp.o': '8b498700ff23f42d10383a87b4cef562b08b5c6db8c81c31077f395672be507f',
    'NOT-FLASHABLE-unplaced-c.o': 'e74f1a46c80c3454b88105c1a127b3b1795144d1b0d8ae029a8523abec166eb6',
    'NOT-FLASHABLE-unplaced-cpp.o': 'b376e8f29d5872ae4590c24e661b5a093be4dcb140470c093ef197120df91502',
}


def check(path, expected):
    try:
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        return {'path': str(path), 'sha256': actual, 'matches': actual == expected}
    except OSError as exc:
        return {'path': str(path), 'matches': False, 'error': str(exc)}


def main():
    try:
        recorded = json.loads((RUN / 'tools.json').read_text(encoding='utf-8'))
        tools = {name: check(Path(recorded[name]['path']), pin) for name, pin in TOOLS.items()}
        objects = {name: check(RUN / 'aggregate' / name, pin) for name, pin in OBJECTS.items()}
        print(json.dumps({'status': 'BLOCKED', 'tools': tools, 'saved_objects': objects,
                          'reason': 'Executable interception and forwarding are not implemented or verified; no build was run and no subprocess argv was captured.'}, indent=2))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(json.dumps({'status': 'BLOCKED', 'reason': 'Preflight failed: ' + str(exc)}))
    return 1


if __name__ == '__main__':
    sys.exit(main())
