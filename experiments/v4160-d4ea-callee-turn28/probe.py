#!/usr/bin/env python3
"""Pinned, bounded static decoding; diagnostic only, never executes target code."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REF = 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SOURCE = 'src/native/receive/state_leaf_reads.c'
REF_SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
SOURCE_SHA = '28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487'
BASE = 0x8000
ENTRY = 0xd4ea
CALL = 0x146a8
MARKER = b'/* Original D4EA..D4F4 */\nREGION void tsl9_state_leaf_entry_d4ea(void)'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def signed(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


def decode(data, pc):
    require(len(data) >= 2, 'truncated instruction')
    h = int.from_bytes(data[:2], 'little')
    length = 2 if h & 3 != 3 else 4
    require(len(data) >= length, 'truncated instruction')
    w = int.from_bytes(data[:length], 'little')
    out = {'pc': pc, 'raw': data[:length].hex(), 'length': length}
    if length == 2:
        # C.JR: quadrant 2, funct4=1000, rs2=0, rs1 != 0.
        require((h & 0xf07f) == 0x8002 and (h >> 7 & 31) != 0, 'unsupported compressed instruction')
        out.update(op='c.jr', rd=0, rs1=(h >> 7) & 31, rs2=0, immediate=0, control_transfer=True)
    else:
        opcode = w & 127
        rd = (w >> 7) & 31
        if opcode == 0x17:
            out.update(op='auipc', rd=rd, rs1=None, rs2=None, immediate=signed(w & 0xfffff000, 32), control_transfer=False)
        elif opcode == 0x03 and (w >> 12 & 7) == 5:
            out.update(op='lhu', rd=rd, rs1=(w >> 15) & 31, rs2=None,
                       immediate=signed(w >> 20, 12), width=2, control_transfer=False)
        elif opcode == 0x6f:
            imm = ((w >> 31) << 20) | (((w >> 12) & 255) << 12) | (((w >> 20) & 1) << 11) | (((w >> 21) & 1023) << 1)
            imm = signed(imm, 21)
            out.update(op='jal', rd=rd, rs1=None, rs2=None, immediate=imm,
                       target=(pc + imm) & 0xffffffff, return_pc=(pc + length) & 0xffffffff, control_transfer=True)
        else:
            raise ValueError('unsupported instruction at %#x' % pc)
    return out


def analyze(ref):
    # Fixed upper bound protects against a missing terminator. Track only direct AUIPC
    # provenance; no memory dereference, target execution, or general emulation.
    pc = ENTRY
    sequence = []
    auipc = {}
    for _ in range(8):
        offset = pc - BASE
        require(0 <= offset < len(ref), 'outside image')
        ins = decode(ref[offset:offset + 4], pc)
        if ins['op'] == 'lhu' and ins['rs1'] in auipc:
            base_pc, immediate = auipc[ins['rs1']]
            ins['memory'] = {'expression': 'pc(0x%x) + %d + %d' % (base_pc, immediate, ins['immediate']),
                             'address': (base_pc + immediate + ins['immediate']) & 0xffffffff,
                             'kind': 'pc-relative diagnostic witness; not dereferenced'}
        rd = ins['rd']
        if rd:
            auipc.pop(rd, None)
            if ins['op'] == 'auipc':
                auipc[rd] = (pc, ins['immediate'])
        sequence.append(ins)
        pc += ins['length']
        if ins['control_transfer']:
            break
    else:
        raise ValueError('no control transfer within bound')
    call = decode(ref[CALL-BASE:CALL-BASE+4], CALL)
    require(call['op'] == 'jal', 'caller not JAL')
    return {'entry': ENTRY, 'instructions': sequence, 'end_exclusive': pc,
            'call': call, 'call_target_matches_entry': call['target'] == ENTRY,
            'source_marker_role': 'historical label only, not decoding oracle',
            'runtime_reachability': 'not established'}


def evaluate(root=ROOT):
    result = {'passed': False, 'status': 'diagnostic', 'evidence': None}
    try:
        ref = (root / REF).read_bytes()
        source = (root / SOURCE).read_bytes()
        require(len(ref) == 76800 and sha(ref) == REF_SHA, 'reference identity drift')
        require(sha(source) == SOURCE_SHA, 'source identity drift')
        require(source.count(MARKER) == 1, 'historical marker mismatch')
        evidence = analyze(ref)
        require((root / REF).read_bytes() == ref, 'reference changed during analysis')
        require((root / SOURCE).read_bytes() == source, 'source changed during analysis')
        result['evidence'] = evidence
    except (OSError, ValueError) as error:
        result['error'] = str(error)
    return result


def main():
    print(json.dumps(evaluate(), indent=2))
    return 1


if __name__ == '__main__':
    sys.exit(main())
