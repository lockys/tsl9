#!/usr/bin/env python3
"""Bounded static 92f2 return edges, not semantic equivalence or execution."""
import json
import sys

if __name__ == '__main__':
    print(json.dumps({'passed': False, 'local_checks_passed': False,
                      'disabled_reason': 'Unpinned base is imported before verification; historic local results are revoked.'}))
    sys.exit(1)

if __name__ != '__main__':
    raise RuntimeError('disabled: unpinned base import')

import hashlib
import re
from pathlib import Path
import base

ROOT = Path(__file__).resolve().parents[2]
CANDIDATE = ROOT / 'experiments/v4160-ad-ae-composed-events-turn64/candidate.c'
PIN_C = 'b9df6458d635a1090c5153c7b0a27695c5403e8dfd59e218803f508e6fc27ba8'
# Mapping assumption: flat little-endian RISC-V image; file offset = PC - 0x8000.
# The pin identifies the image, not independent proof of its load address.
FIELDS = {
    0x140f2: ('jal', 1, -44544, 0x92f2, 4, 0x140f6),
    0x14180: ('jal', 1, -44686, 0x92f2, 4, 0x14184),
    0x140f6: ('c.bnez', 10, 0, -94, 0x14098, 2),
    0x14184: ('bne', 10, 0, -236, 0x14098, 4),
    0x14100: ('jal', 1, -45136, 0x90b0, 4, 0x14104),
    0x14190: ('jal', 1, -45280, 0x90b0, 4, 0x14194),
}
OPERANDS = {pc: base.OPERANDS[pc] for pc in (0x140f8, 0x140fc, 0x14188, 0x1418c)}


def fragment(s):
    return base.tokens('#include <stdint.h>\n' + s)[7:]


def extract(source):
    # Entire closed token sequence is checked, including initialization, guards,
    # command discrimination, returns and the absence of intervening statements.
    template = base.tokens(base.EXPECTED)
    specs = [
        ('''e->target = UINT32_C(0x92f2);
        e->resume = s->command == UINT32_C(0xad) ? UINT32_C(0x14184) : UINT32_C(0x140f6);''',
         {'0x92f2':'request_target', '0x14184':'ad_return', '0x140f6':'ae_return'}),
        ('''s->phase = WAIT_92F2;''', {'WAIT_92F2':'request_phase'}),
        ('''if (s->phase == WAIT_92F2 && target == UINT32_C(0x92f2)) {
        if (returned_a0 != 0u) { s->phase = DONE; *exit_pc = UINT32_C(0x14098); return EXIT; }
        s->phase = READY_90B0;''',
         {'WAIT_92F2':'guard_phase', '0x92f2':'guard_target', '!=':'predicate',
          'DONE':'nonzero_phase', '0x14098':'exit', 'READY_90B0':'zero_phase'}),
        ('''else if (s->phase == READY_90B0) {
        e->target = UINT32_C(0x90b0);
        e->resume = s->command == UINT32_C(0xad) ? UINT32_C(0x14194) : UINT32_C(0x14104);
        e->a0.known = 1u; e->a0.value = UINT32_C(0x13f88);
        s->phase = WAIT_90B0;''',
         {'READY_90B0':'next_phase', '0x90b0':'next_target', '0x14194':'ad_next_return',
          '0x14104':'ae_next_return', '0x13f88':'next_arg', 'WAIT_90B0':'next_wait'})]
    for snippet, marks in specs:
        needle = fragment(snippet)
        hits = [i for i in range(len(template)-len(needle)+1) if template[i:i+len(needle)] == needle]
        if len(hits) != 1:
            raise ValueError('ambiguous grammar')
        for token, name in marks.items():
            if needle.count(token) != 1:
                raise ValueError('ambiguous field')
            template[hits[0] + needle.index(token)] = '@' + name
    actual = base.tokens(source)
    if len(actual) != len(template):
        raise ValueError('candidate token length')
    result = {}
    for expected, value in zip(template, actual):
        if expected.startswith('@'):
            if not re.fullmatch(r'0x[0-9a-fA-F]+|[A-Za-z_][A-Za-z_0-9]*|==|!=', value):
                raise ValueError('invalid field token')
            result[expected[1:]] = value
        elif expected != value:
            raise ValueError('candidate token mismatch')
    return result


EXPECTED = dict(request_target='0x92f2', ad_return='0x14184', ae_return='0x140f6',
                request_phase='WAIT_92F2', guard_phase='WAIT_92F2', guard_target='0x92f2',
                predicate='!=', nonzero_phase='DONE', exit='0x14098', zero_phase='READY_90B0',
                next_phase='READY_90B0', next_target='0x90b0', ad_next_return='0x14194',
                ae_next_return='0x14104', next_arg='0x13f88', next_wait='WAIT_90B0')


def verify_c(source):
    if extract(source) != EXPECTED:
        raise ValueError('candidate edge fields mismatch')


def verify_bin(data):
    for pc, expected in FIELDS.items():
        base.check_control(data, pc, expected)
    for pc, expected in OPERANDS.items():
        base.check_operand(data, pc, expected)
    for pc in (0x140f8, 0x14188):
        u = base.decode_operand(data[pc-base.BASE:pc-base.BASE+4])
        i = base.decode_operand(data[pc+4-base.BASE:pc+8-base.BASE])
        if u[1] != 10 or i[1:3] != (10, 10) or pc + u[2] + i[3] != 0x13f88:
            raise ValueError('PC-relative argument mismatch')


def record(b):
    return {'size': len(b), 'sha256': hashlib.sha256(b).hexdigest()}


def main():
    paths = {'candidate': CANDIDATE, 'bin': base.BIN, 'grammar_decoder': Path(base.__file__)}
    before = {k: base.snapshot(p) for k, p in paths.items()}
    analyzed, errors = {}, []
    try:
        if sys.argv[1:]:
            raise ValueError('unexpected arguments')
        raw = {k: p.read_bytes() for k, p in paths.items()}
        analyzed = {k: record(v) for k, v in raw.items()}
        source = raw['candidate'].decode('ascii')
        verify_c(source)  # Syntax and edge checks precede identity pin.
        for old, new in [('returned_a0 != 0u', 'returned_a0 == 0u'),
                         ('s->phase = READY_90B0;', 's->phase = READY_FINAL;'),
                         ('target == UINT32_C(0x92f2)', 'target == UINT32_C(0x92f4)')]:
            mutated = source.replace(old, new, 1)
            if mutated == source:
                raise ValueError('missing mutation site')
            try:
                verify_c(mutated)
            except ValueError:
                continue
            raise ValueError('candidate mutation accepted')
        if analyzed['candidate']['sha256'] != PIN_C:
            raise ValueError('candidate identity mismatch')
        if analyzed['bin'] != {'size': 76800, 'sha256': base.PIN}:
            raise ValueError('BIN identity mismatch')
        verify_bin(raw['bin'])
    except Exception as exc:
        errors.append(str(exc))
    finally:
        after = {k: base.snapshot(p) for k, p in paths.items()}
        if before != analyzed or analyzed != after or any('error' in v for v in before.values()):
            errors.append('input snapshot unavailable or changed')
    print(json.dumps({'passed': False, 'local_checks_passed': not errors, 'errors': errors,
                      'scope': '92f2 return edges only; assumes flat PC=offset+0x8000',
                      'input_before': before, 'input_analyzed': analyzed, 'input_after': after}, indent=2))
    return 1


if __name__ == '__main__':
    sys.exit(main())
