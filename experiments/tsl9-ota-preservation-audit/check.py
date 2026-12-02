"""Offline conditional APP range audit; never establishes hardware safety."""
import argparse
import hashlib
import json
from pathlib import Path

BASE = 0x8000
SIZE = 76800
PAGE = 1024
REFERENCE_SHA256 = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'


def intervals(text):
    result = []
    for item in text:
        try:
            a, b = item.split(':')
            start, end = int(a, 0), int(b, 0)
        except ValueError as exc:
            raise ValueError('ranges must be START:END integers') from exc
        if not BASE <= start < end <= BASE + SIZE:
            raise ValueError('range outside nominal APP or empty')
        result.append((start, end))
    result.sort()
    for left, right in zip(result, result[1:]):
        if left[1] > right[0]:
            raise ValueError('overlapping ranges')
    return result


def runs(bits):
    result = []
    start = None
    for i, bit in enumerate((*bits, False)):
        if bit and start is None:
            start = i
        elif not bit and start is not None:
            result.append([hex(BASE + start), hex(BASE + i)])
            start = None
    return result


def audit(reference, candidate, allowed, covered):
    if len(reference) != SIZE or len(candidate) != SIZE:
        raise ValueError('both APP images must be exactly 76800 bytes')
    allowed = intervals(allowed)
    covered = intervals(covered)
    def mask(regions):
        result = bytearray(SIZE)
        for a, b in regions:
            result[a - BASE:b - BASE] = b'\x01' * (b - a)
        return result
    permit, coverage = mask(allowed), mask(covered)
    changed = bytearray(a != b for a, b in zip(reference, candidate))
    outside = bytearray(c and not p for c, p in zip(changed, permit))
    gaps = bytearray(not c for c in coverage)
    return {'reference_sha256': hashlib.sha256(reference).hexdigest(),
            'candidate_sha256': hashlib.sha256(candidate).hexdigest(),
            'nominal_app': [hex(BASE), hex(BASE + SIZE)],
            'page_count': SIZE // PAGE,
            'numeric_w_range': ['0x8008000', '0x8020000'],
            'changed_bytes': sum(changed), 'outside_allowed_bytes': sum(outside),
            'outside_allowed_ranges': runs(outside),
            'coverage_gap_bytes': sum(gaps), 'coverage_gap_ranges': runs(gaps),
            'conditional_range_check_passed': not any(outside) and not any(gaps),
            'installed_boot_pair_proved': False, 'resident_identity_proved': False,
            'physical_preservation_proved': False, 'firmware_ready': False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('reference', type=Path)
    p.add_argument('candidate', type=Path)
    p.add_argument('--allow', action='append', default=[], metavar='START:END', help='conditional allowed changed APP interval')
    p.add_argument('--covered', action='append', default=[], metavar='START:END', help='claimed accounted APP interval')
    args = p.parse_args()
    try:
        reference = args.reference.read_bytes()
        if hashlib.sha256(reference).hexdigest() != REFERENCE_SHA256:
            raise ValueError('reference is not the pinned ID2966 image')
        result = audit(reference, args.candidate.read_bytes(), args.allow, args.covered)
    except (OSError, ValueError) as exc:
        p.exit(1, f'error: {exc}\n')
    print(json.dumps(result, indent=2))
    return 0 if result['conditional_range_check_passed'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
