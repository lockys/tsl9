"""Execute pinned firmware instructions and compare a compiled host model."""
import argparse
import hashlib
import itertools
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
MASK = 0xffffffff
INDEX, COUNT, OUT = 0x2000bf28, 0x2000bf29, 0x20002000
GP, CFG, SP, STOP = 0x20001000, 0x20001100, 0x20003000, 0xfffffffe


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def sx(x, bits):
    return x - (1 << bits) if x & (1 << (bits - 1)) else x


def run(code, case, synthetic=None):
    enabled, secondary, config, index, countdown, out = case
    ram = {0x2000bf26: enabled, 0x2000bf25: secondary, INDEX: index,
           COUNT: countdown, OUT: out, CFG + 1: config}
    for i, b in enumerate(CFG.to_bytes(4, 'little')):
        ram[GP + 0x54 + i] = b
    for addr in range(SP - 32, SP):
        ram[addr] = 0xa5
    r = [0] * 32
    r[1], r[2], r[3], r[8], r[9], r[10] = STOP, SP, GP, 0x12345678, 0x87654321, OUT
    pc, events = 0xc7e8, []

    def snapshot(kind, value):
        events.append((kind, value, ram[0x2000bf26], ram[0x2000bf25],
                       ram[CFG + 1], ram[INDEX], ram[COUNT], ram[OUT]))

    def load(addr, n):
        require(all(addr + j in ram for j in range(n)), 'unmapped read %#x' % addr)
        return sum(ram[addr + j] << (j * 8) for j in range(n))

    def store(addr, n, value):
        require(all(addr + j in ram for j in range(n)), 'unmapped write %#x' % addr)
        require((SP - 32 <= addr and addr + n <= SP) or
                (n == 1 and addr in (INDEX, COUNT, OUT)),
                'unexpected guest write %#x width %d' % (addr, n))
        for j in range(n):
            ram[addr + j] = (value >> (j * 8)) & 255
        if n == 1 and addr in (INDEX, COUNT, OUT):
            snapshot({INDEX: 1, COUNT: 2, OUT: 4}[addr], value & 255)

    for _ in range(100):
        if pc == STOP:
            require(r[2] == SP and r[8] == 0x12345678 and r[9] == 0x87654321, 'ABI restore')
            return (r[10], ram[0x2000bf26], ram[0x2000bf25], ram[CFG + 1],
                    ram[INDEX], ram[COUNT], ram[OUT], events)
        if pc == 0xc7aa:
            require(r[10] == 0 and r[1] == 0xc888, 'unexpected hook ABI')
            snapshot(3, r[10])
            if synthetic and synthetic[2]: ram[COUNT] = 7
            pc = r[1]
            continue
        if synthetic and pc in (0x8202, 0x82a8, 0xfaf8, 0xfa7c):
            ret, byte, effects = synthetic
            kind, link = {0x8202: (5, 0xc830), 0x82a8: (6, 0xc83c),
                          0xfaf8: (7, 0xc84c), 0xfa7c: (8, 0xc852)}[pc]
            require(r[1] == link, 'provider link')
            if pc == 0x8202:
                require(r[10] == OUT, '8202 input ABI: expected output pointer')
                value = r[10]
            elif pc == 0x82a8:
                require((r[10], r[11], r[12]) == (1, 8, SP - 28), '82a8 ABI')
                value = byte
            elif pc == 0xfa7c:
                require(r[10] == SP - 28, 'fa7c ABI')
                value = ram[SP - 26]
            else:
                value = r[10]
            snapshot(kind, value)
            if pc == 0x8202:
                r[10] = ret
                if effects: ram[COUNT] = 1
            elif pc == 0x82a8:
                ram[SP - 26] = byte
            elif pc == 0xfaf8 and effects: ram[COUNT] = 2
            elif pc == 0xfa7c and effects: ram[COUNT] = 1
            pc = r[1]
            continue
        require(0xc7e8 <= pc < 0xc8a2 and pc % 2 == 0, 'unexpected PC %#x' % pc)
        off = pc - 0xc7e8
        ins = int.from_bytes(code[off:off + 2], 'little')
        width = 2 if ins & 3 != 3 else 4
        require(off + width <= len(code), 'truncated fetch')
        ins = int.from_bytes(code[off:off + width], 'little')
        oldpc, pc = pc, pc + width
        rd, rs1, rs2, f = (ins >> 7) & 31, (ins >> 15) & 31, (ins >> 20) & 31, (ins >> 12) & 7
        if width == 4:
            op = ins & 127
            if op == 0x6f:
                val = (((ins >> 31) & 1) << 20) | (((ins >> 21) & 0x3ff) << 1) | (((ins >> 20) & 1) << 11) | (((ins >> 12) & 255) << 12)
                r[rd] = pc
                pc = oldpc + sx(val, 21)
            elif op == 0x17: r[rd] = oldpc + (ins & 0xfffff000)
            elif op == 0x03 and f == 4: r[rd] = load((r[rs1] + sx(ins >> 20, 12)) & MASK, 1)
            elif op == 0x13 and f in (0, 7):
                imm = sx(ins >> 20, 12)
                r[rd] = r[rs1] + imm if f == 0 else r[rs1] & imm
            elif op == 0x23 and f == 0:
                imm = sx(((ins >> 25) << 5) | ((ins >> 7) & 31), 12)
                store((r[rs1] + imm) & MASK, 1, r[rs2])
            elif op == 0x33 and f == 3 and ins >> 25 == 0:
                r[rd] = int(r[rs1] < r[rs2])
            elif op == 0x33 and f == 6 and ins >> 25 == 1:
                a, b = sx(r[rs1], 32), sx(r[rs2], 32)
                require(a >= 0 and b > 0, 'REM outside bounded domain')
                r[rd] = a % b
            else: raise RuntimeError('unsupported 32-bit %#x at %#x' % (ins, oldpc))
        else:
            q, f3 = ins & 3, ins >> 13
            imm = sx(((ins >> 2) & 31) | (((ins >> 12) & 1) << 5), 6)
            if q == 0 and f3 == 0:
                offset = (((ins >> 7) & 15) << 6) | (((ins >> 11) & 3) << 4) | (((ins >> 5) & 1) << 3) | (((ins >> 6) & 1) << 2)
                require(offset != 0, 'reserved C.ADDI4SPN')
                r[8 + ((ins >> 2) & 7)] = r[2] + offset
            elif q == 1 and f3 == 0: r[rd] += imm
            elif q == 1 and f3 == 2: r[rd] = imm
            elif q == 1 and f3 == 3 and rd == 2:
                val = (((ins >> 12) & 1) << 9) | (((ins >> 6) & 1) << 4) | (((ins >> 5) & 1) << 6) | (((ins >> 3) & 3) << 7) | (((ins >> 2) & 1) << 5)
                r[2] += sx(val, 10)
            elif q == 1 and f3 == 4 and ((ins >> 10) & 3) == 2:
                reg = 8 + ((ins >> 7) & 7); r[reg] &= imm
            elif q == 1 and f3 in (6, 7):
                val = (((ins >> 12) & 1) << 8) | (((ins >> 10) & 3) << 3) | (((ins >> 5) & 3) << 6) | (((ins >> 3) & 3) << 1) | (((ins >> 2) & 1) << 5)
                if (r[8 + ((ins >> 7) & 7)] == 0) == (f3 == 6): pc = oldpc + sx(val, 9)
            elif q == 1 and f3 in (1, 5):
                val = (((ins >> 12) & 1) << 11) | (((ins >> 11) & 1) << 4) | (((ins >> 9) & 3) << 8) | (((ins >> 8) & 1) << 10) | (((ins >> 7) & 1) << 6) | (((ins >> 6) & 1) << 7) | (((ins >> 3) & 7) << 1) | (((ins >> 2) & 1) << 5)
                if f3 == 1: r[1] = pc
                pc = oldpc + sx(val, 12)
            elif q == 0 and f3 == 2:
                base, dest = 8 + ((ins >> 7) & 7), 8 + ((ins >> 2) & 7)
                offset = (((ins >> 10) & 7) << 3) | (((ins >> 6) & 1) << 2) | (((ins >> 5) & 1) << 6)
                r[dest] = load(r[base] + offset, 4)
            elif q == 2 and f3 == 6:
                offset = (((ins >> 9) & 15) << 2) | (((ins >> 7) & 3) << 6)
                store(r[2] + offset, 4, r[(ins >> 2) & 31])
            elif q == 2 and f3 == 2:
                require(rd != 0, 'reserved C.LWSP rd=x0')
                offset = (((ins >> 12) & 1) << 5) | (((ins >> 4) & 7) << 2) | (((ins >> 2) & 3) << 6)
                r[rd] = load(r[2] + offset, 4)
            elif q == 2 and f3 == 4 and not (ins & 0x1000):
                source = (ins >> 2) & 31
                require(rd != 0, 'reserved or hint C.JR/C.MV rd=x0')
                if source: r[rd] = r[source]
                else: pc = r[rd] & ~1
            else: raise RuntimeError('unsupported compressed %#x at %#x' % (ins, oldpc))
        r = [v & MASK for v in r]; r[0] = 0
    raise RuntimeError('instruction budget exceeded')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('executable', type=Path)
    args = parser.parse_args()
    image = BIN.read_bytes()
    require(hashlib.sha256(image).hexdigest() == SHA, 'firmware SHA-256 mismatch')
    code = image[0xc7e8 - 0x8000:0xc8a2 - 0x8000]
    cases = [(0, secondary, config, index, count, out)
             for secondary, config, index, count, out in itertools.product((0, 1, 255), (0, 4, 255), (0, 255), (0, 1, 2, 255), (1, 0xa5))]
    cases += [(enabled, 0, config, index, count, out)
              for enabled, config, index, count, out in itertools.product((1, 2, 255), (0, 1, 2, 3, 0xf8, 0xf9, 0xfa, 0xfb), range(256), (0, 1, 2, 255), (1, 0xa5))]
    # Representative nonzero secondary values across enabled paths, kept bounded.
    cases += [(enabled, secondary, config, index, count, out)
              for enabled, secondary, config, index, count, out in
              itertools.product((1, 2, 255), (1, 255), (0, 2, 3, 0xfb),
                                (0, 1, 254, 255), (0, 1, 2), (1, 0xa5))]
    # Independent hand-checked anchors include 255 + 1 = 256, not byte wrap.
    anchors = {
        (0, 0, 0, 255, 1, 0xa5): (0, 255, 1, 0xa5, []),
        (0, 1, 0, 255, 1, 0xa5): (1, 255, 1, 1, [(4, 1)]),
        (1, 0, 2, 255, 1, 0xa5): (2, 1, 1, 1, [(1, 1), (4, 1)]),
        (1, 0, 3, 255, 1, 0xa5): (1, 0, 0, 1, [(1, 0), (2, 0), (3, 0), (4, 1)]),
    }
    for case, expected in anchors.items():
        state = list(case)
        snapshots = []
        for kind, value in expected[-1]:
            if kind in (1, 2, 4):
                state[{1: 3, 2: 4, 4: 5}[kind]] = value
            snapshots.append((kind, value, *state))
        expanded = (expected[0],) + case[:3] + expected[1:-1] + (snapshots,)
        require(run(code, case) == expanded, 'oracle anchor mismatch: %r' % (case,))
    for bad in (0x8002, 0x4002):  # reserved C.JR x0 and C.LWSP x0
        try:
            run(bad.to_bytes(2, 'little') + code[2:], cases[0])
        except RuntimeError as exc:
            require('reserved' in str(exc), 'wrong decoder failure: %s' % exc)
        else:
            raise RuntimeError('accepted malformed compressed instruction %#x' % bad)
    data = ''.join(' '.join(map(str, c)) + '\n' for c in cases)
    proc = subprocess.run([str(args.executable.resolve())], input=data, text=True, capture_output=True, check=True)
    lines = proc.stdout.splitlines()
    require(len(lines) == len(cases), 'driver result count')
    for case, line in zip(cases, lines):
        ev, result = line.split('|')
        observed = tuple(map(int, result.split())) + ([tuple(map(int, x.split(':'))) for x in ev.split()],)
        expected = run(code, case)
        require(observed == expected, 'case %r: model %r != interpreter %r' % (case, observed, expected))
    unsupported_cases = list(itertools.product((1, 2, 255), (0, 255), (4, 5, 7, 255), (0, 255), (0, 1, 255), (1, 165)))
    unsupported = subprocess.run([str(args.executable.resolve())], input=''.join(' '.join(map(str, c)) + '\n' for c in unsupported_cases), text=True, capture_output=True, check=True)
    lines = unsupported.stdout.splitlines()
    require(len(lines) == len(unsupported_cases), 'unsupported result count')
    for case, line in zip(unsupported_cases, lines):
        require(line.strip() == '| -1 ' + ' '.join(map(str, case)), 'unsupported path must be effect-free: %r' % (case,))
    null_cases = [(0, 0, 0, 255, 1, 165), (0, 1, 4, 255, 1, 165),
                  (1, 255, 3, 255, 1, 165), (1, 1, 4, 255, 1, 165)]
    null_proc = subprocess.run([str(args.executable.resolve()), '--null'],
                               input=''.join(' '.join(map(str, c)) + '\n' for c in null_cases),
                               text=True, capture_output=True, check=True)
    null_lines = null_proc.stdout.splitlines()
    require(len(null_lines) == len(null_cases), 'null observer result count')
    for case, line in zip(null_cases, null_lines):
        expected = (-1,) + case if case[0] and case[2] & 4 else run(code, case)[:-1]
        require(line.strip() == '| ' + ' '.join(map(str, expected)), 'null observer: %r: %s' % (case, line))
    print('PASS: SHA-256 %s; %d differential cases; unsupported and null observer paths' % (SHA, len(cases)))


if __name__ == '__main__':
    main()
