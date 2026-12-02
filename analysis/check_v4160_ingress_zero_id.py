"""Conditional zero-return substitution in ingress headers; static/algebraic, not emulation."""
from hashlib import sha256
from pathlib import Path

image = Path('firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin').read_bytes()
def check(ok, text):
    if not ok:
        raise ValueError(text)
check(sha256(image).hexdigest() == '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667', 'image')
code = bytes.fromhex('8347110113f787010de7034641019d463d8a1307f6ff1377f70f63ece600034501019583a6860e05930551015d8defc0ef8c')
check(image[0x16acc-0x8000:0x16afe-0x8000] == code, 'guard bytes')
def accepted(b1, b4):
    return not (b1 & 24) and 1 <= (b4 & 15) <= 8
def id_of(b0, b1):
    return (b0 << 3) | (b1 >> 5)
changed0 = changed1 = total = 0
for b0 in range(256):
    for b1 in range(256):
        if not accepted(b1, 1):
            continue
        old = id_of(b0, b1)
        check(accepted(0, 1), 'substitute rejected')
        check(id_of(0, b1) == old % 8, 'first byte')
        check(id_of(b0, 0) == (old // 8) * 8, 'second byte')
        total += 1
        changed0 += old != id_of(0, b1)
        changed1 += old != id_of(b0, 0)
check((total, changed0, changed1) == (16384, 16320, 14336), 'counts')
check(id_of(0x28, 0xa0) == 325 and id_of(0x28, 0) == 320, 'example')
print('PASS: 16384 accepted headers; zero first byte changes 16320, zero second changes 14336; 325 -> 320')
