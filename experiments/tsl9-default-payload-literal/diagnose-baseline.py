#!/usr/bin/env python3
"""Offline identity-pinned comparison; no artifact is generated or executed."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SIZE, BASE, TARGET = 76800, 0x8000, 0x1a69c
FILES = {
    'baseline': ('artifacts/offline-images/ID2966-V4.1.60-dispatch-149fc/NOT-FLASH-VALIDATED-v4160-source-c.bin', '28697eab551bd9b3ca74a69c44db24fc02e07bedbb5bf02380e4bcb1a390ce89'),
    'decoded': ('firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin', '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'),
    'encoded': ('firmware-downloads/legacy-options-2026-10-20/evidence/ID-2966-V4.1.60/server-encoded.dat', 'a043b36ba32de4258710fb3d210cf64881342b96a471d20ba5a1aa25ef0fdfc3'),
    'reference': ('candidate-bin/ch32v208-2026-10-20/tsl9-ch32v208-candidate.bin', '32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc'),
    'id2581': ('firmware-downloads/legacy-options-2026-10-20/BINs/ID-2581-V4.1.00-decoded.bin', '32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc'),
}


def load(path, expected):
    data = path.read_bytes()
    if len(data) != SIZE or hashlib.sha256(data).hexdigest() != expected:
        raise ValueError('identity/length mismatch: ' + str(path))
    return data


def differences(a, b):
    if len(a) != SIZE or len(b) != SIZE:
        raise ValueError('comparison length mismatch')
    return [i for i in range(SIZE) if a[i] != b[i]]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def audit(baseline, decoded, encoded, reference, id2581):
    require(bytes(x ^ 0xb7 for x in encoded) == decoded, 'encoded/decoded relation')
    require(reference == id2581, 'reference identity')
    off = TARGET - BASE
    require(baseline[off:off+4] == decoded[off:off+4] == b'1234', 'literal/address mismatch')
    delta = differences(baseline, decoded)
    require(len(delta) == 93 and all(0x8a56 <= BASE+i < 0x8b6e for i in delta), 'decoded TX difference')
    require(len(differences(baseline, reference)) == 73592, 'reference difference')
    return {'baseline_vs_decoded': len(delta), 'baseline_vs_reference': 73592,
            'decoded_vs_reference': len(differences(decoded, reference)),
            'baseline_vs_encoded': len(differences(baseline, encoded)),
            'first_last_decoded_difference_va': [hex(BASE+delta[0]), hex(BASE+delta[-1])],
            'literal_offset': hex(off), 'literal_hex': baseline[off:off+4].hex()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--baseline', type=Path, help='optional fresh builder output, same pinned SHA-256')
    args = parser.parse_args()
    data = {k: load(args.baseline if k == 'baseline' and args.baseline else ROOT / path, digest)
            for k, (path, digest) in FILES.items()}
    result = audit(**data)
    # Independent negative controls: wrong encoding, wrong reference, wrong base/window,
    # mutation and truncation must each be rejected.
    controls = {
        'encoded_as_decoded': dict(data, decoded=data['encoded']),
        'decoded_as_reference': dict(data, reference=data['decoded']),
        'shifted_baseline': dict(data, baseline=data['baseline'][1:] + b'\0'),
        'mutated_baseline': dict(data, baseline=bytes([data['baseline'][0] ^ 1]) + data['baseline'][1:]),
        'short_reference': dict(data, reference=data['reference'][:-1]),
    }
    for name, values in controls.items():
        try:
            audit(**values)
        except ValueError:
            continue
        raise ValueError('negative control accepted: ' + name)
    print(json.dumps({'passed': True, 'results': result, 'negative_controls_rejected': list(controls),
                      'reference_role': 'ID2581 V4.1.00 decoded, not ID2966 V4.1.60',
                      'builder_format': 'decoded coordinate bytes', 'hardware_validated': False}, indent=2))


if __name__ == '__main__':
    main()
