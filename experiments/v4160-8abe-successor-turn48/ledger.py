"""Static bounded decoding only; no target execution or simulation."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SOURCE = ROOT / 'src/native/receive/transport_frame.c'
PINS = {'binary': '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
        'source': '6908f14f0fc37e6491cdcd043a909059117eee04a0e15cf0013fda2950a119e8'}
BASE = 0x8000
# Hand-derived from RV32 B and RVC LWSP/ADDI/JR field layouts.
EXPECTED = [
    dict(pc=0x8a9a, size=4, raw='63922703', op='bne', rs1=15, rs2=18, offset=36, target=0x8abe),
    dict(pc=0x8abe, size=2, raw='f240', op='c.lwsp', rd=1, offset=28),
    dict(pc=0x8ac0, size=2, raw='6244', op='c.lwsp', rd=8, offset=24),
    dict(pc=0x8ac2, size=2, raw='d244', op='c.lwsp', rd=9, offset=20),
    dict(pc=0x8ac4, size=2, raw='4249', op='c.lwsp', rd=18, offset=16),
    dict(pc=0x8ac6, size=2, raw='b249', op='c.lwsp', rd=19, offset=12),
    dict(pc=0x8ac8, size=2, raw='0561', op='c.addi16sp', offset=32),
    dict(pc=0x8aca, size=2, raw='8280', op='c.jr', rs1=1),
]
SOURCE_PARTS = (
    'bne a5, s2, .Ltransport_second_miss\\n"\n                     ".reloc .-4, R_RISCV_BRANCH, tsl9_transport_reject_8abe',
    'FRAME void tsl9_transport_reject_8abe(void)\n{\n    __asm__ volatile("lw ra, 28(sp)\\nlw s0, 24(sp)\\nlw s1, 20(sp)\\n"\n                     "lw s2, 16(sp)\\nlw s3, 12(sp)\\naddi sp, sp, 32\\nret\\n");\n}',
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def decode(data, pc):
    require(isinstance(pc, int) and 0 <= pc <= 0xffffffff and pc % 2 == 0, 'invalid PC')
    require(len(data) >= 2, 'truncated instruction')
    h = int.from_bytes(data[:2], 'little')
    if h & 3 == 3:
        require(len(data) >= 4, 'truncated instruction')
        w = int.from_bytes(data[:4], 'little')
        require(w & 127 == 0x63 and (w >> 12) & 7 == 1, 'unsupported opcode')
        imm = ((w >> 31 & 1) << 12 | (w >> 7 & 1) << 11 | (w >> 25 & 63) << 5 | (w >> 8 & 15) << 1)
        imm -= 8192 if imm & 4096 else 0
        return dict(pc=pc, size=4, raw=data[:4].hex(), op='bne', rs1=w >> 15 & 31, rs2=w >> 20 & 31, offset=imm, target=(pc + imm) & 0xffffffff)
    r = dict(pc=pc, size=2, raw=data[:2].hex())
    if h & 0xe003 == 0x4002:
        rd = h >> 7 & 31
        require(rd != 0, 'reserved c.lwsp')
        r.update(op='c.lwsp', rd=rd, offset=((h >> 12 & 1) << 5 | (h >> 4 & 7) << 2 | (h >> 2 & 3) << 6))
    elif h & 0xef83 == 0x6101:
        imm = ((h >> 12 & 1) << 9 | (h >> 6 & 1) << 4 | (h >> 5 & 1) << 6 | (h >> 3 & 3) << 7 | (h >> 2 & 1) << 5)
        require(imm != 0, 'reserved c.addi16sp')
        r.update(op='c.addi16sp', offset=imm - 1024 if imm & 512 else imm)
    elif h & 0xf07f == 0x8002:
        rs1 = h >> 7 & 31
        require(rs1 != 0, 'reserved c.jr')
        r.update(op='c.jr', rs1=rs1)
    else:
        raise ValueError('unsupported opcode')
    return r


def survey(binary, source):
    records = []
    for expected in EXPECTED:
        pc, size = expected['pc'], expected['size']
        pos = pc - BASE
        require(len(binary) >= pos + size, 'binary truncated')
        records.append(decode(binary[pos:pos + size], pc))
    require(records == EXPECTED, 'instruction record mismatch')
    text = source.decode('utf-8')
    for part in SOURCE_PARTS:
        require(text.count(part) == 1, 'source fragment missing or duplicated')
    return {'bounded_passed': True, 'records': records,
            'source_match': 'pinned source instruction text matches decoded operations; linked label address unknown',
            'boundary': '0x8abe is the static taken target, not proven reachable; stops at c.jr inclusive',
            'gp_state': 'unknown', 'stack_state': 'unknown', 'runtime_registers': 'unknown',
            'executed_or_simulated': False}


def pins():
    contents, status = {}, {}
    for name, path in (('binary', BIN), ('source', SOURCE)):
        try:
            content = path.read_bytes()
            digest = hashlib.sha256(content).hexdigest()
            contents[name] = content
            status[name] = {'sha256': digest, 'matches': digest == PINS[name]}
        except OSError as exc:
            contents[name] = None
            status[name] = {'sha256': None, 'matches': False, 'error': str(exc)}
    return contents, status


def main():
    result, errors, hashes = None, [], {}
    try:
        data, hashes['before'] = pins()
        require(all(x['matches'] for x in hashes['before'].values()), 'before hash mismatch')
        require(len(sys.argv) == 1, 'unsupported arguments')
        result = survey(data['binary'], data['source'])
    except Exception as exc:
        errors.append(str(exc))
    finally:
        _, hashes['after'] = pins()
        if not all(x['matches'] for x in hashes['after'].values()):
            errors.append('after hash mismatch')
    if errors:
        result = {'bounded_passed': False, 'errors': errors}
    result.update(hashes=hashes, passed=False)
    print(json.dumps(result))
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
