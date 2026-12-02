#!/usr/bin/env python3
"""Offline, fail-closed local window evidence; not a whole-program CFG."""
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SOURCE = ROOT / 'src/native/receive/action_primitives.c'
BIN_SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
SOURCE_SHA = '729ff67a897ea4d0c946b5aaca006eb53fddd91e6e97b77126b061a0fcb9ce96'
# Independently fixed in-place bytes, including branches, call, and both exits.
LEDGER = bytes.fromhex(
    '411122c41754ff1f130444975c4406c61757ff1f2324f796eff0ffc8'
    '54441757ff1f034717969757ff1f83c7a79599ee51466362f702'
    '83477400b240224485071757ff1fa30ff79241018280637df700'
    '814613064006814517050000130505f8ef10cf91c9bf8d470145'
    '1757ff1f230bf7909757ff1fa38607909757ff1f23a50790993f4dbf')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate(raw, source, bin_sha=BIN_SHA, source_sha=SOURCE_SHA):
    require(len(raw) == 76800, 'image length')
    require(hashlib.sha256(raw).hexdigest() == bin_sha, 'image hash')
    require(hashlib.sha256(source).hexdigest() == source_sha == SOURCE_SHA, 'source hash')
    require(raw[0x17fa8 - 0x8000:0x1802e - 0x8000] == LEDGER, 'instruction ledger mismatch')
    # Check key formal declarations independently of a caller-supplied hash.
    for token in (b'tsl9_action_primitives_block_17fc4',
                  b'tsl9_action_primitives_block_17fd8',
                  b'tsl9_action_primitives_block_17ff8',
                  b'tsl9_action_primitives_block_17ffe',
                  b'tsl9_action_primitives_provider_17c4e'):
        require(token in source, 'source anchor missing')


def local_flow(word, a4, a5):
    """Abstract execution after 17fc4 loads: exact unsigned byte comparisons."""
    require(0 <= word <= 0xffffffff and 0 <= a4 <= 255 and 0 <= a5 <= 255, 'input range')
    if word == 0:
        return ('17fd8', 20, word) if a4 < a5 else ('17fde', None, None)
    if a5 <= a4:
        return ('1800e', None, None)
    return ('17ff8', 100, 0)


def main():
    validate(BIN.read_bytes(), SOURCE.read_bytes())
    for x in (0, 1, 0xffffffff):
        for a in range(256):
            for b in range(256):
                path, _, a3 = local_flow(x, a, b)
                if path in ('17fd8', '17ff8'):
                    require(a3 == 0, 'local a3')
    print('LOCAL_WINDOW_PASS; provider and whole-program reachability unresolved')


if __name__ == '__main__':
    main()
