"""Bounded static evidence only; never executes C or target instructions."""
import hashlib
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
PINS = {
    'binary': (ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin', '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'),
    'incoming_source': (ROOT / 'src/native/receive/ota_dispatch_1471a.inc', '3f367119f2238f224615b9a5634e68a8e20eb7c1f16aac47b65c41f809d48bd1'),
    'epilogue_source': (ROOT / 'src/native/receive/ota_epilogue_14098.inc', '040e230d43f963706f6717399a6f62e2678a93ac8c6f3315f338c1c7ad38fe5f'),
    'candidate': (HERE / 'candidate.c', '2f0ec1d65fbe85c9f639d9659410afa629f36c9f653e66bbe838099a826f6d89'),
}
INCOMING = bytes.fromhex('ef40efb1b1ba')
EPILOGUE = bytes.fromhex('fa506a54da544a59ba5929618280')
EXPECTED = '''#include <limits.h>
#include <stdint.h>
#if CHAR_BIT != 8
#error "requires 8-bit bytes"
#endif
struct return_contract { uint32_t x1, x8, x9, x18, x19, sp, target; };
static uint32_t word_le(const unsigned char *p) {
return (uint32_t)((uintmax_t)p[0] | ((uintmax_t)p[1] << 8) | ((uintmax_t)p[2] << 16) | ((uintmax_t)p[3] << 24)); }
struct return_contract return_14098(const unsigned char frame[192], uint32_t sp) {
struct return_contract r;
r.x1 = word_le(frame + 188); r.x8 = word_le(frame + 184);
r.x9 = word_le(frame + 180); r.x18 = word_le(frame + 176);
r.x19 = word_le(frame + 172); r.sp = (uint32_t)((uintmax_t)sp + 192);
r.target = r.x1 & UINT32_C(0xfffffffe); return r; }'''
TOKEN = re.compile(r'\s+|#[^\n]*|"[^"\n]*"|0x[0-9a-f]+|[A-Za-z_][A-Za-z_0-9]*|[0-9]+|<<|[{}();.,=+*|&\[\]]')


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def signed(x, width):
    return x - (1 << width) if x & (1 << (width - 1)) else x


def incoming(raw):
    need(len(raw) == 6, 'incoming length')
    w = int.from_bytes(raw[:4], 'little')
    need(w & 0x7f == 0x6f and (w >> 7 & 31) == 1, 'jal opcode/rd')
    d = signed(((w >> 31 & 1) << 20) | ((w >> 12 & 255) << 12) | ((w >> 20 & 1) << 11) | ((w >> 21 & 1023) << 1), 21)
    need(0x14738 + d == 0x8a56 and 0x14738 + 4 == 0x1473c, 'jal target/link')
    h = int.from_bytes(raw[4:], 'little')
    need(h & 0xe003 == 0xa001, 'c.j opcode')
    d = signed(sum(((h >> s) & 1) << t for s, t in ((12,11),(11,4),(10,9),(9,8),(8,10),(7,6),(6,7),(5,3),(4,2),(3,1),(2,5))), 12)
    need(0x1473c + d == 0x14098, 'c.j target')
    need(raw == INCOMING, 'incoming exact bytes')


def epilogue(raw):
    need(len(raw) == 14, 'epilogue length')
    h = [int.from_bytes(raw[i:i+2], 'little') for i in range(0, 14, 2)]
    loads = []
    for x in h[:5]:
        need(x & 0xe003 == 0x4002 and (x >> 7 & 31) != 0, 'lwsp')
        loads.append((x >> 7 & 31, ((x >> 12 & 1) << 5) | ((x >> 4 & 7) << 2) | ((x >> 2 & 3) << 6)))
    need(loads == [(1,188),(8,184),(9,180),(18,176),(19,172)], 'load fields')
    x = h[5]
    need(x & 0xef83 == 0x6101, 'addi16sp')
    imm = signed(((x >> 12 & 1) << 9) | ((x >> 6 & 1) << 4) | ((x >> 5 & 1) << 6) | ((x >> 3 & 3) << 7) | ((x >> 2 & 1) << 5), 10)
    need(imm == 192, 'sp immediate')
    x = h[6]
    need(x & 0xf07f == 0x8002 and (x >> 7 & 31) == 1, 'jr x1')
    need(raw == EPILOGUE, 'epilogue exact bytes')


def tokens(text):
    out, pos = [], 0
    while pos < len(text):
        match = TOKEN.match(text, pos)
        need(match is not None, 'candidate lexical')
        if not match.group().isspace():
            out.append(match.group())
        pos = match.end()
    return out


def candidate(raw):
    need(tokens(raw.decode('ascii')) == tokens(EXPECTED), 'candidate structure')


def sources(a, b):
    a, b = a.decode('utf-8'), b.decode('utf-8')
    need(a.count('"c.j .Ldispatch23-0x682\\n"') == 1, 'incoming source')
    lines = ['lw ra, 188(sp)', 'lw s0, 184(sp)', 'lw s1, 180(sp)', 'lw s2, 176(sp)', 'lw s3, 172(sp)', 'addi sp, sp, 192', 'ret']
    parts = ['"' + s + '\\n"' for s in lines]
    need(all(b.count(p) == 1 for p in parts), 'epilogue source')
    need([b.index(p) for p in parts] == sorted(b.index(p) for p in parts), 'epilogue source order')


def snapshot():
    data, details = {}, {}
    for name, (path, pin) in PINS.items():
        try:
            raw = path.read_bytes()
            data[name] = raw
            digest = hashlib.sha256(raw).hexdigest()
            details[name] = {'path': str(path), 'length': len(raw), 'sha256': digest, 'matches': digest == pin}
        except Exception as exc:
            details[name] = {'path': str(path), 'error': str(exc), 'matches': False}
    return data, details


def run(args=()):
    before, pre = snapshot()
    errors = []
    try:
        need(all(x['matches'] for x in pre.values()), 'pre pin')
        need(not args, 'unsupported arguments')
        b = before['binary']
        need(len(b) == 76800, 'binary length')
        incoming(b[0xc738:0xc73e])
        epilogue(b[0xc098:0xc0a6])
        sources(before['incoming_source'], before['epilogue_source'])
        candidate(before['candidate'])
        for validator, window in ((incoming, b[0xc738:0xc73e]), (epilogue, b[0xc098:0xc0a6])):
            for bit in range(len(window) * 8):
                changed = bytearray(window)
                changed[bit // 8] ^= 1 << (bit % 8)
                try:
                    validator(changed)
                except ValueError:
                    continue
                raise ValueError('accepted binary bit ' + str(bit))
    except Exception as exc:
        errors.append(type(exc).__name__ + ': ' + str(exc))
    finally:
        after, post = snapshot()
        for name in PINS:
            if not post[name]['matches']:
                errors.append('post pin ' + name)
            if name not in before or name not in after or before[name] != after[name]:
                errors.append('pre/post drift or missing ' + name)
    return {'passed': False, 'bounded_passed': not errors, 'errors': errors, 'pre': pre, 'post': post, 'execution': False, 'source_build_equivalence': 'unknown'}


if __name__ == '__main__':
    print(json.dumps(run(sys.argv[1:]), sort_keys=True))
    sys.exit(1)
