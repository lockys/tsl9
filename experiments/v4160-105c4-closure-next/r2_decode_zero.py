#!/usr/bin/env python3
"""Static, fail-closed rasm2 cross-check of the selected RV32IC instructions."""
import hashlib
import subprocess
from pathlib import Path

TOOL = r'C:\Users\locky\Tools\radare2\bin\rasm2.exe'
BIN = Path(__file__).resolve().parents[2] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA256 = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
# PC, byte length, exact rasm2 dialect. Aliases are documented in the report.
EXPECTED = (
    (0x10944, 2, 'addi sp, sp, -16'),
    (0x10946, 2, 'sw s0, 8(sp)'),
    (0x10948, 2, 'mv a1, a0'),
    (0x1094a, 2, 'mv s0, a0'),
    (0x1094c, 4, 'auipc a0, 0x0'),
    (0x10950, 4, 'addi a0, a0, -904'),
    (0x10954, 2, 'sw ra, 12(sp)'),
    (0x10956, 4, 'jal ra, 0x1083c'),
    (0x1083c, 2, 'addi sp, sp, -16'),
    (0x1083e, 2, 'mv a5, a0'),
    (0x10840, 2, 'mv a0, a1'),
    (0x10842, 2, 'sw s0, 8(sp)'),
    (0x10844, 2, 'sw ra, 12(sp)'),
    (0x10846, 2, 'jalr a5'),
    (0x105c4, 4, 'lbu a0, 3(a0)'),
    (0x105c8, 2, 'addi a0, a0, -4'),
    (0x105ca, 4, 'seqz a0, a0'),
    (0x105ce, 2, 'ret'),
    (0x10848, 2, 'mv s0, a0'),
    (0x1084a, 2, 'beqz a0, 0x10866'),
    (0x10866, 2, 'mv a0, s0'),
    (0x10868, 2, 'lw ra, 12(sp)'),
    (0x1086a, 2, 'lw s0, 8(sp)'),
    (0x1086c, 2, 'addi sp, sp, 16'),
    (0x1086e, 2, 'ret'),
    (0x1095a, 2, 'beqz a0, 0x109bc'),
)

# Exact selected windows: byte identity is stricter than semantic equivalence.
WINDOWS = (
    (0x10944, bytes.fromhex('411122c4aa852a8417050000130585c706c6eff07fee')),
    (0x1083c, bytes.fromhex('4111aa872e8522c406c682972a8411cd')),
    (0x105c4, bytes.fromhex('034535007115133515008280')),
    (0x10866, bytes.fromhex('2285b240224441018280')),
    (0x1095a, bytes.fromhex('2dc1')),
)

class DecodeError(Exception):
    pass


def decode(blob, pc, tool=TOOL):
    try:
        result = subprocess.run([tool, '-a', 'riscv', '-b', '32', '-s', hex(pc),
                                 '-d', blob.hex()], capture_output=True, text=True,
                                timeout=10, check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        raise DecodeError('rasm2 execution failed') from exc
    if result.returncode != 0 or result.stderr.strip():
        raise DecodeError('rasm2 error: exit %s stderr %r' % (result.returncode, result.stderr))
    lines = result.stdout.strip().splitlines()
    if len(lines) != 1 or not lines[0].strip():
        raise DecodeError('invalid rasm2 output')
    return lines[0].strip()


def verify(raw, tool=TOOL):
    if len(raw) != 76800 or hashlib.sha256(raw).hexdigest() != SHA256:
        raise DecodeError('image identity')
    for pc, expected in WINDOWS:
        offset = pc - 0x8000
        if raw[offset:offset + len(expected)] != expected:
            raise DecodeError('window identity at %#x' % pc)
    # Independent known RV32C examples, including a PC-relative branch. A tool
    # that ignores compressed instructions or the specified PC must not pass.
    for pc, data, expected in ((0x1000, '8280', 'ret'),
                               (0x1000, '7115', 'addi a0, a0, -4'),
                               (0x1084a, '11cd', 'beqz a0, 0x10866'),
                               (0x1000, '11cd', 'beqz a0, 0x101c')):
        if decode(bytes.fromhex(data), pc, tool) != expected:
            raise DecodeError('RV32C capability probe failed')
    rows = []
    for pc, size, expected in EXPECTED:
        offset = pc - 0x8000
        blob = raw[offset:offset + size]
        if len(blob) != size or (4 if blob[0] & 3 == 3 else 2) != size:
            raise DecodeError('instruction size at %#x' % pc)
        actual = decode(blob, pc, tool)
        if actual != expected:
            raise DecodeError('instruction mismatch at %#x: %r != %r' % (pc, actual, expected))
        rows.append((pc, blob.hex(), actual))
    return rows


def main():
    try:
        rows = verify(BIN.read_bytes())
    except (OSError, DecodeError) as exc:
        print('CANNOT VERIFY: %s' % exc)
        return 1
    for pc, blob, text in rows:
        print('%#x %s %s' % (pc, blob, text))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
