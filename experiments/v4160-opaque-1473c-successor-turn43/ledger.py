"""Bounded static instruction decoding; never executes the target."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SOURCE = ROOT / 'src/native/receive/ota_dispatch_1471a.inc'
PINS = ('0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
        '3f367119f2238f224615b9a5634e68a8e20eb7c1f16aac47b65c41f809d48bd1')
BASE = 0x8000
RAW = bytes.fromhex('ef40efb1b1ba')
BLOCK = '''    __asm__ volatile(
        ".option push\\n"
        ".option rvc\\n"
        ".Ldispatch23:\\n"
        "c.lwsp a5, 72(sp)\\n"
        "slli a4, a0, 14\\n"
        "c.srli a0, 18\\n"
        "c.slli a5, 18\\n"
        "c.srli a5, 18\\n"
        "c.or a5, a4\\n"
        "c.swsp a5, 72(sp)\\n"
        "sb a0, 76(sp)\\n"
        "c.li a3, 29\\n"
        "addi a2, sp, 48\\n"
        "li a1, 208\\n"
        "c.mv a0, s1\\n"
        "jal ra, tsl9_dispatch23_filter_8a56\\n"
        "c.j .Ldispatch23-0x682\\n"
        ".option pop\\n");'''


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sign(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


def jal(raw, pc):
    require(0 <= raw <= 0xffffffff and raw & 0x7f == 0x6f, 'not JAL')
    imm = ((raw >> 31 & 1) << 20 | (raw >> 12 & 255) << 12 |
           (raw >> 20 & 1) << 11 | (raw >> 21 & 1023) << 1)
    imm = sign(imm, 21)
    return raw >> 7 & 31, imm, (pc + imm) & 0xffffffff, (pc + 4) & 0xffffffff


# CJ immediate instruction bits [12,11,10:9,8,7,6,5:3,2]
# map to immediate bits [11,4,9:8,10,6,7,3:1,5].
CJ_MAP = ((12, 11), (11, 4), (10, 9), (9, 8), (8, 10),
          (7, 6), (6, 7), (5, 3), (4, 2), (3, 1), (2, 5))


def decode_cj(raw, pc):
    require(0 <= raw <= 0xffff and raw & 0xe003 == 0xa001, 'not C.J')
    imm = sign(sum(((raw >> ib) & 1) << db for ib, db in CJ_MAP), 12)
    return imm, (pc + imm) & 0xffffffff


def encode_cj(imm):
    require(isinstance(imm, int) and -2048 <= imm <= 2046 and imm % 2 == 0,
            'C.J immediate out of range or unaligned')
    return 0xa001 | sum(((imm >> db) & 1) << ib for ib, db in CJ_MAP)


def survey(binary, source):
    require(binary[0x14738-BASE:0x1473e-BASE] == RAW, 'raw window mismatch')
    text = source.decode('utf-8')
    require(text.count(BLOCK) == 1, 'formal source block mismatch')
    call = jal(int.from_bytes(binary[0x14738-BASE:0x1473c-BASE], 'little'), 0x14738)
    jump = decode_cj(int.from_bytes(binary[0x1473c-BASE:0x1473e-BASE], 'little'), 0x1473c)
    require(call == (1, -48354, 0x8a56, 0x1473c), 'call mismatch')
    require(jump == (-1700, 0x14098), 'successor mismatch')
    require(encode_cj(-1700) == 0xbab1, 'encoding mismatch')
    return {'bounded_passed': True, 'call': {'pc': 0x14738, 'raw': 'b1ef40ef', 'rd': call[0], 'offset': call[1], 'target': call[2], 'link': call[3]},
            'successor': {'pc': 0x1473c, 'raw': 'bab1', 'offset': jump[0], 'target': jump[1]},
            'reachability': 'unknown', 'callee_return': 'unknown'}


def pins():
    data, status = [], {}
    for name, path, expected in zip(('binary', 'source'), (BIN, SOURCE), PINS):
        try:
            content = path.read_bytes()
            digest = hashlib.sha256(content).hexdigest()
            status[name] = {'sha256': digest, 'matches': digest == expected}
        except OSError as exc:
            content = None
            status[name] = {'sha256': None, 'matches': False, 'error': str(exc)}
        data.append(content)
    return data, status


def main():
    errors, status, result = [], {}, None
    try:
        data, status['before'] = pins()
        require(all(s['matches'] for s in status['before'].values()), 'before hash mismatch')
        require(len(sys.argv) == 1, 'unsupported arguments')
        result = survey(*data)
    except Exception as exc:
        errors.append(str(exc))
    finally:
        _, status['after'] = pins()
        if not all(s['matches'] for s in status['after'].values()):
            errors.append('after hash mismatch')
    if errors:
        result = {'bounded_passed': False, 'errors': errors}
    result.update(hashes=status, passed=False)
    print(json.dumps(result))
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
