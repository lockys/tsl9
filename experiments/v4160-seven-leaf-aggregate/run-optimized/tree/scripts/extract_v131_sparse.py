"""Validate and copy the pinned sparse v1.31 reference; never fill its holes.

Offline evidence only: the extracted segments are not a flashable image.
"""
import argparse
import json
from pathlib import Path

from sparse_resident_evidence import validate

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = Path('analysis/wch-resident-candidate-2026-10-21/carrier-dec2023')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT, help='evidence tree root')
    parser.add_argument('--output', type=Path, required=True, help='new output directory')
    args = parser.parse_args()
    root = args.root.resolve()
    ref = (root / REFERENCE).resolve()
    segments = validate(root, ref)
    # Snapshot and recheck the validated bytes before creating any output.
    # validate() checks the pinned map and exact correspondence to the pinned HEX.
    import hashlib
    copies = []
    for segment in segments:
        data = (ref / segment['path']).read_bytes()
        if len(data) != segment['bytes'] or hashlib.sha256(data).hexdigest() != segment['sha256']:
            raise ValueError('Reference segment changed during extraction')
        copies.append((segment['path'], data))
    output = args.output.resolve()
    if output == ref or ref in output.parents:
        raise ValueError('output must not be inside sealed evidence')
    output.mkdir(parents=False, exist_ok=False)
    for name, data in copies:
        with (output / name).open('xb') as handle:
            handle.write(data)
    print(json.dumps({'passed': True, 'segments': len(copies), 'output': str(output),
                      'flashable': False}))


if __name__ == '__main__':
    main()
