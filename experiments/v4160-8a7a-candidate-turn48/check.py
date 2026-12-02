#!/usr/bin/env python3
"""Independent bounded static check; no target or candidate execution."""
import hashlib
import json
import re
from pathlib import Path
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SOURCE = ROOT / 'experiments/tsl9-v4160-startup/src/gatt_ingress_native.c'
CANDIDATE = Path(__file__).with_name('candidate.c')
PINS = {'bin': (BIN, '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'),
        'source_context': (SOURCE, 'b0ce97f95bb7f88e0c7ad2d76c46d6c6303176612c2b12ffa7e02df7b2092c08'),
        'candidate': (CANDIDATE, '0df416d581261cba1d5f98c06fca491059b3097d62a2c055db3ccc177fe75094')}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def decode_half(h):
    rd = (h >> 7) & 31
    imm = ((h >> 12) & 1) * 32 + ((h >> 2) & 31)
    imm = imm - 64 if imm & 32 else imm
    op = h & 0xe003
    if op == 0x6001 and rd not in (0, 2) and imm:
        return ('lui', rd, imm)
    if op == 1 and rd and imm:
        return ('addi', rd, imm)
    raise ValueError('unsupported compressed instruction')


def decode_branch(w):
    require(w & 127 == 0x63 and (w >> 12) & 7 == 0, 'expected beq')
    offset = (((w >> 31) & 1) << 12 | ((w >> 7) & 1) << 11 |
              ((w >> 25) & 63) << 5 | ((w >> 8) & 15) << 1)
    if offset & 4096:
        offset -= 8192
    return ((w >> 15) & 31, (w >> 20) & 31, offset)


def check_window(window):
    require(len(window) == 8, 'window length')
    a = decode_half(int.from_bytes(window[:2], 'little'))
    b = decode_half(int.from_bytes(window[2:4], 'little'))
    branch = decode_branch(int.from_bytes(window[4:], 'little'))
    require((a, b, branch) == (('lui', 15, 16), ('addi', 15, -2), (14, 15, 24)), 'decoded fields')
    require(window == bytes.fromhex('c167 f917 630cf700'), 'exact bytes')


# This is the only permitted preprocessor/comment preamble; it is not expanded.
C_PREAMBLE = (b'#include <stdint.h>\n#include <limits.h>\n\n'
              b'#if CHAR_BIT != 8\n#error This bounded candidate requires 8-bit bytes\n#endif\n\n'
              b'/* Only x15 changes. Earlier GP reads remain unknown and are not repeated. */')
C_TOKEN = re.compile(r'\s+|[A-Za-z_][A-Za-z_0-9]*|[0-9]+|<<|[{}();.=\-]')


def check_candidate(raw):
    """Recognize only the candidate's C subset, then check its two semantics."""
    require(raw.startswith(C_PREAMBLE), 'candidate preamble')
    try:
        text = raw[len(C_PREAMBLE):].decode('ascii')
    except UnicodeDecodeError:
        raise ValueError('candidate lexical error') from None
    tokens = []
    pos = 0
    while pos < len(text):
        match = C_TOKEN.match(text, pos)
        require(match is not None, 'candidate lexical error')
        token = match.group()
        if not token.isspace():
            tokens.append(token)
        pos = match.end()
    # Exact grammar: one struct, one void-argument function, one assignment
    # and one return. Captures are checked semantically, not against a hash.
    grammar = ('struct prefix_output { uint32_t @field ; } ; '
               'struct prefix_output prefix_8a7a ( void ) { '
               'struct prefix_output out ; out . @dest = '
               '( uint32_t ) ( ( ( uintmax_t ) @upper << @shift ) - '
               '( uintmax_t ) @lower ) ; return out ; }').split()
    require(len(tokens) == len(grammar), 'candidate grammar')
    captures = {}
    for expected, actual in zip(grammar, tokens):
        if expected.startswith('@'):
            captures[expected[1:]] = actual
        else:
            require(actual == expected, 'candidate grammar')
    require(captures['field'] == captures['dest'] == 'x15', 'candidate output register')
    require((captures['upper'], captures['shift'], captures['lower']) == ('16', '12', '2'),
            'candidate constant')


def snapshot():
    snapshots, details = {}, {}
    for name, (path, _) in PINS.items():
        try:
            raw = path.read_bytes()
            snapshots[name] = raw
            details[name] = {'path': str(path), 'length': len(raw), 'sha256': digest(raw)}
        except Exception as exc:
            details[name] = {'path': str(path), 'error': str(exc)}
    return snapshots, details


def run(args=()):
    before, pre = snapshot()
    errors = []
    try:
        for name, (_, pin) in PINS.items():
            require(name in before and digest(before[name]) == pin, 'pre pin ' + name)
        require(not args, 'unsupported arguments: ' + ' '.join(args))
        require(len(before['bin']) == 76800, 'BIN length')
        before['source_context'].decode('utf-8')
        window = before['bin'][0xa7a:0xa82]
        check_window(window)
        for i in range(len(window)):
            for bit in range(8):
                changed = bytearray(window)
                changed[i] ^= 1 << bit
                try:
                    check_window(changed)
                except ValueError:
                    continue
                raise ValueError('accepted bit mutation %d:%d' % (i, bit))
        candidate = before['candidate']
        check_candidate(candidate)
        for old, new, rejection in ((b'x15;', b'x14;', 'candidate output register'),
                                    (b'(uintmax_t)2', b'(uintmax_t)1', 'candidate constant')):
            require(candidate.count(old) == 1, 'candidate mutation site')
            try:
                check_candidate(candidate.replace(old, new))
            except ValueError as exc:
                require(str(exc) == rejection, 'candidate mutation wrong rejection')
            else:
                raise ValueError('candidate mutation accepted')
    except Exception as exc:
        errors.append(type(exc).__name__ + ': ' + str(exc))
    finally:
        after, post = snapshot()
        for name, (_, pin) in PINS.items():
            if name not in after or digest(after[name]) != pin:
                errors.append('post pin ' + name)
            if name not in before or name not in after or before[name] != after[name]:
                errors.append('pre/post drift or missing ' + name)
    result = {'passed': False, 'bounded_passed': not errors, 'errors': errors,
              'pre': pre, 'post': post, 'source_correspondence': 'unknown',
              'execution': False, 'hardware': False}
    if not errors:
        result['prefix'] = {'pc': '0x8a7a..0x8a7d', 'input': 'none',
                            'changed_registers': {'x15': '0x0000fffe'},
                            'first_control': '0x8a7e', 'previous_gp_read': 'unknown'}
    return result


if __name__ == '__main__':
    print(json.dumps(run(sys.argv[1:]), sort_keys=True))
    sys.exit(1)
