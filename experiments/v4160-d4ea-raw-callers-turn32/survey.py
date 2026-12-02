"""Raw RV32 direct-transfer candidates, not a disassembly or reachability proof."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PIN = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE, TARGET = 0x8000, 0xd4ea
OPAQUE_LO, OPAQUE_HI = 0x14056, 0x14c8a


def decode(data, offset, base=BASE):
    if offset < 0 or offset & 1 or offset + 2 > len(data):
        return None
    h = int.from_bytes(data[offset:offset + 2], 'little')
    pc = (base + offset) & 0xffffffff
    if h & 3 == 1 and h >> 13 in (1, 5):
        imm = (((h >> 12) & 1) << 11 | ((h >> 11) & 1) << 4 |
               ((h >> 9) & 3) << 8 | ((h >> 8) & 1) << 10 |
               ((h >> 7) & 1) << 6 | ((h >> 6) & 1) << 7 |
               ((h >> 3) & 7) << 1 | ((h >> 2) & 1) << 5)
        if imm & 0x800:
            imm -= 0x1000
        op, rd, size = ('c.jal', 1, 2) if h >> 13 == 1 else ('c.j', 0, 2)
    elif h & 0x7f == 0x6f and offset + 4 <= len(data):
        w = int.from_bytes(data[offset:offset + 4], 'little')
        imm = (((w >> 31) & 1) << 20 | ((w >> 12) & 255) << 12 |
               ((w >> 20) & 1) << 11 | ((w >> 21) & 1023) << 1)
        if imm & 0x100000:
            imm -= 0x200000
        op, rd, size = 'jal', (w >> 7) & 31, 4
    else:
        return None
    return dict(pc=pc, opcode_bytes=data[offset:offset + size].hex(), op=op,
                rd=rd, immediate=imm, target=(pc + imm) & 0xffffffff,
                caller_site_in_opaque_region=OPAQUE_LO <= pc < OPAQUE_HI)


def scan(data, target=TARGET, base=BASE):
    hits = []
    for off in range(0, len(data) - 1, 2):
        row = decode(data, off, base)
        if row is not None and row['target'] == target:
            hits.append(row)
    return hits


def digest(data):
    return hashlib.sha256(data).hexdigest()


def snapshot(path):
    return digest(path.read_bytes())


def main():
    before = None
    failed = False
    try:
        before = snapshot(BIN)
        if before != PIN:
            raise ValueError('pre pin')
        data = BIN.read_bytes()
        if digest(data) != PIN:
            raise ValueError('input pin')
        hits = scan(data)
        if not any(r['pc'] == 0x146a8 and r['opcode_bytes'] == 'ef803fe4' and
                   r['op'] == 'jal' and r['rd'] == 1 and r['target'] == TARGET for r in hits):
            raise ValueError('manual positive missing')
    except Exception:
        failed = True
    finally:
        try:
            after = snapshot(BIN)
            if after != PIN or after != before:
                raise ValueError('post pin')
        except Exception:
            failed = True
    if failed:
        print('input or analysis failed', file=sys.stderr)
        return 1
    print(json.dumps(dict(passed=False, scan_completed=True, sha256_before=before,
                          sha256_after=after, base=BASE, size=len(data), target=TARGET,
                          opaque_caller_site_range=[OPAQUE_LO, OPAQUE_HI], candidates=hits,
                          scope='Every aligned halfword is considered, including data and overlapping instructions; no code boundary or reachability is assumed. Indirect transfers and AUIPC/JALR are not covered; this is not a complete caller proof.'), indent=2))
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
