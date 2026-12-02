"""Offline bounded bit decode; no target execution."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SOURCE = ROOT / 'src/native/receive/ota_dispatch_14636.inc'
PIN = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
# Local regression baseline, not external authentication.
SOURCE_PIN = 'a2409d505e920de9ebd7606e9f2461e27039f0f8720aaf40c7587d6c151d0d7e'
START, END, BASE = 0x14636, 0x14660, 0x8000
# Separate fixed instruction-boundary/encoding guard and semantic memory oracle.
RAW = ((0x14636, 0x02a14783, 4), (0x1463a, 0x02914703, 4),
       (0x1463e, 0x1050, 2), (0x14640, 0x07a2, 2), (0x14642, 0x8fd9, 2),
       (0x14644, 0x02f11f23, 4), (0x14648, 0x02c14783, 4),
       (0x1464c, 0x02b14703, 4), (0x14650, 0x459d, 2),
       (0x14652, 0x07a2, 2), (0x14654, 0x8fd9, 2), (0x14656, 0x4505, 2),
       (0x14658, 0x02f11e23, 4), (0x1465c, 0xc4df30ef, 4))
EXPECTED = ((0x14636, 'lbu', 1, 2, 42, 15), (0x1463a, 'lbu', 1, 2, 41, 14),
            (0x14644, 'sh', 2, 2, 62, 15), (0x14648, 'lbu', 1, 2, 44, 15),
            (0x1464c, 'lbu', 1, 2, 43, 14), (0x14658, 'sh', 2, 2, 60, 15))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sign12(n):
    return n - 4096 if n & 2048 else n


def decode(window):
    listing, accesses = [], []
    p = 0
    while p < len(window):
        require(p + 2 <= len(window), 'truncated')
        h = int.from_bytes(window[p:p+2], 'little')
        size = 4 if h & 3 == 3 else 2
        require(p + size <= len(window) and (size == 2 or h & 31 != 31), 'truncated or long')
        w = int.from_bytes(window[p:p+size], 'little')
        pc = START + p
        listing.append((pc, w, size))
        if size == 4 and w & 127 == 3 and (w >> 12) & 7 == 4:
            accesses.append((pc, 'lbu', 1, (w >> 15) & 31, sign12(w >> 20), (w >> 7) & 31))
        elif size == 4 and w & 127 == 0x23 and (w >> 12) & 7 == 1:
            accesses.append((pc, 'sh', 2, (w >> 15) & 31,
                             sign12(((w >> 25) << 5) | ((w >> 7) & 31)), (w >> 20) & 31))
        p += size
    return tuple(listing), tuple(accesses)


def check_raw(listing):
    require(listing == RAW, 'raw ledger mismatch')


def check_operands(accesses):
    require(accesses == EXPECTED, 'memory operand mismatch')


def reject(fn, value, message):
    try:
        fn(value)
    except ValueError as exc:
        require(str(exc) == message, 'wrong rejection')
    else:
        raise ValueError('mutation accepted')


def survey(data):
    window = data[START-BASE:END-BASE]
    require(len(window) == END-START, 'window truncated')
    listing, accesses = decode(window)
    check_raw(listing)
    check_operands(accesses)
    # Flip an actual register operand bit in each individual memory instruction.
    # Both the physical ledger and independently compared semantic oracle must reject.
    for pc, op, _, _, _, _ in EXPECTED:
        changed = bytearray(window)
        changed[pc - START + (0 if op == 'lbu' else 2)] ^= 0x80 if op == 'lbu' else 0x10
        mutated_listing, mutated_accesses = decode(changed)
        reject(check_raw, mutated_listing, 'raw ledger mismatch')
        reject(check_operands, mutated_accesses, 'memory operand mismatch')
    return {'instructions': [{'pc': pc, 'raw': f'{raw:0{size*2}x}', 'length': size} for pc, raw, size in listing],
            'memory': [dict(pc=pc, op=op, width_bytes=width, base=f'x{base}', offset=offset,
                            reg=f'x{reg}', address='unknown (sp + offset)')
                       for pc, op, width, base, offset, reg in accesses],
            'mutation_cases': len(EXPECTED)}


def digest(path):
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except FileNotFoundError:
        return None


def main():
    result = None
    error = None
    before = source_before = None
    try:
        before, source_before = digest(BIN), digest(SOURCE)
        require(before == PIN, 'BIN pre-pin')
        require(source_before == SOURCE_PIN, 'source pre-pin')
        data = BIN.read_bytes()
        require(hashlib.sha256(data).hexdigest() == PIN, 'BIN snapshot pin')
        result = survey(data)
    except (OSError, ValueError) as exc:
        error = str(exc)
    finally:
        try:
            after, source_after = digest(BIN), digest(SOURCE)
            if after != before or source_after != source_before:
                error = 'posthash mismatch'
            elif error is None and (after != PIN or source_after != SOURCE_PIN):
                error = 'posthash mismatch'
        except OSError:
            error = 'posthash input error'
    if error is not None:
        print(json.dumps({'bounded_passed': False, 'passed': False, 'error': error}))
    else:
        print(json.dumps({'bounded_passed': True, 'passed': False, 'bin_sha256_before': before,
                          'bin_sha256_after': after, 'source_sha256_before': source_before,
                          'source_sha256_after': source_after, **result}, indent=2))
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
