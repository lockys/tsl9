"""Bounded transfer readiness model for 0x16896, pinned bytes; not CPU emulation."""
from hashlib import sha256
from pathlib import Path

image = Path('firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin').read_bytes()
def check(value, message):
    if not value:
        raise ValueError(message)
check(sha256(image).hexdigest() == '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667', 'identity')
code = bytes.fromhex('9307f00fb736014003d78600098b15c3420541812396a6009307f00fb736014003d78600058b01cf03d5c6001375f50f8280fd1793f7f70fe1fb01458280fd1793f7f70ff1ffd5bf')
check(image[0x16896-0x8000:0x168de-0x8000] == code, 'instruction bytes')

def transfer(first, second, received):
    # Positions 1..255 mean first ready sample; 0 means no ready sample.
    if first == 0:
        return 0, 255, 0, False
    if second == 0:
        return 0, first, 255, True
    return received & 255, first, second, True

for first in range(256):
    for second in range(256):
        result, n1, n2, wrote = transfer(first, second, 0xa5)
        check(n1 == (first or 255), 'first read count')
        check(n2 == (0 if first == 0 else (second or 255)), 'second read count')
        check(wrote == (first != 0), 'write gate')
        check(result == (0xa5 if first and second else 0), 'return')
check(transfer(1, 1, 0)[0] == transfer(0, 0, 0xa5)[0] == transfer(1, 0, 0xa5)[0], 'ambiguous zero')
print('PASS: pinned transfer slice; 65536 readiness pairs; timeout/zero ambiguity')
