"""Read-only, deliberately incomplete static survey; never executes target code."""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FW = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SOURCE = ROOT / 'experiments/tsl9-v4160-startup/src/gatt_ingress_native.c'
PINS = ((FW, '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'),
        (SOURCE, 'b0ce97f95bb7f88e0c7ad2d76c46d6c6303176612c2b12ffa7e02df7b2092c08'))
EXCLUDED = ((0x1441c, 0x1443e), (0x14774, 0x147ae), (0x14800, 0x14812),
            (0x149fc, 0x14a1e), (0x14a96, 0x14a9e))
START, END, BASE = 0x14a40, 0x14a56, 0x8000
ROWS = ((0x14a40, '9375f90f'), (0x14a44, '2285'),
        (0x14a46, 'ef40df8a'), (0x14a4a, '631705e4'),
        (0x14a4e, '9305400a'), (0x14a52, '6ff02ff5'))


def need(value, message):
    if not value:
        raise ValueError(message)


def signed(value, width):
    return value - (1 << width) if value & (1 << (width - 1)) else value


def main():
    snapshots = {path: path.read_bytes() for path, _ in PINS}
    for path, digest in PINS:
        need(hashlib.sha256(snapshots[path]).hexdigest() == digest, 'input hash: ' + str(path))
    data = snapshots[FW]
    need(len(data) == 76800, 'BIN length')
    need(0x14056 <= START < END <= 0x14c8a, 'scope')
    need(all(END <= lo or START >= hi for lo, hi in EXCLUDED), 'overlap')
    pos = START
    for pc, raw in ROWS:
        b = bytes.fromhex(raw)
        need(pc == pos and data[pc-BASE:pc-BASE+len(b)] == b, 'PIN at ' + hex(pc))
        pos += len(b)
    need(pos == END, 'coverage')
    w = int.from_bytes(bytes.fromhex(ROWS[3][1]), 'little')
    imm = ((w >> 31) << 12) | (((w >> 7) & 1) << 11) | (((w >> 25) & 63) << 5) | (((w >> 8) & 15) << 1)
    need((w & 127, (w >> 12) & 7, (w >> 15) & 31, (w >> 20) & 31) == (0x63, 1, 10, 0), 'branch fields')
    target = 0x14a4a + signed(imm, 13)
    need(target == 0x14098, 'branch PC')
    # Count matching source annotations; this is only an inventory, not proof of
    # preprocessing, reachability, or completeness of control flow.
    text = snapshots[SOURCE].decode('utf-8')
    pattern = r'\.([24])byte 0x([0-9a-f]+) # original PC 0x([0-9a-f]+)'
    count = 0
    for size, value, address in re.findall(pattern, text):
        pc, n = int(address, 16), int(size)
        if 0x14056 <= pc and pc+n <= 0x14c8a:
            need(int(value, 16).to_bytes(n, 'little') == data[pc-BASE:pc-BASE+n], 'source annotation ' + hex(pc))
            count += 1
    for path, original in snapshots.items():
        need(path.read_bytes() == original, 'input changed: ' + str(path))
    print(json.dumps({'passed': False, 'status': 'partial-not-approved',
                      'candidate': ['0x14a40', '0x14a56'],
                      'branch': {'rs1': 'a0', 'rs2': 'zero', 'target': hex(target), 'fallthrough': '0x14a4e'},
                      'matching_source_annotations': count,
                      'blockers': ['callee effects and frame assumptions not established',
                                   'complete instruction field decode and independent oracle missing',
                                   'guarded C11/C++17 tests and compiled mutants missing']}))


try:
    main()
except Exception as exc:
    print(json.dumps({'passed': False, 'status': 'error', 'error': str(exc)}), file=sys.stderr)
sys.exit(1)
