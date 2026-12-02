#!/usr/bin/env python3
"""Independent, offline, bounded static reading; no compiler or target execution."""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PINS = {
    'leaf': ('experiments/v4160-d4ea-pic-pure-c-turn30/leaf.c', 'ef7d5041ae461c6ddcbef2b5cfdafeacfcefc67f3c4d03d3af9ef04ed3686be7'),
    'original': ('src/native/receive/state_leaf_reads.c', '28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487'),
    'bin': ('firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin', '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'),
}
EXPECTED = bytes.fromhex('17f5ff1f0355c5a78280')
PC = 0xd4ea


def need(condition, message):
    if not condition:
        raise ValueError(message)


def read_pins():
    result, statuses = {}, {}
    for name, (path, digest) in PINS.items():
        try:
            data = (ROOT / path).read_bytes()
        except OSError:
            statuses[name] = 'read_error'
            continue
        result[name] = data
        statuses[name] = 'ok' if hashlib.sha256(data).hexdigest() == digest else 'pin_mismatch'
    return result, statuses


def source_contract(data):
    # Reject translation-phase surprises, then remove only well-formed comments.
    text = data.decode('ascii')
    need('\\' not in text and '??' not in text and '\r' not in text, 'source translation')
    text = re.sub(r'/\*[^*]*\*+(?:[^/*][^*]*\*+)*/|//[^\n]*', ' ', text)
    # The only permitted directives form exactly this C++ linkage guard.
    pattern = (r'\s*#\s*include\s*<stdint\.h>\s*\n'
               r'\s*#\s*ifdef\s+__cplusplus\s*\n'
               r'\s*extern\s+"C"\s*\{\s*\n'
               r'\s*#\s*endif\s*\n(.*?)'
               r'\n\s*#\s*ifdef\s+__cplusplus\s*\n'
               r'\s*\}\s*\n\s*#\s*endif\s*(?:\n|$)\s*')
    match = re.fullmatch(pattern, text, re.DOTALL)
    need(match is not None, 'source directives/linkage')
    body = match.group(1)
    tokens = re.findall(r'[A-Za-z_][A-Za-z_0-9]*|[^\s]', body)
    prefix = ['extern']
    need(tokens[:1] == prefix and len(tokens) >= 4, 'source declaration')
    need(sorted(tokens[1:3]) == ['const', 'volatile'], 'source qualifiers')
    need(tokens[3:] == ['uint16_t', 'witness', ';', 'uint32_t', 'leaf', '(', 'void', ')', '{', 'return', 'witness', ';', '}'], 'source grammar')


def decode(code):
    need(len(code) == 10, 'instruction length')
    a = int.from_bytes(code[:4], 'little')
    b = int.from_bytes(code[4:8], 'little')
    c = int.from_bytes(code[8:], 'little')
    need(a & 0x7f == 0x17, 'auipc opcode')
    need((a >> 7) & 31 == 10, 'auipc rd')
    imm = a & 0xfffff000
    if imm & 0x80000000:
        imm -= 1 << 32
    need(imm == 0x1ffff000, 'auipc immediate')
    need(b & 0x7f == 3, 'load opcode')
    need((b >> 7) & 31 == 10, 'load rd')
    need((b >> 12) & 7 == 5, 'load width/unsigned')
    need((b >> 15) & 31 == 10, 'load base')
    offset = (b >> 20) & 0xfff
    if offset & 0x800:
        offset -= 0x1000
    need(offset == -1412, 'load immediate')
    need(c & 3 == 2 and (c >> 13) == 4, 'c.jr opcode')
    need((c >> 12) & 1 == 0 and (c >> 2) & 31 == 0, 'c.jr form')
    need((c >> 7) & 31 == 1, 'c.jr register')
    target = (PC + imm + offset) & 0xffffffff
    need(target == 0x2000bf66, 'target address')
    need(code == EXPECTED, 'instruction bytes')
    return {'auipc': 'x10, 0x1ffff000', 'lhu': 'x10, -1412(x10)', 'c.jr': 'x1', 'target': hex(target), 'bytes': code.hex()}


def self_test(leaf, code):
    # Every bit in the actual window must fail a specific decoded field check.
    for bit in range(80):
        changed = bytearray(code)
        changed[bit // 8] ^= 1 << (bit % 8)
        try:
            decode(changed)
        except ValueError as e:
            if bit < 32:
                expected = 'auipc opcode' if bit < 7 else 'auipc rd' if bit < 12 else 'auipc immediate'
            elif bit < 64:
                n = bit - 32
                expected = ('load opcode' if n < 7 else 'load rd' if n < 12 else
                            'load width/unsigned' if n < 15 else 'load base' if n < 20 else 'load immediate')
            else:
                n = bit - 64
                expected = ('c.jr opcode' if n < 2 or n >= 13 else
                            'c.jr form' if n < 7 or n == 12 else 'c.jr register')
            need(str(e) == expected, 'bit %d: expected %s, got %s' % (bit, expected, e))
        else:
            raise ValueError('accepted instruction bit ' + str(bit))
    mutations = [
        (b'volatile const', b'const'), (b'return witness;', b'return witness + 0;'),
        (b'witness;', b'witness = 0;'), (b'uint16_t witness', b'uint16_t alias'),
        (b'return witness;', b'return witness; asm("nop");'),
        (b'#include <stdint.h>', b'#include <stdint.h>\n#define witness other'),
        (b'extern "C" {', b'extern "C++" {'),
        (b'#ifdef __cplusplus', b'#ifndef __cplusplus'),
        (b'uint32_t leaf', b'static uint32_t leaf'),
        (b'return witness;', b'return witness; } int extra; void f(void) {'),
    ]
    # A changed input is rejected by the full-file source pin independently of grammar.
    need(hashlib.sha256(leaf + b' ').hexdigest() != PINS['leaf'][1], 'source pin mutation')
    for old, new in mutations:
        need(old in leaf, 'invalid synthetic fixture')
        try:
            source_contract(leaf.replace(old, new, 1))
        except (ValueError, UnicodeError):
            continue
        raise ValueError('accepted source mutant: ' + repr(new))
    return {'instruction_single_bit_mutants': 80, 'source_mutants': len(mutations)}


def main():
    result = {'passed': False, 'bounded': False}
    before, pre_status = read_pins()
    analysis = {}
    try:
        need(all(status == 'ok' for status in pre_status.values()), 'input mismatch')
        source_contract(before['leaf'])
        need(len(before['bin']) == 76800, 'bin length')
        offset = PC - 0x8000  # BIN maps to addresses beginning at 0x8000.
        code = before['bin'][offset:offset + 10]
        instruction = decode(code)
        mutations = self_test(before['leaf'], code)
        analysis['instruction'] = instruction
        analysis['mutations'] = mutations
        analysis['semantic_relation'] = ('Under the assumptions of valid aligned memory and matching volatile access semantics, '
            'the C expression reads an unsigned 16-bit witness and converts it to uint32_t; '
            'the BIN lhu reads 16 bits and zero-extends. const does not make witness a constant. '
            'The effective address 0x2000bf66 requires a linker witness tying witness to it; '
            'memory validity, volatile behavior, ABI, and C/C++ linkage remain unknown. '
            'This is not binary equivalence.')
    except (ValueError, UnicodeError, OSError) as e:
        result['error'] = str(e)
    finally:
        after, post_status = read_pins()
    result['inputs'] = {'pre': pre_status, 'post': post_status}
    drift = [name for name in PINS if name in before and name in after and before[name] != after[name]]
    result['input_drift'] = drift
    if any(status != 'ok' for status in post_status.values()) or drift:
        result['error'] = 'input mismatch'
    elif 'error' not in result:
        result.update(analysis)
        result['bounded'] = True
    result['scope'] = 'Limited C expression and instruction reading only; not binary equivalence, RAM runtime, or ABI proof.'
    print(json.dumps(result, sort_keys=True))
    return 1


if __name__ == '__main__':
    sys.exit(main())
