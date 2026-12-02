"""Offline static evidence only. Never execute firmware, target objects, or host code."""
from pathlib import Path
import hashlib
import json
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
RAW = bytes.fromhex('9787ff1f9387a76d9786ff1f83d6466d3e876380d40e83d76700e395f43a8547d1a8')


def require(x, message):
    if not x:
        raise ValueError(message)


def sx(x, n):
    return x - (1 << n) if x & (1 << (n-1)) else x


def branch(w, pc):
    imm = ((w >> 31) & 1) << 12 | ((w >> 7) & 1) << 11 | ((w >> 25) & 63) << 5 | ((w >> 8) & 15) << 1
    return pc + sx(imm, 13)


def cj(h, pc):
    imm = ((h >> 12) & 1) << 11 | ((h >> 11) & 1) << 4 | ((h >> 9) & 3) << 8 | ((h >> 8) & 1) << 10 | ((h >> 7) & 1) << 6 | ((h >> 6) & 1) << 7 | ((h >> 3) & 7) << 1 | ((h >> 2) & 1) << 5
    return pc + sx(imm, 12)


def source_guard(source):
    # Text-only heuristic; comments and unrelated code can satisfy it.
    return ('if (s1 == r.a3)' in source and 'r.read2_required = 1;' in source
            and 'r.a5 = second;' in source and source.index('r.a5 = second;') > source.index('r.read2_required = 1;'))


def main():
    before = BIN.read_bytes()
    require(len(before) == 76800 and hashlib.sha256(before).hexdigest() == SHA, 'BIN identity')
    require(before[0xc0ba:0xc0dc] == RAW, 'instruction bytes')
    u = lambda off: int.from_bytes(RAW[off:off+4], 'little')
    require(u(0) == 0x1fff8797 and u(4) == 0x6da78793, 'auipc/addi fields')
    require(0x140ba + (u(0) & 0xfffff000) + sx(u(4) >> 20, 12) == 0x2000c794, 'A')
    require(u(8) == 0x1fff8697 and u(12) == 0x6d46d683, 'auipc/lhu fields')
    require(0x140c2 + (u(8) & 0xfffff000) + sx(u(12) >> 20, 12) == 0x2000c796, 'first address')
    require(RAW[16:18] == bytes.fromhex('3e87') and u(22) == 0x0067d783 and RAW[30:32] == bytes.fromhex('8547'), 'mv/lhu/li')
    require(u(18) == 0x0ed48063 and branch(u(18), 0x140cc) == 0x141ac, 'beq')
    require(u(26) == 0x3af495e3 and branch(u(26), 0x140d4) == 0x14c7e, 'bne')
    require(cj(int.from_bytes(RAW[32:34], 'little'), 0x140da) == 0x141ae, 'c.j')
    source = (HERE / 'model.c').read_text(encoding='utf-8')
    require(source_guard(source), 'conditional source guard')
    require(BIN.read_bytes() == before, 'BIN changed')
    print(json.dumps({'static_checks': True, 'riscv_codegen_only': False, 'bounded_host_checks': False, 'compiled_mutants': False, 'independent_isa_oracle': False, 'passed': False}))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError) as exc:
        print(json.dumps({'static_checks': False, 'passed': False, 'error': str(exc)}), file=sys.stderr)
    sys.exit(1)
