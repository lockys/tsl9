"""Independent, bounded static bit ledger; no target execution."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PATHS = {
    'binary': ('firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin', '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'),
    'reference': ('src/native/receive/ota_dispatch_1471a.inc', '3f367119f2238f224615b9a5634e68a8e20eb7c1f16aac47b65c41f809d48bd1'),
    'target': ('src/native/receive/ota_epilogue_14098.inc', '040e230d43f963706f6717399a6f62e2678a93ac8c6f3315f338c1c7ad38fe5f'),
}
BASE = 0x8000
# pc, little-endian bytes, instruction, rd, rs1, rs2, immediate
EXPECTED = [(0x14098,'fa50','c.lwsp',1,2,None,188),
            (0x1409a,'6a54','c.lwsp',8,2,None,184),
            (0x1409c,'da54','c.lwsp',9,2,None,180),
            (0x1409e,'4a59','c.lwsp',18,2,None,176),
            (0x140a0,'ba59','c.lwsp',19,2,None,172),
            (0x140a2,'2961','c.addi16sp',2,2,None,192),
            (0x140a4,'8280','c.jr',0,1,None,0)]
BLOCK = '"lw ra, 188(sp)\\n"\n        "lw s0, 184(sp)\\n"\n        "lw s1, 180(sp)\\n"\n        "lw s2, 176(sp)\\n"\n        "lw s3, 172(sp)\\n"\n        "addi sp, sp, 192\\n"\n        "ret\\n"'
REFERENCE = '"c.j .Ldispatch23-0x682\\n"'


def need(ok, message):
    if not ok:
        raise ValueError(message)


def signed(v, width):
    return v - (1 << width) if v & (1 << (width - 1)) else v


def cj(h):
    need(0 <= h <= 0xffff and h & 0xe003 == 0xa001, 'not c.j')
    imm = (((h >> 12 & 1) << 11) | ((h >> 11 & 1) << 4) |
           ((h >> 9 & 3) << 8) | ((h >> 8 & 1) << 10) |
           ((h >> 7 & 1) << 6) | ((h >> 6 & 1) << 7) |
           ((h >> 3 & 7) << 1) | ((h >> 2 & 1) << 5))
    return signed(imm, 12)


def decode(h, pc):
    need(0 <= h <= 0xffff, 'not halfword')
    raw = h.to_bytes(2, 'little').hex()
    if h & 0xe003 == 0x4002:
        rd = h >> 7 & 31
        need(rd != 0, 'reserved lwsp')
        imm = ((h >> 12 & 1) << 5) | ((h >> 4 & 7) << 2) | ((h >> 2 & 3) << 6)
        return (pc, raw, 'c.lwsp', rd, 2, None, imm)
    if h & 0xef83 == 0x6101:
        imm = ((h >> 12 & 1) << 9) | ((h >> 6 & 1) << 4) | ((h >> 5 & 1) << 6) | ((h >> 3 & 3) << 7) | ((h >> 2 & 1) << 5)
        need(imm != 0, 'reserved addi16sp')
        return (pc, raw, 'c.addi16sp', 2, 2, None, signed(imm, 10))
    if h & 0xf07f == 0x8002:
        rs = h >> 7 & 31
        need(rs != 0, 'reserved jr')
        return (pc, raw, 'c.jr', 0, rs, None, 0)
    raise ValueError('unsupported opcode')


def validate(binary, reference, target):
    need(len(binary) == 76800, 'binary length')
    jump = int.from_bytes(binary[0x1473c-BASE:0x1473e-BASE], 'little')
    need(jump == 0xbab1 and cj(jump) == -1700 and 0x1473c + cj(jump) == 0x14098, 'reference jump')
    need(reference.decode('utf-8').count(REFERENCE) == 1, 'reference source')
    text = target.decode('utf-8').replace('\r\n', '\n')
    need(text.count(BLOCK) == 1, 'target source')
    rows = [decode(int.from_bytes(binary[pc-BASE:pc-BASE+2], 'little'), pc) for pc in range(0x14098, 0x140a6, 2)]
    need(rows == EXPECTED, 'target ledger')
    return rows


def snapshot():
    data, hashes = {}, {}
    for name, (path, expected) in PATHS.items():
        try:
            data[name] = (ROOT / path).read_bytes()
            digest = hashlib.sha256(data[name]).hexdigest()
            hashes[name] = {'sha256': digest, 'expected': expected, 'matches': digest == expected}
        except OSError as exc:
            hashes[name] = {'sha256': None, 'expected': expected, 'matches': False, 'error': str(exc)}
    return data, hashes


def main():
    before, bh = snapshot()
    errors, rows = [], None
    try:
        need(all(x['matches'] for x in bh.values()), 'pre hash mismatch')
        need(len(sys.argv) == 1, 'unsupported arguments')
        rows = validate(before['binary'], before['reference'], before['target'])
    except Exception as exc:
        errors.append(str(exc))
    finally:
        after, ah = snapshot()
        if not all(x['matches'] for x in ah.values()) or before != after:
            errors.append('post hash mismatch or input drift')
    result = {'passed': False, 'bounded_passed': not errors, 'errors': errors,
              'hashes': {'before': bh, 'after': ah}, 'records': rows if not errors else None}
    print(json.dumps(result, indent=2))
    return 1


if __name__ == '__main__':
    sys.exit(main())
