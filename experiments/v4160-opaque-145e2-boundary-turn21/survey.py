#!/usr/bin/env python3
"""Incomplete, fail-closed static survey; never executes target instructions."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PIN = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE = 0x8000


def require(condition, message):
    if not condition:
        raise ValueError(message)


def jal(data, pc):
    off = pc - BASE
    raw = data[off:off + 4]
    require(len(raw) == 4, 'truncated JAL')
    word = int.from_bytes(raw, 'little')
    require(word & 0x7f == 0x6f, 'not JAL')
    rd = (word >> 7) & 31
    imm = (((word >> 31) & 1) << 20 | ((word >> 12) & 255) << 12 |
           ((word >> 20) & 1) << 11 | ((word >> 21) & 1023) << 1)
    if imm & (1 << 20):
        imm -= 1 << 21
    return rd, imm, (pc + imm) & 0xffffffff


def main():
    result = {'passed': False, 'bounded_checks_passed': False,
              'target_executed': False, 'model_available': False}
    try:
        data = BIN.read_bytes()
        pre = hashlib.sha256(data).hexdigest()
        result['sha256_pre'] = pre
        require(len(data) == 76800 and pre == PIN, 'BIN pin mismatch')
        require(data[0x145e6-BASE:0x145ea-BASE] == bytes.fromhex('22579256'), 'return bytes mismatch')
        require(jal(data, 0x145e2) == (1, -0xc33a, 0x82a8), 'caller JAL mismatch')
        require(jal(data, 0x14632) == (1, -0xc38a, 0x82a8), 'next JAL mismatch')
        for pc, byte, bit in ((0x145e2, 0, 2), (0x145e2, 0, 7), (0x145e2, 2, 1),
                              (0x14632, 0, 2), (0x14632, 0, 7), (0x14632, 2, 1)):
            changed = bytearray(data)
            changed[pc-BASE+byte] ^= 1 << bit
            try:
                decoded = jal(changed, pc)
            except ValueError:
                continue
            require(decoded != jal(data, pc), 'mutation escaped decode')
        result['partial_checks_passed'] = True
    except (OSError, ValueError) as exc:
        result['partial_checks_passed'] = False
        result['error'] = str(exc)
    finally:
        try:
            post = hashlib.sha256(BIN.read_bytes()).hexdigest()
            result['sha256_post'] = post
            if post != PIN or result.get('sha256_pre') != post:
                result['partial_checks_passed'] = False
                result['error'] = 'BIN post-pin mismatch'
        except OSError as exc:
            result['partial_checks_passed'] = False
            result['error'] = str(exc)
    result['incomplete'] = 'full basic block decode and C dataflow sketch not implemented'
    print(json.dumps(result, sort_keys=True))
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
