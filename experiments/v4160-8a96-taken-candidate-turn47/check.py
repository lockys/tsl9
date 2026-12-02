#!/usr/bin/env python3
"""Static bounded BIN check; never executes the target or the C candidate."""
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
CANDIDATE = Path(__file__).with_name('candidate.c')
BIN_SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
CANDIDATE_SHA = 'f28ae926f85a88a84a586d739af4d342c2a1ad05d45cac0fdf3f050106ca3cc5'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fields(data):
    require(len(data) == 8, 'window length')
    load = int.from_bytes(data[:4], 'little')
    branch = int.from_bytes(data[4:], 'little')
    offset = (((branch >> 31) & 1) << 12 | ((branch >> 25) & 63) << 5 |
              ((branch >> 8) & 15) << 1 | ((branch >> 7) & 1) << 11)
    if offset & 4096:
        offset -= 8192
    return (load & 127, (load >> 7) & 31, (load >> 12) & 7,
            (load >> 15) & 31, load >> 20,
            branch & 127, (branch >> 12) & 7, (branch >> 15) & 31,
            (branch >> 20) & 31, offset, 0x8a9a + offset)


def check_window(data):
    require(data == bytes.fromhex('83 d7 a1 09 63 92 27 03'), 'exact PC/raw ledger')
    require(fields(data) == (3, 15, 5, 3, 154, 99, 1, 15, 18, 36, 0x8abe),
            'handwritten instruction fields')


def candidate_ok(data):
    return digest(data) == CANDIDATE_SHA


def snapshot():
    result = {}
    for name, path in (('bin', BIN), ('candidate', CANDIDATE)):
        try:
            b = path.read_bytes()
            result[name] = {'length': len(b), 'sha256': digest(b)}
        except OSError as exc:
            result[name] = {'error': str(exc)}
    # There is no independently identified, fixed actual source file.
    result['actual_source'] = 'unknown'
    return result


def run(force_false=False, unsupported_args=()):
    before = snapshot()
    errors = []
    try:
        require(not unsupported_args, 'unsupported arguments: ' + ' '.join(unsupported_args))
        image = BIN.read_bytes()
        candidate = CANDIDATE.read_bytes()
        require(len(image) == 76800 and digest(image) == BIN_SHA, 'pinned full BIN')
        require(candidate_ok(candidate), 'pinned full candidate')
        # BIN maps flash 0x8000 to file offset 0.
        window = image[0xa96:0xa9e]
        check_window(window)
        for i in range(len(window)):
            altered = bytearray(window)
            altered[i] ^= 1
            try:
                check_window(bytes(altered))
            except ValueError:
                continue
            raise ValueError('byte mutation accepted at ' + str(i))
        negatives = [candidate.replace(b'uint16_t gp_read_154', b'uint32_t gp_read_154'),
                     candidate.replace(b'(uint32_t)gp_read_154', b'(uint32_t)x14')]
        require(all(x != candidate and not candidate_ok(x) for x in negatives), 'candidate structural negatives')
        require(not force_false, 'forced global false')
    except Exception as exc:
        errors.append(type(exc).__name__ + ': ' + str(exc))
    finally:
        after = snapshot()
        if before != after:
            errors.append('input changed during check')
    result = {'passed': False, 'bounded_passed': not errors, 'errors': errors,
              'pre': before, 'post': after, 'source_identity': 'unknown'}
    if not errors:
        result['window_pc'] = '0x8a96..0x8a9d'
    return result


if __name__ == '__main__':
    args = sys.argv[1:]
    result = run('--force-false' in args,
                 [arg for arg in args if arg != '--force-false'])
    print(json.dumps(result, sort_keys=True))
    sys.exit(1)
