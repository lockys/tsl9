#!/usr/bin/env python3
"""Bounded static field and closed-token evidence; not semantic equivalence."""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
CANDIDATE = Path(__file__).with_name('candidate.c')
PIN = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE = 0x8000

# Fixed independently of the runtime input. This is a snapshot, not BIN evidence.
EXPECTED = r"""
#include <stdint.h>
typedef struct { uint32_t known, value; } word;
typedef struct { uint32_t target, resume; word a0, a1, a2, a3; } event;
typedef struct { uint32_t phase, command, entry_a0, a2, a3; } state;
enum { READY, WAIT_92F2, READY_90B0, WAIT_90B0, READY_81AA,
       WAIT_81AA, READY_9EF0, WAIT_9EF0, READY_E20C, WAIT_E20C,
       READY_FINAL, WAIT_FINAL, DONE };
enum { REJECT, CALL, EXIT };
void begin(state *s, uint32_t a0, uint32_t a1, uint32_t a2, uint32_t a3)
{
    s->phase = READY; s->command = a1; s->entry_a0 = a0;
    s->a2 = a2; s->a3 = a3;
}
uint32_t request(state *s, event *e, uint32_t *exit_pc)
{
    event empty = { 0u, 0u, {0u, 0u}, {0u, 0u}, {0u, 0u}, {0u, 0u} };
    *e = empty; *exit_pc = 0u;
    if (s->phase == READY) {
        if (s->command != UINT32_C(0xad) && s->command != UINT32_C(0xae)) {
            s->phase = DONE; *exit_pc = UINT32_C(0x140ba); return EXIT;
        }
        e->target = UINT32_C(0x92f2);
        e->resume = s->command == UINT32_C(0xad) ? UINT32_C(0x14184) : UINT32_C(0x140f6);
        e->a0.known = 1u; e->a0.value = s->a2;
        e->a1.known = 1u; e->a1.value = s->a3 & UINT32_C(0xff);
        s->phase = WAIT_92F2;
    } else if (s->phase == READY_90B0) {
        e->target = UINT32_C(0x90b0);
        e->resume = s->command == UINT32_C(0xad) ? UINT32_C(0x14194) : UINT32_C(0x14104);
        e->a0.known = 1u; e->a0.value = UINT32_C(0x13f88);
        s->phase = WAIT_90B0;
    } else if (s->phase == READY_81AA) {
        e->target = UINT32_C(0x81aa);
        e->resume = s->command == UINT32_C(0xad) ? UINT32_C(0x14198) : UINT32_C(0x14108);
        s->phase = WAIT_81AA;
    } else if (s->phase == READY_9EF0) {
        e->target = UINT32_C(0x9ef0);
        e->resume = s->command == UINT32_C(0xad) ? UINT32_C(0x141a0) : UINT32_C(0x14110);
        e->a0.known = 1u; e->a0.value = 0u;
        s->phase = WAIT_9EF0;
    } else if (s->phase == READY_E20C) {
        e->target = UINT32_C(0xe20c); e->resume = UINT32_C(0x14114);
        s->phase = WAIT_E20C;
    } else if (s->phase == READY_FINAL) {
        e->target = s->command == UINT32_C(0xad) ? UINT32_C(0x1400c) : UINT32_C(0x13f66);
        e->resume = s->command == UINT32_C(0xad) ? UINT32_C(0x141aa) : UINT32_C(0x14120);
        e->a0.known = 1u; e->a0.value = s->entry_a0;
        e->a1.known = 1u; e->a1.value = s->command;
        if (s->command == UINT32_C(0xae)) { e->a2.known = 1u; e->a2.value = 1u; }
        s->phase = WAIT_FINAL;
    } else { return REJECT; }
    return CALL;
}
uint32_t resume(state *s, uint32_t target, uint32_t returned_a0, uint32_t *exit_pc)
{
    *exit_pc = 0u;
    if (s->phase == WAIT_92F2 && target == UINT32_C(0x92f2)) {
        if (returned_a0 != 0u) { s->phase = DONE; *exit_pc = UINT32_C(0x14098); return EXIT; }
        s->phase = READY_90B0;
    } else if (s->phase == WAIT_90B0 && target == UINT32_C(0x90b0)) {
        s->phase = READY_81AA;
    } else if (s->phase == WAIT_81AA && target == UINT32_C(0x81aa)) {
        s->phase = returned_a0 != 0u ? READY_9EF0 : READY_FINAL;
    } else if (s->phase == WAIT_9EF0 && target == UINT32_C(0x9ef0)) {
        s->phase = s->command == UINT32_C(0xae) ? READY_E20C : READY_FINAL;
    } else if (s->phase == WAIT_E20C && target == UINT32_C(0xe20c)) {
        s->phase = READY_FINAL;
    } else if (s->phase == WAIT_FINAL && target == (s->command == UINT32_C(0xad) ? UINT32_C(0x1400c) : UINT32_C(0x13f66))) {
        s->phase = DONE; *exit_pc = UINT32_C(0x14098); return EXIT;
    } else { return REJECT; }
    return CALL;
}
"""

# Maximal munch for the closed vocabulary. Unknown characters fail closed.
TOKEN = re.compile(r"[A-Za-z_][A-Za-z_0-9]*|(?:0[xX][0-9A-Fa-f]+|[0-9]+)[uU]?|->|==|!=|&&|[{}();,*&#<>=?.:]|/\*[^*]*\*+(?:[^/*][^*]*\*+)*/|//[^\r\n]*|[ \t\r\n\v\f]+")


def tokens(source):
    if re.search(r"(?:\\|\?\?/)(?:\r\n|\n|\r)", source):
        raise ValueError("phase-2 line splice")
    # Preprocessor directives are line-sensitive; do not erase their newline.
    if not re.match(r"\A\s*#include[ \t]+<stdint\.h>[ \t]*(?:\r\n|\n|\r)", source) or source.count("#") != 1:
        raise ValueError("unsupported directive")
    result = []
    pos = 0
    while pos < len(source):
        match = TOKEN.match(source, pos)
        if not match:
            raise ValueError("unsupported token at offset %d" % pos)
        text = match.group()
        if not (text.isspace() or text.startswith("/*") or text.startswith("//")):
            result.append(text)
        pos = match.end()
    return result


def structure_guard(source):
    if tokens(source) != tokens(EXPECTED):
        raise ValueError("candidate token structure differs")


def signed(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value

def decode_control(raw, pc):
    if len(raw) not in (2, 4):
        raise ValueError('instruction length')
    w = int.from_bytes(raw, 'little')
    if w & 3 != 3:
        if len(raw) != 2 or w & 0xe003 not in (0xc001, 0xe001):
            raise ValueError('unsupported compressed instruction')
        imm = ((w >> 12 & 1) << 8) | ((w >> 10 & 3) << 3) | ((w >> 5 & 3) << 6) | ((w >> 3 & 3) << 1) | ((w >> 2 & 1) << 5)
        imm = signed(imm, 9)
        return ('c.beqz' if w & 0xe000 == 0xc000 else 'c.bnez', 8 + (w >> 7 & 7), 0, imm, pc + imm, 2)
    if len(raw) != 4:
        raise ValueError('truncated word')
    if w & 127 == 0x6f:
        imm = ((w >> 31 & 1) << 20) | ((w >> 12 & 255) << 12) | ((w >> 20 & 1) << 11) | ((w >> 21 & 1023) << 1)
        imm = signed(imm, 21)
        return ('jal', w >> 7 & 31, imm, pc + imm, 4, pc + 4)
    if w & 127 == 0x63 and (w >> 12 & 7) in (0, 1):
        imm = ((w >> 31 & 1) << 12) | ((w >> 7 & 1) << 11) | ((w >> 25 & 63) << 5) | ((w >> 8 & 15) << 1)
        imm = signed(imm, 13)
        return ('beq' if w >> 12 & 7 == 0 else 'bne', w >> 15 & 31, w >> 20 & 31, imm, pc + imm, 4)
    raise ValueError('unsupported instruction')

# Independent fixed expectations: opcode, operands, signed displacement, target, width, and JAL link PC.
CONTROL = {
    0x140e0: ('beq', 11, 15, 154, 0x1417a, 4),
    0x140e8: ('bne', 11, 15, -46, 0x140ba, 4),
    0x140f2: ('jal', 1, -44544, 0x92f2, 4, 0x140f6),
    0x14180: ('jal', 1, -44686, 0x92f2, 4, 0x14184),
    0x14100: ('jal', 1, -45136, 0x90b0, 4, 0x14104),
    0x14104: ('jal', 1, -48986, 0x81aa, 4, 0x14108),
    0x1410c: ('jal', 1, -41500, 0x9ef0, 4, 0x14110),
    0x14110: ('jal', 1, -24324, 0xe20c, 4, 0x14114),
    0x1411c: ('jal', 1, -438, 0x13f66, 4, 0x14120),
    0x14190: ('jal', 1, -45280, 0x90b0, 4, 0x14194),
    0x14194: ('jal', 1, -49130, 0x81aa, 4, 0x14198),
    0x1419c: ('jal', 1, -41644, 0x9ef0, 4, 0x141a0),
    0x141a6: ('jal', 1, -410, 0x1400c, 4, 0x141aa),
    0x14184: ('bne', 10, 0, -236, 0x14098, 4),
    0x14108: ('c.beqz', 10, 0, 12, 0x14114, 2),
    0x14198: ('c.beqz', 10, 0, 8, 0x141a0, 2),
}

def check_control(data, pc, expected):
    offset = pc - BASE
    width = expected[-2] if expected[0] == 'jal' else expected[-1]
    if offset < 0 or offset + width > len(data):
        raise ValueError('instruction bounds at %#x' % pc)
    actual = decode_control(data[offset:offset + width], pc)
    if actual != expected:
        raise ValueError('fields at %#x: %r != %r' % (pc, actual, expected))

def decode_operand(raw):
    if len(raw) not in (2, 4):
        raise ValueError('instruction length')
    w = int.from_bytes(raw, 'little')
    if w & 3 != 3:
        if len(raw) != 2:
            raise ValueError('compressed width')
        rd, rs2 = (w >> 7) & 31, (w >> 2) & 31
        if w & 0xf003 == 0x8002 and rd and rs2:
            return ('c.mv', rd, rs2, 2)
        if w & 0xe003 == 0x4001 and rd:
            return ('c.li', rd, signed(((w >> 12 & 1) << 5) | rs2, 6), 2)
        raise ValueError('unsupported compressed instruction')
    if len(raw) != 4 or w & 0x1f == 0x1f:
        raise ValueError('word width')
    rd = w >> 7 & 31
    if w & 127 == 0x17:
        return ('auipc', rd, signed(w >> 12, 20) << 12, 4)
    if w & 127 == 0x13 and (w >> 12 & 7) in (0, 7):
        return ('addi' if w >> 12 & 7 == 0 else 'andi', rd,
                w >> 15 & 31, signed(w >> 20, 12), 4)
    raise ValueError('unsupported instruction')


# Fixed PCs and field expectations from the separate instruction records, not decoded dynamically.
OPERANDS = {
    0x14066: ('c.mv', 9, 10, 2),
    0x140ec: ('andi', 11, 13, 255, 4),
    0x140f0: ('c.mv', 10, 12, 2),
    0x1417a: ('andi', 11, 13, 255, 4),
    0x1417e: ('c.mv', 10, 12, 2),
    0x140f8: ('auipc', 10, 0, 4),
    0x140fc: ('addi', 10, 10, -368, 4),
    0x14188: ('auipc', 10, 0, 4),
    0x1418c: ('addi', 10, 10, -512, 4),
    0x1410a: ('c.li', 10, 0, 2),
    0x1419a: ('c.li', 10, 0, 2),
    0x14114: ('c.li', 12, 1, 2),
    0x14116: ('addi', 11, 0, 174, 4),
    0x1411a: ('c.mv', 10, 9, 2),
    0x141a0: ('addi', 11, 0, 173, 4),
    0x141a4: ('c.mv', 10, 9, 2),
}


def check_operand(data, pc, expected):
    off, width = pc - BASE, expected[-1]
    if off < 0 or off + width > len(data):
        raise ValueError('instruction bounds at %#x' % pc)
    actual = decode_operand(data[off:off + width])
    if actual != expected:
        raise ValueError('fields at %#x: %r != %r' % (pc, actual, expected))


def check_fields(data):
    for pc, expected in OPERANDS.items():
        check_operand(data, pc, expected)
    for upper, lower in ((0x140f8, 0x140fc), (0x14188, 0x1418c)):
        u, i = (decode_operand(data[p - BASE:p - BASE + 4]) for p in (upper, lower))
        if u[1] != i[1] or u[1] != i[2] or upper + u[2] + i[3] != 0x13f88:
            raise ValueError('PC-relative pair at %#x' % upper)


def negative_controls(data):
    for pc, expected in OPERANDS.items():
        kind = expected[0]
        bits = {'c.mv': (0, 2, 7, 12, 13), 'c.li': (0, 2, 7, 12, 13),
                'auipc': (0, 7, 12, 31), 'addi': (0, 7, 12, 15, 20, 31),
                'andi': (0, 7, 12, 15, 20, 31)}[kind]
        for bit in bits:
            changed = bytearray(data)
            changed[pc - BASE + bit // 8] ^= 1 << (bit % 8)
            try:
                check_operand(changed, pc, expected)
            except ValueError:
                continue
            raise ValueError('mutation accepted at %#x bit %d' % (pc, bit))



# Human-readable transition signatures, not an interpreter or a derived C AST.
GRAPH = {
 'entry': 'other -> exit 140ba; ad/ae -> READY',
 'READY': '92f2 -> WAIT_92F2',
 'WAIT_92F2': 'nonzero -> exit 14098; zero -> READY_90B0',
 'READY_90B0': '90b0 -> WAIT_90B0', 'WAIT_90B0': '-> READY_81AA',
 'READY_81AA': '81aa -> WAIT_81AA',
 'WAIT_81AA': 'zero -> READY_FINAL; nonzero -> READY_9EF0',
 'READY_9EF0': '9ef0 -> WAIT_9EF0',
 'WAIT_9EF0': 'ad -> READY_FINAL; ae -> READY_E20C',
 'READY_E20C': 'e20c -> WAIT_E20C (ae only)', 'WAIT_E20C': '-> READY_FINAL',
 'READY_FINAL': 'ad 1400c / ae 13f66 -> WAIT_FINAL',
 'WAIT_FINAL': '-> exit 14098',
}

def snapshot(path):
    try:
        b = path.read_bytes()
        return {'size': len(b), 'sha256': hashlib.sha256(b).hexdigest()}
    except Exception as exc:
        return {'error': str(exc)}

def control_mutations(data):
    for pc, expected in CONTROL.items():
        bits = (2, 7, 12, 15, 20, 25, 31) if expected[0] in ('beq', 'bne') else ((2, 7, 12, 21, 31) if expected[0] == 'jal' else (2, 7, 10, 12, 13))
        for bit in bits:
            changed = bytearray(data)
            changed[pc - BASE + bit // 8] ^= 1 << (bit % 8)
            try:
                check_control(changed, pc, expected)
            except ValueError:
                continue
            raise ValueError('accepted control mutation %#x bit %d' % (pc, bit))

def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    paths = {'bin': BIN, 'candidate': CANDIDATE}
    before = {k: snapshot(v) for k, v in paths.items()}
    checks, errors, analyzed = {}, [], {}
    try:
        if argv:
            raise ValueError('unexpected arguments')
        data = BIN.read_bytes()
        analyzed['bin'] = {'size': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
        candidate = CANDIDATE.read_bytes()
        analyzed['candidate'] = {'size': len(candidate), 'sha256': hashlib.sha256(candidate).hexdigest()}
        if len(data) != 76800 or analyzed['bin']['sha256'] != PIN:
            raise ValueError('BIN identity mismatch')
        checks['bin_identity'] = True
        # Check syntax before any candidate hash, independently of the BIN pin.
        structure_guard(candidate.decode('ascii'))
        checks['closed_tokens'] = True
        for pc, expected in CONTROL.items():
            check_control(data, pc, expected)
        check_fields(data)
        checks['raw_fields'] = True
        control_mutations(data)
        negative_controls(data)
        checks['field_mutations'] = True
    except Exception as exc:
        errors.append(str(exc))
    finally:
        after = {k: snapshot(v) for k, v in paths.items()}
        checks['inputs_unchanged'] = before == analyzed == after and all('error' not in x for x in before.values())
        if not checks['inputs_unchanged']:
            errors.append('input snapshot unavailable or changed')
    local = not errors and all(checks.get(k) is True for k in ('bin_identity', 'closed_tokens', 'raw_fields', 'field_mutations', 'inputs_unchanged'))
    print(json.dumps({'passed': False, 'local_checks_passed': local, 'checks': checks, 'errors': errors, 'input_before': before, 'input_analyzed': analyzed, 'input_after': after}, indent=2))
    return 1

if __name__ == '__main__':
    sys.exit(main())
