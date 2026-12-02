#!/usr/bin/env python3
"""Offline, deliberately narrow structural witness; does not execute C or target."""
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SRC = ROOT / 'src/native/receive/ota_entry_14056.inc'
CANDIDATE = HERE / 'candidate.c'
BIN_HASH = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
SRC_HASH = '33be2af04d9e54520c8b748c9a5d3efe66b1948fb7c3aa5483a933c605348e10'
EXPECTED = [('addi16sp', -192), ('swsp', 8, 184), ('swsp', 9, 180),
            ('swsp', 18, 176), ('swsp', 1, 188), ('swsp', 19, 172)]

def digest(b):
    return hashlib.sha256(b).hexdigest()

def require(condition, message):
    if not condition:
        raise ValueError(message)

def decode(data):
    require(len(data) == 12, 'instruction span length')
    out = []
    for i in range(0, 12, 2):
        w = int.from_bytes(data[i:i+2], 'little')
        if i == 0:
            require(w & 0xef83 == 0x6101, 'not c.addi16sp')
            imm = ((w >> 12 & 1) << 9 | (w >> 6 & 1) << 4 |
                   (w >> 5 & 1) << 6 | (w >> 3 & 3) << 7 | (w >> 2 & 1) << 5)
            out.append(('addi16sp', imm - 1024 if imm & 512 else imm))
        else:
            require(w & 0xe003 == 0xc002, 'not c.swsp')
            out.append(('swsp', w >> 2 & 31, (w >> 9 & 15) << 2 | (w >> 7 & 3) << 6))
    return out

def check_binary(data):
    require(len(data) == 76800 and digest(data) == BIN_HASH, 'BIN identity')
    require(decode(data[0xc056:0xc062]) == EXPECTED, 'instruction semantics')

def check_target_source(data):
    require(digest(data) == SRC_HASH, 'target source identity')
    lines = re.findall(rb'"([^"\\]*(?:\\.[^"\\]*)*)\\n"', data)
    require(lines[3:9] == [b'addi sp, sp, -192', b'sw s0, 184(sp)', b'sw s1, 180(sp)',
                           b'sw s2, 176(sp)', b'sw ra, 188(sp)', b'sw s3, 172(sp)'], 'target source instructions')

def check_candidate(data):
    # Closed grammar: accept only the audited token stream, including preprocessing.
    text = data.decode('ascii')
    text = re.sub(r'/\*.*?\*/', lambda m: re.sub(r'[^\n]', ' ', m.group()), text, flags=re.S)
    lines = text.splitlines()
    nonempty = [line.strip() for line in lines if line.strip()]
    directives = ['#include <limits.h>', '#include <stdint.h>',
                  '#if CHAR_BIT != 8', '#error This model requires 8-bit bytes', '#endif']
    require(nonempty[:5] == directives and
            not any(line.startswith('#') for line in nonempty[5:]),
            'candidate structure: directives')
    text = '\n'.join(line for line in lines if not line.lstrip().startswith('#'))
    tokens = re.findall(r'[A-Za-z_]\w*|\d+|>>|!=|[^\s]', text)
    expected = '''static void put32le ( unsigned char * p , uint32_t value ) {
uintmax_t v = ( uintmax_t ) value ;
p [ 0 ] = ( unsigned char ) ( v & UINTMAX_C ( 255 ) ) ;
p [ 1 ] = ( unsigned char ) ( ( v >> 8 ) & UINTMAX_C ( 255 ) ) ;
p [ 2 ] = ( unsigned char ) ( ( v >> 16 ) & UINTMAX_C ( 255 ) ) ;
p [ 3 ] = ( unsigned char ) ( ( v >> 24 ) & UINTMAX_C ( 255 ) ) ; }
void prologue ( uint32_t target_sp , uint32_t s0 , uint32_t s1 , uint32_t s2 ,
uint32_t ra , uint32_t s3 , unsigned char frame [ 192 ] , uint32_t * adjusted_sp ) {
* adjusted_sp = ( uint32_t ) ( ( uintmax_t ) target_sp - UINTMAX_C ( 192 ) ) ;
put32le ( frame + 184 , s0 ) ; put32le ( frame + 180 , s1 ) ;
put32le ( frame + 176 , s2 ) ; put32le ( frame + 188 , ra ) ;
put32le ( frame + 172 , s3 ) ; }'''.split()
    require(tokens == expected, 'candidate structure')

def verify(bin_data, src_data, candidate):
    check_binary(bin_data)
    check_target_source(src_data)
    check_candidate(candidate)

def main():
    paths = [BIN, SRC, CANDIDATE]
    before = {}
    error = None
    try:
        inputs = []
        for p in paths:
            try:
                b = p.read_bytes()
                inputs.append(b)
                before[str(p)] = digest(b)
            except OSError as exc:
                before[str(p)] = 'unreadable: ' + str(exc)
                inputs.append(None)
        require(all(b is not None for b in inputs), 'input unavailable')
        require(len(sys.argv) == 1, 'no arguments accepted')
        verify(*inputs)
    except Exception as exc:
        error = str(exc)
    finally:
        after = {}
        for p in paths:
            try:
                after[str(p)] = digest(p.read_bytes())
            except OSError as exc:
                after[str(p)] = 'unreadable: ' + str(exc)
        if not before or before != after:
            error = (error + '; ' if error else '') + 'input pre/post mismatch or unavailable'
    print(json.dumps({'passed': False, 'local_bounded_passed': error is None,
                      'error': error, 'pre': before, 'post': after}))
    return 1

if __name__ == '__main__':
    sys.exit(main())
