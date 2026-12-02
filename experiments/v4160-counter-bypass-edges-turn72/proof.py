#!/usr/bin/env python3
import sys
if not sys.flags.isolated:
    sys.stderr.write('Run with python -I -B (or -I -OB)\n')
    raise SystemExit(2)

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA256 = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
SIZE = 76800
BASE = 0x8000
EDGES = ((0xa0ea, 0xa1f6, '6386a710', 0, 15, 10, 268),
         (0xa1f6, 0xa114, 'e39f07f0', 1, 15, 0, -226))


def decode_branch(raw, pc):
    if len(raw) != 4:
        raise ValueError('instruction must be four bytes')
    w = int.from_bytes(raw, 'little')
    if w & 127 != 0x63:
        raise ValueError('unsupported opcode')
    imm = ((w >> 31 & 1) << 12 | (w >> 7 & 1) << 11 |
           (w >> 25 & 63) << 5 | (w >> 8 & 15) << 1)
    signed = imm - (8192 if imm & 4096 else 0)
    return {'opcode': w & 127, 'funct3': w >> 12 & 7,
            'rs1': w >> 15 & 31, 'rs2': w >> 20 & 31,
            'immediate_bits': imm, 'signed_displacement': signed,
            'target': pc + signed}


def check_edge(data, spec):
    pc, target, expected, funct3, rs1, rs2, displacement = spec
    raw = data[pc - BASE:pc - BASE + 4]
    result = {'pc': pc, 'expected_bytes': expected, 'actual_bytes': raw.hex(), 'passed': False}
    if len(raw) != 4:
        result['error'] = 'short instruction'
        return result
    try:
        fields = decode_branch(raw, pc)
    except ValueError as exc:
        result['error'] = str(exc)
        return result
    result['fields'] = fields
    result['condition'] = 'equal' if fields['funct3'] == 0 else 'not_equal' if fields['funct3'] == 1 else 'other'
    result['passed'] = (raw.hex() == expected and fields == {
        'opcode': 0x63, 'funct3': funct3, 'rs1': rs1, 'rs2': rs2,
        'immediate_bits': displacement & 0x1fff, 'signed_displacement': displacement,
        'target': target})
    return result


def snapshot(data):
    return {'size': len(data), 'sha256': hashlib.sha256(data).hexdigest(),
            'windows': {f'{pc:04x}': {'pre': data[pc-BASE-4:pc-BASE].hex(),
                                      'actual': data[pc-BASE:pc-BASE+4].hex(),
                                      'post': data[pc-BASE+4:pc-BASE+8].hex()}
                        for pc, *_ in EDGES}}


def run(path):
    result = {'input': str(path), 'expected_size': SIZE, 'expected_sha256': SHA256,
              'snapshots': {'pre': None, 'actual': None, 'post': None},
              'edges': [], 'passed': False, 'local_checks_passed': False, 'errors': []}
    reads = {}
    for phase in ('pre', 'actual', 'post'):
        try:
            reads[phase] = path.read_bytes()
            result['snapshots'][phase] = snapshot(reads[phase])
        except OSError as exc:
            result['errors'].append(f'{phase}: {exc}')
    if 'actual' in reads:
        result['edges'] = [check_edge(reads['actual'], edge) for edge in EDGES]
    result['local_checks_passed'] = (len(reads) == 3 and not result['errors'] and
                        all(len(b) == SIZE and hashlib.sha256(b).hexdigest() == SHA256
                            for b in reads.values()) and
                        reads['pre'] == reads['actual'] == reads['post'] and
                        len(result['edges']) == len(EDGES) and
                        all(edge['passed'] for edge in result['edges']))
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--bin', type=Path, default=DEFAULT_BIN)
    args = parser.parse_args()
    result = run(args.bin)
    print(json.dumps(result, indent=2))
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
