#!/usr/bin/env python3
"""Offline static diagnostic; no target execution or runtime reachability claim."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REF = 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
CALLER = 'src/native/receive/ota_dispatch_1467a.inc'
LEAF = 'src/native/receive/state_leaf_reads.c'
RECORDED = 'src/native/receive/ota_dispatch_14686.inc'
PINS = {
    REF: '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
    CALLER: '74263d202b72215b9d8e917b6e5cd5e5d88081beb215300156cc10a7842d8b35',
    LEAF: '28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487',
}
CALL_TEXT = b'        "jal ra, tsl9_dispatch20_leaf_d4ea\\n"\n'
CALLER_NAME = b'void tsl9_ota_dispatch_1467a(void)\n'
LEAF_TEXT = (b'/* Original D4EA..D4F4 */\nREGION void tsl9_state_leaf_entry_d4ea(void)\n'
             b'{\n    REGS;\n    CALL_PORT(".option push\\n.option norvc\\nauipc a0, 0x1ffff\\n.option pop\\n");\n'
             b'    a0 = *(volatile uint16_t *)(uintptr_t)(a0 - 1412u); LIVE;\n'
             b'    CALL_PORT("ret");\n    __builtin_unreachable();\n}')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def decode_call(raw, pc):
    require(raw == bytes.fromhex('ef803fe4'), 'call bytes mismatch')
    word = int.from_bytes(raw, 'little')
    require(word & 127 == 0x6f and (word >> 7) & 31 == 1, 'not JAL ra')
    imm = ((word >> 31) << 20) | (((word >> 12) & 255) << 12) | (((word >> 20) & 1) << 11) | (((word >> 21) & 1023) << 1)
    if imm & (1 << 20):
        imm -= 1 << 21
    target = (pc + imm) & 0xffffffff
    require(pc == 0x146a8 and target == 0xd4ea, 'PC-relative target mismatch')
    return {'pc': pc, 'raw': raw.hex(), 'instruction': 'jal ra', 'displacement': imm,
            'target': target, 'return_pc': pc + 4}


def evaluate(root=ROOT):
    result = {'passed': False, 'status': 'diagnostic', 'evidence': None}
    before = {}
    errors = []
    evidence = None
    # Read every input in full even if an earlier input fails. Always take a full
    # post snapshot too, including on validation failure; never publish partial evidence.
    for name in PINS:
        try:
            before[name] = (root / name).read_bytes()
        except OSError as exc:
            errors.append('pre snapshot %s: %s' % (name, exc))
    try:
        require(not errors, 'pre snapshot incomplete')
        require(not (root / RECORDED).exists(), 'recorded marker now exists; reassess')
        for name, digest in PINS.items():
            require(hashlib.sha256(before[name]).hexdigest() == digest, 'identity drift: ' + name)
        ref, caller, leaf = (before[name] for name in (REF, CALLER, LEAF))
        require(len(ref) == 76800, 'reference length mismatch')
        require(caller.count(CALLER_NAME) == 1 and caller.count(CALL_TEXT) == 1, 'caller text mismatch')
        require(leaf.count(LEAF_TEXT) == 1, 'leaf definition mismatch')
        call = decode_call(ref[0x146a8 - 0x8000:0x146ac - 0x8000], 0x146a8)
        require(ref[0xd4ea - 0x8000:0xd4f4 - 0x8000] == bytes.fromhex('17f5ff1f0355c5a78280'), 'leaf bytes mismatch')
        evidence = {'reference_call': call, 'caller_path': CALLER, 'caller_sha256': PINS[CALLER],
                    'caller_function': 'tsl9_ota_dispatch_1467a',
                    'source_call': 'jal ra, tsl9_dispatch20_leaf_d4ea',
                    'leaf_path': LEAF, 'leaf_sha256': PINS[LEAF],
                    'leaf_function': 'tsl9_state_leaf_entry_d4ea',
                    'leaf_bytes': '17f5ff1f0355c5a78280',
                    'recorded_marker': RECORDED,
                    'limitation': 'Recorded marker file absent; corrected source has the call. Different symbol names; no source-level alias or link equivalence established.',
                    'runtime_reachability': 'not established'}
    except ValueError as exc:
        errors.append(str(exc))
    finally:
        for name in PINS:
            try:
                after = (root / name).read_bytes()
                if name not in before or after != before[name]:
                    errors.append('post snapshot changed: ' + name)
            except OSError as exc:
                errors.append('post snapshot %s: %s' % (name, exc))
    if (root / RECORDED).exists():
        errors.append('recorded marker exists after analysis; reassess')
    if errors:
        result['errors'] = errors
    else:
        result['evidence'] = evidence
    return result


def main():
    print(json.dumps(evaluate(), indent=2))
    return 1


if __name__ == '__main__':
    sys.exit(main())
