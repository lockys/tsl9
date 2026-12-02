"""Static instruction pins and synthetic queue model; not CPU or device emulation."""
from hashlib import sha256
from pathlib import Path

image = Path('firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin').read_bytes()
def check(ok, message):
    if not ok:
        raise ValueError(message)
check(sha256(image).hexdigest() == '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667', 'image identity')
for start, hexbytes in ((0x12be8, '03580400420813580801631508022310a4002301c400b7070400fc470d07b6843385e8008297a3059400'),
                        (0x12c8c, '83570400c207c183a9cf7330098083a7c9043146a2852800829723100400')):
    data = bytes.fromhex(hexbytes)
    check(image[start-0x8000:start-0x8000+len(data)] == data, 'instruction pin')

# Synthetic provider is assumed to return, copy exactly one byte and touch no ID.
for free in range(32):
    rows = [bytearray(12) for _ in range(32)]
    for i in range(free):
        rows[i][0] = 1
    index = next(i for i, row in enumerate(rows) if int.from_bytes(row[:2], 'little') == 0)
    check(index == free, 'first free')
    row = rows[index]
    row[:2] = (0).to_bytes(2, 'little')
    row[2], row[3], row[11] = 1, 0xa5, 0x42
    check(int.from_bytes(row[:2], 'little') == 0, 'zero must remain marker')
    check(index not in [i for i, r in enumerate(rows) if int.from_bytes(r[:2], 'little')], 'consumer must skip')
    check(next(i for i, r in enumerate(rows) if int.from_bytes(r[:2], 'little') == 0) == index, 'reuse')
    row[:2] = (0x123).to_bytes(2, 'little')
    row[2], row[3], row[11] = 1, 0x5a, 0x24
    check(row[3] == 0x5a and row[11] == 0x24, 'replacement')
print('PASS: pinned producer/consumer slices; 32 synthetic zero-ID slot and reuse cases')
