"""Read-only, bounded V1.31 carrier inspection; no instruction execution."""
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CARRIER = ROOT / 'analysis/wch-resident-candidate-2026-10-21/carrier-dec2023/REFERENCE-CANDIDATE-ONLY-00040000-0006EA66.bin'
DIGEST = '133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22'
BASE = 0x40000
# Complete ordered instruction starts and encodings, including FENCE.I; no emulation.
ROWS = [
(0x431ba,'4111'),(0x431bc,'22c4'),(0x431be,'26c2'),(0x431c0,'37440240'),
(0x431c4,'06c6'),(0x431c6,'8324c420'),(0x431ca,'23260420'),(0x431ce,'0f100000'),
(0x431d2,'09e9'),(0x431d4,'23269420'),(0x431d8,'1545'),(0x431da,'b240'),
(0x431dc,'2244'),(0x431de,'9244'),(0x431e0,'4101'),(0x431e2,'8280'),
(0x431e4,'0347e5ff'),(0x431e8,'9307f00f'),(0x431ec,'6306f700'),
(0x431f0,'23269420'),(0x431f4,'1145'),(0x431f6,'d5b7'),
(0x431f8,'97d0fb1f'),(0x431fc,'e78080f1'),(0x43200,'0145'),
(0x43202,'23269420'),(0x43206,'d1bf')]


def check(condition, message):
    if not condition:
        raise ValueError(message)


def sign(n, bits):
    return n - (1 << bits) if n & (1 << (bits - 1)) else n


def cb_target(pc, h):
    imm = ((h >> 12 & 1) << 8 | (h >> 10 & 3) << 3 | (h >> 5 & 3) << 6 |
           (h >> 3 & 3) << 1 | (h >> 2 & 1) << 5)
    return pc + sign(imm, 9)


def cj_target(pc, h):
    imm = ((h >> 12 & 1) << 11 | (h >> 11 & 1) << 4 | (h >> 9 & 3) << 8 |
           (h >> 8 & 1) << 10 | (h >> 7 & 1) << 6 | (h >> 6 & 1) << 7 |
           (h >> 3 & 7) << 1 | (h >> 2 & 1) << 5)
    return pc + sign(imm, 12)


def branch_target(pc, w):
    imm = ((w >> 31 & 1) << 12 | (w >> 25 & 63) << 5 |
           (w >> 8 & 15) << 1 | (w >> 7 & 1) << 11)
    return pc + sign(imm, 13)


def inspect(raw):
    """Validate original identity, slot and entire bounded body; return static edges."""
    check(len(raw) == 0x2ea66 and sha256(raw).hexdigest() == DIGEST, 'carrier identity')
    return _inspect_bytes(raw)


def _inspect_bytes(raw):
    """Structural checks without identity; for in-memory mutation tests only."""
    def get(pc, size):
        start = pc - BASE
        check(start >= 0 and start + size <= len(raw), 'out of range')
        return raw[start:start + size]
    slot = int.from_bytes(get(0x40068, 4), 'little')
    check(slot == 0x431ba, 'slot')
    end = 0x431ba
    for pc, encoded in ROWS:
        b = bytes.fromhex(encoded)
        check(pc == end and get(pc, len(b)) == b, f'body at {pc:#x}')
        end += len(b)
    check(end == 0x43208, 'body end')
    u16 = lambda p: int.from_bytes(get(p, 2), 'little')
    u32 = lambda p: int.from_bytes(get(p, 4), 'little')
    edges = (cb_target(0x431d2, u16(0x431d2)), branch_target(0x431ec, u32(0x431ec)),
             cj_target(0x431f6, u16(0x431f6)), cj_target(0x43206, u16(0x43206)))
    check(edges == (0x431e4, 0x431f8, 0x431da, 0x431da), 'branch targets')
    auipc, jalr = u32(0x431f8), u32(0x431fc)
    target = (0x431f8 + sign(auipc & 0xfffff000, 32) + sign(jalr >> 20, 12)) & 0xfffffffe
    check(target == 0x20000110 and jalr & 0xfffff == 0x080e7, 'external call')
    check(u16(0x431e2) == 0x8082, 'return')
    return {'slot': slot, 'body': (0x431ba, end), 'edges': edges,
            'return': 0x431e2, 'call': (0x431f8, 0x431fc, target)}


def main():
    print(inspect(CARRIER.read_bytes()))


if __name__ == '__main__':
    main()
