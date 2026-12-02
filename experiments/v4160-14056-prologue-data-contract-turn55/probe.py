#!/usr/bin/env python3
"""Static evidence only: inputs are bytes, never imported or executed."""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
ORIGINAL = 'experiments/tsl9-v4160-startup/src/gatt_ingress_native.c'
ENTRY = 'src/native/receive/ota_entry_14056.inc'
CANDIDATE = 'experiments/v4160-14056-prologue-data-contract-turn55/candidate.c'
NAMES = (BIN, ORIGINAL, ENTRY, CANDIDATE)
PINS = dict(zip(NAMES, (
    '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
    'b0ce97f95bb7f88e0c7ad2d76c46d6c6303176612c2b12ffa7e02df7b2092c08',
    '33be2af04d9e54520c8b748c9a5d3efe66b1948fb7c3aa5483a933c605348e10',
    'db88ccf5944c69100d14b861c562d4d7ce64ce2435e23ddfba31478051085f66',
)))
WORDS = (0x7131, 0xdd22, 0xdb26, 0xd94a, 0xdf06, 0xd74e)
REGS = (8, 9, 18, 1, 19)
OFFSETS = (184, 180, 176, 188, 172)
EXPECTED_C = b'''int prologue_frame(uint8_t *frame, size_t length, uint32_t s0, uint32_t s1,
                   uint32_t s2, uint32_t ra, uint32_t s3)
{
    if (frame == NULL || length < 192) return 0;
    const unsigned offsets[5] = {184, 180, 176, 188, 172};
    const uint32_t values[5] = {s0, s1, s2, ra, s3};
    for (unsigned i = 0; i < 5; ++i)
        for (unsigned b = 0; b < 4; ++b)
            frame[offsets[i] + b] = (uint8_t)(values[i] >> (8 * b));
    return 1;
}'''

def require(ok, message):
    if not ok:
        raise ValueError(message)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def snapshot():
    result = {}
    for name in NAMES:
        try:
            data = (ROOT / name).read_bytes()
            result[name] = {'sha256': digest(data), 'bytes': data}
        except OSError as e:
            result[name] = {'error': str(e)}
    return result

def decode(window):
    require(len(window) == 12, 'short binary window')
    words = [int.from_bytes(window[i:i+2], 'little') for i in range(0, 12, 2)]
    w = words[0]
    # C.ADDI16SP: nzimm[9|4|6|8:7|5], sign extend ten bits.
    imm = (((w >> 12) & 1) << 9 | ((w >> 6) & 1) << 4 |
           ((w >> 5) & 1) << 6 | ((w >> 3) & 3) << 7 | ((w >> 2) & 1) << 5)
    imm = imm - 1024 if imm & 512 else imm
    require(w & 0xef83 == 0x6101 and imm == -192, 'C.ADDI16SP structure')
    records = [{'pc': '0x14056', 'operation': 'sp_adjust', 'delta': imm}]
    for i, w in enumerate(words[1:]):
        # C.SWSP uimm[5:2|7:6], rs2 and fixed opcode/funct3.
        reg = (w >> 2) & 31
        off = ((w >> 9) & 15) << 2 | ((w >> 7) & 3) << 6
        require(w & 0xe003 == 0xc002 and reg == REGS[i] and off == OFFSETS[i], 'C.SWSP structure %d' % i)
        records.append({'pc': hex(0x14058 + 2*i), 'operation': 'store32', 'register': ('s0','s1','s2','ra','s3')[i], 'offset': off})
    return records

def check_source(data):
    text = data.decode('utf-8')
    found = re.findall(r'"\.2byte 0x([0-9a-fA-F]+) # original PC 0x(1405[68ace]|14060)\\n"', text)
    require(len(found) == 6, 'original source records')
    require([(int(pc,16),int(word,16)) for word,pc in found] == [(0x14056+2*i,w) for i,w in enumerate(WORDS)], 'original source words')

def check_entry(data):
    text = data.decode('utf-8')
    sequence = ['addi sp, sp, -192', 'sw s0, 184(sp)', 'sw s1, 180(sp)', 'sw s2, 176(sp)', 'sw ra, 188(sp)', 'sw s3, 172(sp)']
    asm = re.findall(r'"([^"\n]*)\\n"', text)
    require(asm.count(sequence[0]) == 1 and any(asm[i:i+6] == sequence for i in range(len(asm)-5)), 'entry source sequence')

def check_candidate(data):
    text = data.replace(b'\r\n', b'\n')
    require(text.count(EXPECTED_C) == 1, 'candidate structure')
    # Restrict the entire translation unit, not a matching fragment with extra code.
    expected = b'/* Data-only proposal, not an ABI replacement. Caller supplies a writable object. */\n#include <stddef.h>\n#include <stdint.h>\n\n' + EXPECTED_C + b'\n'
    require(text == expected, 'candidate extra or missing text')

def self_test(window, original, entry, candidate):
    count = 0
    for bit in range(96):
        mutant = bytearray(window); mutant[bit // 8] ^= 1 << (bit % 8)
        try: decode(mutant)
        except ValueError: count += 1
        else: raise ValueError('binary bit mutant survived %d' % bit)
    for name, data, old, new, check in [
        ('original', original, b'.2byte 0xdd22 # original PC 0x14058', b'.2byte 0xdd26 # original PC 0x14058', check_source),
        ('entry', entry, b'sw s0, 184(sp)', b'sw s0, 180(sp)', check_entry),
        ('candidate-offset', candidate, b'{184, 180, 176, 188, 172}', b'{180, 180, 176, 188, 172}', check_candidate),
        ('candidate-bound', candidate, b'length < 192', b'length < 188', check_candidate),
        ('candidate-endian', candidate, b'8 * b', b'8 * (3 - b)', check_candidate)]:
        require(data.count(old) == 1, 'mutant anchor ' + name)
        try: check(data.replace(old, new, 1))
        except ValueError: count += 1
        else: raise ValueError('source mutant survived ' + name)
    return count

def public(snap):
    return {k: {x:y for x,y in v.items() if x != 'bytes'} for k,v in snap.items()}

def main():
    pre = snapshot(); post = None; result = {'passed': False, 'model_complete': False, 'target_executed': False}
    try:
        require(sys.argv[1:] in ([], ['--self-test']), 'usage: probe.py [--self-test]')
        require(all('bytes' in x for x in pre.values()), 'input read failure')
        d = {k:v['bytes'] for k,v in pre.items()}
        require(all(digest(d[k]) == PINS[k] for k in NAMES), 'input pin mismatch')
        window = d[BIN][0x14056-0x8000:0x14062-0x8000]
        result['records'] = decode(window)
        require(tuple(int.from_bytes(window[i:i+2], 'little') for i in range(0,12,2)) == WORDS, 'reference words')
        check_source(d[ORIGINAL]); check_entry(d[ENTRY]); check_candidate(d[CANDIDATE])
        result['checks_passed'] = True
        if '--self-test' in sys.argv:
            result['mutants_rejected'] = self_test(window, d[ORIGINAL], d[ENTRY], d[CANDIDATE])
    except Exception as e:
        result['checks_passed'] = False; result['error'] = str(e)
    finally:
        post = snapshot()
        result['inputs_pre'] = public(pre); result['inputs_post'] = public(post)
        result['inputs_unchanged'] = public(pre) == public(post) and all('bytes' in v for v in pre.values())
    print(json.dumps(result, indent=2))
    return 1

if __name__ == '__main__':
    sys.exit(main())
