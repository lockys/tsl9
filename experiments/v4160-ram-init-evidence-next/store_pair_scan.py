"""Offline, bounded AUIPC + RV32 store syntactic scan; not a disassembler."""
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE = 0x8000
MASK = 0xffffffff
TARGETS = ((0x2000bee7, 0x2000bee8), (0x2000bef6, 0x2000bef8))


def segments(start, width):
    """32-bit modular byte span as one or two ordinary half-open intervals."""
    end = start + width
    return ((start, end),) if end <= 0x100000000 else ((start, 0x100000000), (0, end - 0x100000000))


def scan(data, base=BASE, targets=TARGETS):
    hits = []
    for offset in range(0, len(data) - 7, 2):
        au = int.from_bytes(data[offset:offset + 4], 'little')
        st = int.from_bytes(data[offset + 4:offset + 8], 'little')
        rd = (au >> 7) & 31
        funct3 = (st >> 12) & 7
        if (au & 0x7f) != 0x17 or rd == 0 or (st & 0x7f) != 0x23 or funct3 not in (0, 1, 2) or ((st >> 15) & 31) != rd:
            continue
        imm = ((st >> 25) << 5) | ((st >> 7) & 31)
        if imm & 0x800:
            imm -= 0x1000
        pc = (base + offset) & MASK
        address = (pc + (au & 0xfffff000) + imm) & MASK
        width = 1 << funct3
        spans = segments(address, width)
        overlap = tuple((max(a, c), min(b, d)) for a, b in spans for c, d in targets if max(a, c) < min(b, d))
        if overlap:
            hits.append((offset, pc, au, st, rd, (st >> 20) & 31, imm, address, width, spans, overlap))
    return hits


def inspect():
    data = BIN.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if len(data) != 76800 or digest != SHA:
        raise ValueError(f'BIN identity mismatch: size={len(data)}, sha256={digest}')
    return scan(data)


def fmt(spans):
    return ','.join(f'[0x{a:08x},0x{b:08x})' for a, b in spans)


def main():
    hits = inspect()
    print(f'BIN={BIN}\nsize=76800 sha256={SHA} base=0x{BASE:08x} targets={fmt(TARGETS)}')
    print(f'hits={len(hits)}')
    for off, pc, au, st, rd, rs2, imm, addr, width, spans, overlap in hits:
        print(f'offset=0x{off:x} pc=0x{pc:08x} auipc=0x{au:08x} store=0x{st:08x} '
              f'rd=rs1=x{rd} rs2=x{rs2} op={("sb", "sh", "sw")[width.bit_length()-1]} '
              f'imm={imm} address=0x{addr:08x} span={fmt(spans)} overlap={fmt(overlap)}')


if __name__ == '__main__':
    main()
