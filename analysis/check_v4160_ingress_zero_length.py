"""Conditional ingress zero-length rejection; static bytes plus bounded algebra, not emulation."""
from hashlib import sha256
from pathlib import Path

p = Path('firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin')
image = p.read_bytes()
def require(ok, msg):
    if not ok:
        raise ValueError(msg)
require(sha256(image).hexdigest() == '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667', 'identity')
code = bytes.fromhex('8347110113f787010de7034641019d463d8a1307f6ff1377f70f63ece600034501019583a6860e05930551015d8defc0ef8c')
require(image[0x16acc-0x8000:0x16afe-0x8000] == code, 'guard slice')

def route(flags, length):
    if flags & 0x18:
        return 'flags'
    if (((length & 15) - 1) & 255) > 7:
        return 'length'
    return 'call'

for flags in range(256):
    for length in range(256):
        actual = route(flags, length)
        expected = 'flags' if flags & 0x18 else ('call' if 1 <= (length & 15) <= 8 else 'length')
        require(actual == expected, 'guard mismatch')
    require(route(flags, 0) != 'call', 'zero length reached call')
require(route(0, 0) == 'length', 'zero frame branch')
print('PASS: pinned guard slice; 65536 flag/length pairs; zero length cannot reach queue call')
