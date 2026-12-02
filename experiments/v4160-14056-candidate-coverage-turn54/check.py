#!/usr/bin/env python3
"""Static, bounded cross-check; never runs C or target instructions."""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SRC = ROOT / 'src/native/receive/ota_entry_14056.inc'
CANDIDATE = ROOT / 'experiments/v4160-14056-prologue-candidate-turn52/candidate.c'
BIN_HASH = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
SRC_HASH = '33be2af04d9e54520c8b748c9a5d3efe66b1948fb7c3aa5483a933c605348e10'
EXPECTED = [('sp', -192), ('s0', 184), ('s1', 180), ('s2', 176), ('ra', 188), ('s3', 172)]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def decode(span):
    require(len(span) == 12, 'span length')
    words = [int.from_bytes(span[i:i+2], 'little') for i in range(0, 12, 2)]
    w = words[0]
    require(w & 0xef83 == 0x6101, 'first opcode')
    # CI immediate bits: inst[12,6,5,4:3,2] -> imm[9,4,6,8:7,5].
    imm = ((w & 0x1000) >> 3) | ((w & 0x40) >> 2) | ((w & 0x20) << 1) | ((w & 0x18) << 4) | ((w & 4) << 3)
    result = [('sp', imm - (1024 if imm & 512 else 0))]
    names = {8: 's0', 9: 's1', 18: 's2', 1: 'ra', 19: 's3'}
    for w in words[1:]:
        require(w & 0xe003 == 0xc002, 'store opcode')
        reg = (w & 0x7c) >> 2
        offset = ((w & 0x1e00) >> 7) | ((w & 0x180) >> 1)
        result.append((names.get(reg, 'x%d' % reg), offset))
    return result


def source_structure(data):
    # Fixed entry context prevents matching instructions in a comment or elsewhere.
    text = data.decode('ascii')
    match = re.search(r'void tsl9_ota_entry_14056\(void\)\s*\{\s*__asm__ volatile\(\s*"\.option push\\n"\s*"\.option rvc\\n"\s*"\.Lentry:\\n"\s*((?:"[^"\n]*\\n"\s*){6})', text)
    require(match is not None, 'source entry structure')
    lines = re.findall(r'"([^"\n]*)\\n"', match.group(1))
    require(lines == ['addi sp, sp, -192', 'sw s0, 184(sp)', 'sw s1, 180(sp)', 'sw s2, 176(sp)', 'sw ra, 188(sp)', 'sw s3, 172(sp)'], 'source prologue')


def candidate_structure(data):
    text = data.decode('ascii')
    # Phase 2 precedes comment and string recognition; reject splices everywhere.
    require(re.search(r'\\\r?\n', text) is None, 'candidate line splice')
    text = re.sub(r'/\*.*?\*/', lambda m: re.sub(r'[^\n]', ' ', m.group()), text, flags=re.S)
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    require(lines[:5] == ['#include <limits.h>', '#include <stdint.h>', '#if CHAR_BIT != 8', '#error This model requires 8-bit bytes', '#endif'] and not any(x.startswith('#') for x in lines[5:]), 'candidate directives')
    tokens = re.findall(r'[A-Za-z_]\w*|\d+|>>|!=|[^\s]', '\n'.join(lines[5:]))
    expected = '''static void put32le ( unsigned char * p , uint32_t value ) {
uintmax_t v = ( uintmax_t ) value ;
p [ 0 ] = ( unsigned char ) ( v & UINTMAX_C ( 255 ) ) ;
p [ 1 ] = ( unsigned char ) ( ( v >> 8 ) & UINTMAX_C ( 255 ) ) ;
p [ 2 ] = ( unsigned char ) ( ( v >> 16 ) & UINTMAX_C ( 255 ) ) ;
p [ 3 ] = ( unsigned char ) ( ( v >> 24 ) & UINTMAX_C ( 255 ) ) ; }
void prologue ( uint32_t target_sp , uint32_t s0 , uint32_t s1 , uint32_t s2 , uint32_t ra , uint32_t s3 , unsigned char frame [ 192 ] , uint32_t * adjusted_sp ) {
* adjusted_sp = ( uint32_t ) ( ( uintmax_t ) target_sp - UINTMAX_C ( 192 ) ) ;
put32le ( frame + 184 , s0 ) ; put32le ( frame + 180 , s1 ) ;
put32le ( frame + 176 , s2 ) ; put32le ( frame + 188 , ra ) ;
put32le ( frame + 172 , s3 ) ; }'''.split()
    require(tokens == expected, 'candidate structure')


def verify(binary, source, candidate):
    require(len(binary) == 76800 and digest(binary) == BIN_HASH, 'BIN identity')
    require(digest(source) == SRC_HASH, 'source identity')
    require(decode(binary[0xc056:0xc062]) == EXPECTED, 'binary prologue')
    source_structure(source)
    candidate_structure(candidate)


def main():
    paths = [BIN, SRC, CANDIDATE]
    pre, post, errors = {}, {}, []
    inputs = []
    for path in paths:
        try:
            data = path.read_bytes()
            pre[str(path)] = digest(data)
            inputs.append(data)
        except OSError as exc:
            pre[str(path)] = 'unreadable: ' + str(exc)
            inputs.append(None)
            errors.append('input unavailable: ' + str(path))
    try:
        require(len(sys.argv) == 1, 'no arguments accepted')
        require(all(x is not None for x in inputs), 'input unavailable')
        verify(*inputs)
    except Exception as exc:
        errors.append(str(exc))
    finally:
        for path in paths:
            try:
                post[str(path)] = digest(path.read_bytes())
            except OSError as exc:
                post[str(path)] = 'unreadable: ' + str(exc)
                errors.append('post input unavailable: ' + str(path))
        if pre != post:
            errors.append('input pre/post mismatch')
    print(json.dumps({'passed': False, 'local_bounded_passed': not errors, 'errors': errors, 'pre': pre, 'post': post}))
    return 1


if __name__ == '__main__':
    sys.exit(main())
