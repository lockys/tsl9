#!/usr/bin/env python3
"""Partial static graph check. No C execution or instruction simulation."""
import hashlib
import json
import re
import sys

# Trusted local static grammar and raw-field decoder, not imported from the input.
import verify_composition as base


def fragment(text):
    return base.tokens('#include <stdint.h>\n' + text)[7:]


def mark(template, snippet, names):
    needle = fragment(snippet)
    matches = [i for i in range(len(template) - len(needle) + 1)
               if template[i:i + len(needle)] == needle]
    if len(matches) != 1:
        raise ValueError('ambiguous grammar')
    i = matches[0]
    for index, name in names.items():
        template[i + index] = '@' + name


def extract(source):
    """Recognize the entire fixed token grammar, extracting only the 81aa slice."""
    grammar = base.tokens(base.EXPECTED)
    request = fragment('''else if (s->phase == READY_81AA) {
        e->target = UINT32_C(0x81aa);
        e->resume = s->command == UINT32_C(0xad) ? UINT32_C(0x14198) : UINT32_C(0x14108);
        s->phase = WAIT_81AA;
    }''')
    # Token indices are located in the exact branch, not in the whole source.
    def nth(seq, value, n=0):
        return [i for i, t in enumerate(seq) if t == value][n]
    mark(grammar, ' '.join(request), {nth(request, '0x81aa'): 'target',
         nth(request, '0x14198'): 'ad_resume', nth(request, '0x14108'): 'ae_resume',
         nth(request, 'WAIT_81AA'): 'wait'})
    branch = fragment('''else if (s->phase == WAIT_81AA && target == UINT32_C(0x81aa)) {
        s->phase = returned_a0 != 0u ? READY_9EF0 : READY_FINAL;
    }''')
    mark(grammar, ' '.join(branch), {nth(branch, 'WAIT_81AA'): 'guard_wait',
         nth(branch, '0x81aa'): 'guard_target', nth(branch, '!='): 'op',
         nth(branch, 'READY_9EF0'): 'true', nth(branch, 'READY_FINAL'): 'false'})
    actual = base.tokens(source)
    if len(actual) != len(grammar):
        raise ValueError('candidate grammar length')
    fields = {}
    for expected, token in zip(grammar, actual):
        if expected.startswith('@'):
            name = expected[1:]
            if name in ('target', 'ad_resume', 'ae_resume', 'guard_target'):
                if not re.fullmatch(r'0x[0-9a-fA-F]+', token):
                    raise ValueError('candidate numeric grammar')
                fields[name] = int(token, 16)
            elif name == 'op':
                if token not in ('==', '!='):
                    raise ValueError('candidate operator grammar')
                fields[name] = token
            else:
                if not re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*', token):
                    raise ValueError('candidate phase grammar')
                fields[name] = token
        elif expected != token:
            raise ValueError('candidate grammar mismatch')
    # The fixed empty initialization and absence of assignments in this branch
    # establish that all four event argument known flags remain zero.
    return (fields['target'], fields['ad_resume'], fields['ae_resume'],
            (0, 0, 0, 0), fields['wait'], fields['guard_wait'],
            fields['guard_target'], fields['op'], fields['true'], fields['false'])


# Manually constructed hypothesis; raw fields below independently constrain it.
EXPECTED = (0x81aa, 0x14198, 0x14108, (0, 0, 0, 0), 'WAIT_81AA',
            'WAIT_81AA', 0x81aa, '!=', 'READY_9EF0', 'READY_FINAL')


def verify(source, data):
    graph = extract(source)
    if graph != EXPECTED:
        raise ValueError('graph mismatch: candidate')
    # The two call sites and zero branches: zero skips 9ef0, nonzero falls
    # through to its call. Check that final/9ef0 correspond to the branch PCs.
    fields = {
        0x14194: ('jal', 1, -49130, 0x81aa, 4, 0x14198),
        0x14104: ('jal', 1, -48986, 0x81aa, 4, 0x14108),
        0x14198: ('c.beqz', 10, 0, 8, 0x141a0, 2),
        0x14108: ('c.beqz', 10, 0, 12, 0x14114, 2),
        0x1419c: ('jal', 1, -41644, 0x9ef0, 4, 0x141a0),
        0x1410c: ('jal', 1, -41500, 0x9ef0, 4, 0x14110),
        0x14110: ('jal', 1, -24324, 0xe20c, 4, 0x14114),
        0x1411c: ('jal', 1, -438, 0x13f66, 4, 0x14120),
        0x141a6: ('jal', 1, -410, 0x1400c, 4, 0x141aa),
    }
    try:
        for pc, expected in fields.items():
            base.check_control(data, pc, expected)
        # Fixed READY_FINAL grammar names the same targets, resume PCs and
        # arguments. These fields establish only the local register setup;
        # s1 == entry a0 still requires the documented preservation assumptions.
        operands = {
            0x1410a: ('c.li', 10, 0, 2),
            0x1419a: ('c.li', 10, 0, 2),
            0x14114: ('c.li', 12, 1, 2),
            0x14116: ('addi', 11, 0, 174, 4),
            0x1411a: ('c.mv', 10, 9, 2),
            0x141a0: ('addi', 11, 0, 173, 4),
            0x141a4: ('c.mv', 10, 9, 2),
        }
        for pc, expected in operands.items():
            base.check_operand(data, pc, expected)
    except ValueError as exc:
        raise ValueError('graph mismatch: BIN fields: ' + str(exc)) from exc
    return graph


def record(data):
    return {'size': len(data), 'sha256': hashlib.sha256(data).hexdigest()}


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    paths = {'bin': base.BIN, 'candidate': base.CANDIDATE}
    before = {k: base.snapshot(p) for k, p in paths.items()}
    analyzed, errors = {}, []
    try:
        if argv:
            raise ValueError('unexpected arguments')
        data = paths['bin'].read_bytes()
        analyzed['bin'] = record(data)
        source = paths['candidate'].read_bytes()
        analyzed['candidate'] = record(source)
        if analyzed['bin'] != {'size': 76800, 'sha256': base.PIN}:
            raise ValueError('BIN identity mismatch')
        verify(source.decode('ascii'), data)
    except Exception as exc:
        errors.append(str(exc))
    finally:
        after = {k: base.snapshot(p) for k, p in paths.items()}
        if before != analyzed or analyzed != after or any('error' in v for v in before.values()):
            errors.append('input snapshot unavailable or changed')
    print(json.dumps({'passed': False, 'local_checks_passed': not errors,
                      'errors': errors, 'input_before': before,
                      'input_analyzed': analyzed, 'input_after': after}, indent=2))
    return 1


if __name__ == '__main__':
    sys.exit(main())
