#!/usr/bin/env python3
"""Host-only guard and raw-candidate checks; valid under python -O."""
import hashlib
from unittest.mock import patch

import check


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def rejects(fn, message):
    try:
        fn()
    except ValueError as exc:
        require(str(exc) == message, f'unexpected ValueError: {exc}')
        return
    raise RuntimeError('expected ValueError: ' + message)


def synthetic_cases():
    # Encodings at the target itself have zero displacement. Each buffer is
    # independent; no instruction boundaries or execution are implied.
    prefix = bytes(0x82a8 - check.BASE)
    for raw, kind, extra in (('01a0', 'c.j', {}), ('0120', 'c.jal', {}),
                             ('6f000000', 'jal', {'rd': 0})):
        expected = {'pc': '0x82a8', 'kind': kind, 'bytes': raw, **extra}
        require(check.direct_candidates(prefix + bytes.fromhex(raw)) == [expected],
                'synthetic ' + kind)
    # RV32C CJ format (RISC-V unprivileged ISA): instruction bits
    # [12|11|10:9|8|7|6|5:3|2] encode displacement bits
    # [11|4|9:8|10|6|7|3:1|5], with bit 0 zero and bit 11 signed.
    # Hand-pinned halfwords below independently isolate each positive immediate
    # bit, then exercise sign extension at -2048 and -2 (all bits set).
    # The scanner's fixed destination is 0x82a8; PCs are target - displacement.
    cases = (
        # displacement, PC, C.J halfword, C.JAL halfword
        (2,     0x82a6, 0xa009, 0x2009),
        (4,     0x82a4, 0xa011, 0x2011),
        (8,     0x82a0, 0xa021, 0x2021),
        (16,    0x8298, 0xa801, 0x2801),
        (32,    0x8288, 0xa005, 0x2005),
        (64,    0x8268, 0xa081, 0x2081),
        (128,   0x8228, 0xa041, 0x2041),
        (256,   0x81a8, 0xa201, 0x2201),
        (512,   0x80a8, 0xa401, 0x2401),
        (1024,  0x7ea8, 0xa101, 0x2101),
        (-2048, 0x8aa8, 0xb001, 0x3001),
        (-2,    0x82aa, 0xbffd, 0x3ffd),
    )
    for displacement, pc, cj, cjal in cases:
        for halfword, kind in ((cj, 'c.j'), (cjal, 'c.jal')):
            raw = halfword.to_bytes(2, 'little')
            expected = {'pc': hex(pc), 'kind': kind, 'bytes': raw.hex()}
            # BASE is synthetic here so positive displacements up to 1024
            # can be tested without changing the scanner's fixed destination.
            with patch.object(check, 'BASE', pc):
                require(pc + displacement == 0x82a8, 'fixture target')
                require(check.direct_candidates(raw) == [expected],
                        f'{kind} displacement {displacement}')

    # 0xb600 is the second halfword of the 32-bit word beginning at 0xb5fe.
    # The scanner intentionally also treats that interior (or data) as a PC.
    interior = bytes(0xb5fe - check.BASE) + bytes.fromhex('1300efc09fca')
    require(check.direct_candidates(interior) == [
        {'pc': '0xb600', 'kind': 'jal', 'rd': 1, 'bytes': 'efc09fca'}],
        'halfword interior candidate')
    raw = check.module('slot_raw_test', 'experiments/tsl9-slot-4004c-raw-scan/scan.py')
    # Two loads from the same LUI, one compressed and one 32-bit, separated
    # by raw bytes: this is a pattern scan, not a register-liveness analysis.
    sample = bytes.fromhex('b7070400fc4703a3c704')
    require(raw.scan(sample, check.BASE) == [
        {'lui': '0x8000', 'load': '0x8004', 'base_register': 15,
         'loaded_register': 15, 'gap_bytes': 0, 'raw': 'b7070400fc47'},
        {'lui': '0x8000', 'load': '0x8006', 'base_register': 15,
         'loaded_register': 6, 'gap_bytes': 2, 'raw': 'b7070400fc4703a3c704'},
    ], 'synthetic multiple load candidates')


def main():
    synthetic_cases()
    data = check.BIN.read_bytes()
    check.guard(data)
    for address in (0x82a8, 0x82ac, 0x82ca, 0x82d1, 0x8000):
        altered = bytearray(data)
        altered[address-check.BASE] ^= 1
        rejects(lambda: check.guard(altered), 'reference size or SHA-256 mismatch')
        if 0x82a8 <= address < 0x82d2:
            rejects(lambda: check.window(altered, 0x82a8, check.WINDOW),
                    'position-specific window mismatch')
    truncated = data[:-1]
    # Match the truncated digest while retaining the real expected length, so
    # the length check alone must reject it even if the hash check passes.
    with patch.object(check, 'SHA', hashlib.sha256(truncated).hexdigest()):
        rejects(lambda: check.guard(truncated), 'reference size or SHA-256 mismatch')
    rejects(lambda: check.window(data, 0x82aa, check.WINDOW), 'position-specific window mismatch')
    rejects(lambda: check.window(data, check.BASE-1, check.WINDOW), 'position-specific window mismatch')
    result = check.survey(data)
    require(not result['overall'] and not result['target_resolved'] and not result['slot_in_image'], 'unresolved boundary')
    direct = result['direct_jal_candidates_to_82a8']
    loads = result['bounded_lui_load_candidates']
    require(len(direct) == 31, 'direct candidate count')
    require({'pc': '0xb600', 'kind': 'jal', 'rd': 1, 'bytes': 'efc09fca'} in direct, 'JAL candidate')
    require({'pc': '0x150a2', 'kind': 'jal', 'rd': 0, 'bytes': '6f306fa0'} in direct, 'JAL zero candidate')
    require(len(loads) == 49, 'load candidate count')
    require({'lui': '0x82a8', 'load': '0x82ac', 'base_register': 15,
             'loaded_register': 6, 'gap_bytes': 0, 'raw': 'b707040003a3c704'} in loads, 'load missing')
    require({'lui': '0x83fc', 'load': '0x8400', 'base_register': 15,
             'loaded_register': 15, 'gap_bytes': 0, 'raw': 'b7070400fc47'} in loads, 'compressed load missing')
    require(not result['bounded_lui_store_candidates'], 'unexpected bounded store candidate')
    print('guard and raw candidate checks passed; target remains unresolved')


if __name__ == '__main__':
    main()
