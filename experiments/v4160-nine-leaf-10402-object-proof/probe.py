#!/usr/bin/env python3
"""Fail-closed preliminary evidence check; does not yet prove an object."""
import ast
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
PREP = ROOT / 'experiments/v4160-nine-leaf-source-prep/probe.py'
PURE = ROOT / 'experiments/v4160-10402-pure-c/leaf.c'
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PINS = {
    'source_prep': (PREP, '2f6dea8f65b755ccb6ac4a14bd5aabd47ba414316a7e165be5222dafe4e42c4d'),
    'pure_leaf': (PURE, '38f1490653e1d6452e647e5982bfc9a7a05e2742318d96d80842394b669e3ce9'),
    'reference': (BIN, '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'),
}


def candidate_contract(prep, pure):
    # Never execute the source-prep script: extract its one literal only after
    # checking the entire script pin.  The pure source is pinned by the caller.
    if hashlib.sha256(prep).hexdigest() != PINS['source_prep'][1]:
        raise ValueError('source-prep pin mismatch')
    if hashlib.sha256(pure).hexdigest() != PINS['pure_leaf'][1]:
        raise ValueError('pure leaf pin mismatch')
    tree = ast.parse(prep)
    assignments = [node for node in tree.body if isinstance(node, ast.Assign)
                   and any(isinstance(target, ast.Name) and target.id == 'LEAF' for target in node.targets)]
    if len(assignments) != 1:
        raise ValueError('LEAF assignment not unique')
    leaf = ast.literal_eval(assignments[0].value)
    if not isinstance(leaf, bytes) or hashlib.sha256(leaf).hexdigest() != '1738aa9c65a2520f21b0d545f7422a21263962c421b6b54a06b0d308e38b6623':
        raise ValueError('candidate leaf bytes pin mismatch')
    checks = [
        (b'STATIC_ASSERT(CHAR_BIT == 8 && sizeof(unsigned short) == 2 && USHRT_MAX == 65535, "16-bit unsigned short required");',
         b'STATIC_ASSERT(CHAR_BIT == 8 && sizeof(unsigned short) == 2 && USHRT_MAX == 65535, "16-bit unsigned short required");'),
        (b'extern volatile unsigned short tsl9_witness_10402 __attribute__((visibility("hidden")));',
         b'extern volatile unsigned short witness __attribute__((visibility("hidden")));'),
        (b'int tsl9_state_leaf_entry_10402(void) { return tsl9_witness_10402; }',
         b'int get_witness(void) { return witness; }'),
        (b'extern "C" {', b'extern "C" {'),
        (b'__attribute__((section(".text.tsl9_state_leaf_entry_10402"),used))',
         b'__attribute__((section(".leaf"), used))'),
    ]
    for candidate, baseline in checks:
        if leaf.count(candidate) != 1 or pure.count(baseline) != 1:
            raise ValueError('candidate/pure contract mismatch: ' + candidate.decode())
    return {'sha256': hashlib.sha256(leaf).hexdigest(), 'length': len(leaf),
            'source_pin_checked': True, 'contract_fragments_match': True,
            'candidate_function': 'tsl9_state_leaf_entry_10402', 'pure_function': 'get_witness',
            'candidate_witness': 'tsl9_witness_10402', 'pure_witness': 'witness',
            'scope': 'pinned source fragments only; not compiled or semantic equivalence'}


def main():
    result = {'passed': False, 'object_proof_passed': False, 'status': 'failed',
              'optimize': sys.flags.optimize, 'checks': {},
              'not_performed': ['independent object policy',
                                'C11/C++17 compilation and relocation inspection',
                                'LLD relaxation and negative controls',
                                'real ELF mutation tests']}
    try:
        data = {}
        for name, (path, expected) in PINS.items():
            raw = path.read_bytes()
            digest = hashlib.sha256(raw).hexdigest()
            data[name] = raw
            result['checks'][name] = {'sha256': digest, 'matches_pin': digest == expected}
        result['checks']['candidate_contract'] = candidate_contract(data['source_prep'], data['pure_leaf'])
        raw = data['reference']
        leaf = raw[0x10402 - 0x8000:0x10408 - 0x8000]
        call = raw[0x10470 - 0x8000:0x10474 - 0x8000]
        if len(call) == 4:
            w = int.from_bytes(call, 'little')
            imm = ((w >> 31) << 20) | (((w >> 12) & 255) << 12) | (((w >> 20) & 1) << 11) | (((w >> 21) & 1023) << 1)
            if imm & (1 << 20):
                imm -= 1 << 21
            jal_ok = w & 127 == 0x6f and (w >> 7) & 31 == 1 and 0x10470 + imm == 0x10402
        else:
            jal_ok = False
        result['checks']['reference_window'] = {'length': len(raw), 'leaf_hex': leaf.hex(),
            'caller_hex': call.hex(), 'matches': len(raw) == 76800 and leaf.hex() == '03d501058280'
            and call.hex() == 'eff03ff9' and jal_ok}
        if all(result['checks'][name]['matches_pin'] for name in PINS) and result['checks']['reference_window']['matches']:
            result['status'] = 'partial'
        result['reason'] = 'incomplete: no object proof has been performed'
    except (OSError, ValueError, SyntaxError, TypeError) as exc:
        result['reason'] = 'input or contract check failed: ' + str(exc)
    print(json.dumps(result, indent=2))
    return 1


if __name__ == '__main__':
    sys.exit(main())
