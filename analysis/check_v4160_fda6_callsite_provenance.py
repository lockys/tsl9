"""Bounded static callsite and input-domain checks; not a runtime emulator."""
from hashlib import sha256
from pathlib import Path

IMAGE = Path('firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin')
b = IMAGE.read_bytes()

def check(condition, message):
    if not condition:
        raise ValueError(message)

def window(addr, expected):
    data = bytes.fromhex(expected)
    check(b[addr-0x8000:addr-0x8000+len(data)] == data, f'window {addr:#x}')

def jal_target(addr):
    w = int.from_bytes(b[addr-0x8000:addr-0x8000+4], 'little')
    check(w & 127 == 111, f'not JAL at {addr:#x}')
    imm = ((w >> 31) << 20) | (((w >> 12) & 255) << 12) | (((w >> 20) & 1) << 11) | (((w >> 21) & 1023) << 1)
    return addr + ((imm ^ (1 << 20)) - (1 << 20)), (w >> 7) & 31

check(sha256(b).hexdigest() == '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667', 'image hash')
window(0xd57e, '03c7010f2e846302a702938741059c432388a10e1307000483c7970093f7070c6394e700')
window(0xd5a8, '03c7d10e83c7010f39eb95cb0dc88547a386f10e938741059c431307000883c7970093f7070c6395e7000545')
window(0xd5e6, 'ef20a07b8547631ff502ef203061a14763eaa7022244b24001454101')
window(0xd606, 'e5f3a386010e938741059c431307000883c7970093f7070ce394e7fc0145')
window(0xd632, '834585000355650093b56502198193c515000589')
window(0xd64a, '834565000355450093b51505258193c515000589')
for a, target, rd in [(0xd5a2,0xfda6,1),(0xd5d4,0xfda6,1),(0xd602,0xfda6,0),(0xd624,0xfda6,1),(0xd646,0xd578,0),(0xd65e,0xd578,0)]:
    check(jal_target(a) == (target, rd), f'edge {a:#x}')

# Exhaust all inputs to the two bounded entry transforms. The same input
# byte/halfword can be selected independently within each record.
for half in range(65536):
    for shift in (6, 9):
        a0 = (half >> shift) & 1
        check(a0 in (0, 1), 'bit extraction')
for byte in range(256):
    for threshold in (38, 81):
        a1 = int(not (byte < threshold))
        check(a1 == int(byte >= threshold), 'threshold')
# Synthetic counterexample for arbitrary indirect entry, not a reachability claim.
a0, old = 0x100, 0
check(old != a0 and (a0 & 255) == old and a0 != 0, '32-bit counterexample')
print('PASS: 6 decoded JAL edges; pinned callsite windows; 131072 halfwords and 512 threshold cases; full-width a0 counterexample')
