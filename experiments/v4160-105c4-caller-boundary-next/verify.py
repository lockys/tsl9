#!/usr/bin/env python3
"""Read-only verification and bounded disassembly; not a reachability analysis."""
import hashlib
import re
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
RASM = Path(r'C:\Users\locky\Tools\radare2\bin\rasm2.exe')
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE = 0x8000
WINDOWS = ((0x1056e, 0x1059c), (0x1074c, 0x10816),
           (0x1083c, 0x10870), (0x10944, 0x109c4),
           (0x10b60, 0x10bf8), (0x153ee, 0x15402))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify(data):
    require(len(data) == 76800, 'BIN length mismatch')
    require(hashlib.sha256(data).hexdigest() == SHA, 'BIN hash mismatch')
    # Independent bit-field check of three 32-bit control-flow edges. No disassembler used.
    for pc, opcode, funct3, rd, target in ((0x10b7e, 0x63, 0, None, 0x10bc2),
                                            (0x10bda, 0x6f, None, 1, 0x107c6),
                                            (0x153f6, 0x6f, None, 0, 0x10944)):
        w = int.from_bytes(data[pc-BASE:pc-BASE+4], 'little')
        require(w & 127 == opcode, 'edge opcode mismatch')
        if opcode == 0x63:
            require((w >> 12) & 7 == funct3, 'branch condition mismatch')
            require((w >> 15) & 31 == 15 and (w >> 20) & 31 == 13, 'branch registers mismatch')
            imm = ((w >> 31 & 1) << 12 | (w >> 7 & 1) << 11 |
                   (w >> 25 & 63) << 5 | (w >> 8 & 15) << 1)
            bits = 13
        else:
            require((w >> 7) & 31 == rd, 'link register mismatch')
            imm = ((w >> 31 & 1) << 20 | (w >> 12 & 255) << 12 |
                   (w >> 20 & 1) << 11 | (w >> 21 & 1023) << 1)
            bits = 21
        if imm & (1 << (bits - 1)):
            imm -= 1 << bits
        require(pc + imm == target, 'edge target mismatch')


def verify_capture(data, capture):
    """Check captured coverage, addresses and bytes, not instruction semantics."""
    lines = iter(capture.splitlines())
    for index, (start, end) in enumerate(WINDOWS):
        header = 'window [%#x,%#x)' % (start, end)
        for line in lines:
            if line == header:
                break
            # Only the initial receipt and blank separators may precede a window.
            require((index == 0 and not line.lstrip().startswith(('window ', '0x'))) or not line.strip(),
                    'capture window mismatch')
        else:
            raise ValueError('capture window missing')
        pc = start
        while pc < end:
            line = next(lines, '')
            match = re.fullmatch(r'\s*(0x[0-9a-fA-F]+)\s+([24])\s+([0-9a-fA-F]+)\s+\S.*', line)
            require(match is not None, 'invalid capture instruction')
            address, size, encoded = match.groups()
            size = int(size)
            require(int(address, 16) == pc and pc + size <= end, 'capture address mismatch')
            require(len(encoded) == size * 2 and bytes.fromhex(encoded) == data[pc-BASE:pc-BASE+size],
                    'capture bytes mismatch')
            pc += size
    require(not any(line.strip() for line in lines), 'unexpected capture content')


def main():
    require(len(sys.argv) == 1, 'usage: verify.py')
    data = BIN.read_bytes()
    verify(data)
    verify_capture(data, Path(__file__).with_name('disassembly.txt').read_text(encoding='utf-8'))
    print('Pinned BIN and captured addresses/bytes verified; disassembly semantics remain tool-dependent.')
    print('Selected B/JAL bit fields independently checked.')
    version = subprocess.run([str(RASM), '-v'], capture_output=True, text=True, check=True)
    print(version.stdout.strip())
    for start, end in WINDOWS:
        print('\nwindow [%#x,%#x)' % (start, end))
        result = subprocess.run([str(RASM), '-a', 'riscv', '-b', '32', '-s', hex(start),
                                 '-D', data[start-BASE:end-BASE].hex()],
                                capture_output=True, text=True, check=True)
        require(result.stdout.strip(), 'empty disassembly')
        print(result.stdout.strip())


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print('FAIL: ' + str(exc), file=sys.stderr)
        sys.exit(1)
