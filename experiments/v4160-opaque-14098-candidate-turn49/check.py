"""Static checks only: neither target instructions nor candidate C are executed."""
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
    'source': (ROOT / 'src/native/receive/ota_epilogue_14098.inc', '040e230d43f963706f6717399a6f62e2678a93ac8c6f3315f338c1c7ad38fe5f'),
    'candidate': (HERE / 'candidate.c', '4c9f35e946196442ec71b0ac52a1953b321628e9ae4725a14397260c4acf1f39'),
}
RAW = bytes.fromhex('fa506a54da544a59ba5929618280')
SOURCE = ('"lw ra, 188(sp)\\n"', '"lw s0, 184(sp)\\n"',
          '"lw s1, 180(sp)\\n"', '"lw s2, 176(sp)\\n"',
          '"lw s3, 172(sp)\\n"', '"addi sp, sp, 192\\n"', '"ret\\n"')
PREAMBLE = b'''#include <limits.h>\n#include <stdint.h>\n#if CHAR_BIT != 8\n#error "requires 8-bit bytes"\n#endif\n\nstruct result_14098 { uint32_t ra, s0, s1, s2, s3, sp; };\n\n/* See README for the frame and target-address preconditions. */\n'''
TOKEN = re.compile(r'\s+|[A-Za-z_][A-Za-z_0-9]*|[0-9]+|<<|[{}();.,=+*|\[\]]')
# Independent structural specification, not generated from candidate.c.
GRAMMAR = '''static uint32_t load32 ( const unsigned char * p ) { return ( uint32_t ) ( ( uintmax_t ) p [ 0 ] | ( ( uintmax_t ) p [ 1 ] << 8 ) | ( ( uintmax_t ) p [ 2 ] << 16 ) | ( ( uintmax_t ) p [ 3 ] << 24 ) ) ; } struct result_14098 candidate_14098 ( const unsigned char frame [ 192 ] , uint32_t sp ) { struct result_14098 r ; r . ra = load32 ( frame + 188 ) ; r . s0 = load32 ( frame + 184 ) ; r . s1 = load32 ( frame + 180 ) ; r . s2 = load32 ( frame + 176 ) ; r . s3 = load32 ( frame + 172 ) ; r . sp = ( uint32_t ) ( ( uintmax_t ) sp + 192 ) ; return r ; }'''.split()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def decode(raw):
    require(len(raw) == 14, 'length')
    h = [int.from_bytes(raw[i:i+2], 'little') for i in range(0, 14, 2)]
    loads = []
    for ins in h[:5]:
        require(ins & 0xe003 == 0x4002, 'not lwsp')
        rd = (ins >> 7) & 31
        offset = ((ins >> 12 & 1) << 5 | (ins >> 4 & 7) << 2 | (ins >> 2 & 3) << 6)
        require(rd != 0, 'invalid lwsp')
        loads.append((rd, offset))
    ins = h[5]
    require(ins & 0xef83 == 0x6101, 'not addi16sp')
    imm = ((ins >> 12 & 1) << 9 | (ins >> 6 & 1) << 4 | (ins >> 5 & 1) << 6 | (ins >> 3 & 3) << 7 | (ins >> 2 & 1) << 5)
    if imm & 512:
        imm -= 1024
    require(h[6] == 0x8082, 'not ret')
    return loads, imm


def check_incoming(raw):
    require(len(raw) == 6, 'incoming length')
    w = int.from_bytes(raw[:4], 'little')
    require(w & 127 == 0x6f and (w >> 7 & 31) == 1, 'incoming jal')
    disp = ((w >> 31 & 1) << 20 | (w >> 12 & 255) << 12 |
            (w >> 20 & 1) << 11 | (w >> 21 & 1023) << 1)
    if disp & (1 << 20):
        disp -= 1 << 21
    require(0x14738 + disp == 0x8a56, 'incoming call target')
    h = int.from_bytes(raw[4:], 'little')
    require(h & 0xe003 == 0xa001, 'incoming c.j')
    mapping = ((12, 11), (11, 4), (10, 9), (9, 8), (8, 10),
               (7, 6), (6, 7), (5, 3), (4, 2), (3, 1), (2, 5))
    off = sum(((h >> source) & 1) << dest for source, dest in mapping)
    if off & 2048:
        off -= 4096
    require(0x1473c + off == 0x14098, 'incoming jump target')
    require(raw == bytes.fromhex('ef40efb1b1ba'), 'incoming bytes')


def check_window(raw):
    loads, imm = decode(raw)
    require(loads == [(1, 188), (8, 184), (9, 180), (18, 176), (19, 172)], 'load fields')
    require(imm == 192, 'sp adjustment')
    require(raw == RAW, 'window bytes')


def check_source(raw):
    text = raw.decode('utf-8')
    require(all(text.count(x) == 1 for x in SOURCE), 'source instructions')
    positions = [text.index(x) for x in SOURCE]
    require(positions == sorted(positions), 'source order')


def check_candidate(raw):
    require(raw.startswith(PREAMBLE), 'candidate preamble')
    text = raw[len(PREAMBLE):].decode('ascii')
    tokens, pos = [], 0
    while pos < len(text):
        m = TOKEN.match(text, pos)
        require(m is not None, 'candidate lexical')
        if not m.group().isspace():
            tokens.append(m.group())
        pos = m.end()
    require(tokens == GRAMMAR, 'candidate structure or semantics')


def snapshot():
    data, details = {}, {}
    for name, (path, pin) in PINS.items():
        try:
            raw = path.read_bytes()
            data[name] = raw
            h = hashlib.sha256(raw).hexdigest()
            details[name] = {'path': str(path), 'length': len(raw), 'sha256': h, 'matches': h == pin}
        except Exception as exc:
            details[name] = {'path': str(path), 'error': str(exc), 'matches': False}
    return data, details


def run(args=()):
    before, pre = snapshot()
    errors = []
    try:
        require(all(v['matches'] for v in pre.values()), 'pre pin')
        require(not args, 'unsupported arguments')
        require(len(before['binary']) == 76800, 'binary length')
        check_incoming(before['binary'][0xc738:0xc73e])
        check_window(before['binary'][0xc098:0xc0a6])
        check_source(before['source'])
        check_candidate(before['candidate'])
        for bit in range(112):
            changed = bytearray(RAW)
            changed[bit // 8] ^= 1 << (bit % 8)
            try:
                check_window(changed)
            except ValueError:
                continue
            raise ValueError('accepted bit mutation ' + str(bit))
    except Exception as exc:
        errors.append(type(exc).__name__ + ': ' + str(exc))
    finally:
        after, post = snapshot()
        for name in PINS:
            if not post[name]['matches']:
                errors.append('post pin ' + name)
            if name not in before or name not in after or before[name] != after[name]:
                errors.append('pre/post drift or missing ' + name)
    return {'passed': False, 'bounded_passed': not errors, 'errors': errors,
            'pre': pre, 'post': post, 'boundary': '0x140a4 c.jr ra (ret)',
            'execution': False, 'source_build_equivalence': 'unknown'}


if __name__ == '__main__':
    print(json.dumps(run(sys.argv[1:]), sort_keys=True))
    sys.exit(1)
