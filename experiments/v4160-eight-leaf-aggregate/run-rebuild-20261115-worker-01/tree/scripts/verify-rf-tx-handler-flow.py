#!/usr/bin/env python3
"""Finite APP handler branch contract, with source-byte guards; no target execution."""
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
WINDOWS = {
    0x17234: '1306803eb7040400bc4c854503c5d1163304c402130610273356c4028297224403a38405b240924403c5d11613060005894541010283',
    0x172b6: '411126c206c622c493f71500ae84a9c7eff09ff1938741059c433d4703c4870083c737003d88bd8b639ee700ef00dffb85476319f5000d47a287637387008d4713f4f70f2285ef203fff13c51400b240224492444101828093f725000145e5dbefc03fa313c52400ddb7',
    0x173a2: '411122c4370404003c4406c6054681451385c116829783270408170500001305a5ef8297a386a116938741059c4383c76700858b81cb2244b2408145054541016ff03ff6b240224441018280',
    0x173ee: 'b7070400fc4f411122c406c62a8489451755ff1f0345253a82979757ff1f2380073a9757ff1fa38c07389757ff1f9387873803a34700630b030022852244b2409757ff1f23ab073641010283b240224441018280',
    0x17442: '9757ff1f83c76736fd1793f7f70f1757ff1f230cf73481e705456ff03ff9b707040003a38705094685451755ff1f034545330283',
    0x174ee: '8947630cf5006362f5043d151375f50f854763eca7026ff0fff3f5fd83471600e39ba7fe034726009757ff1f83c74729e313f7fe034736009757ff1f83c75728e31bf7fc01456ff0bfeb8280',
}


def check_windows(data):
    for address, encoded in WINDOWS.items():
        expected = bytes.fromhex(encoded)
        if data[address - 0x8000:address - 0x8000 + len(expected)] != expected:
            raise ValueError(f'APP window mismatch at {address:#x}')


def verify(data):
    if len(data) != 76800 or hashlib.sha256(data).hexdigest() != SHA:
        raise ValueError('APP size or SHA-256 mismatch')
    check_windows(data)


def retry_route(status, a1, packet, expected2, expected3, counter):
    """Manual branch model; packet is required only when status=2 and a1=0."""
    if not 0 <= status <= 0xffffffff or not 0 <= counter <= 255:
        raise ValueError('status/counter out of range')
    if status == 2:
        if a1:
            retry = True
        else:
            if packet is None or len(packet) < 4:
                raise ValueError('four readable packet bytes required')
            retry = packet[1] != 2 or packet[2] != expected2 or packet[3] != expected3
        if not retry:
            return ('completion', counter)
    elif status < 2 or ((status - 17) & 255) > 1:
        return ('return', counter)
    remaining = (counter - 1) & 255
    return ('event1', remaining) if remaining else ('completion', remaining)


def handler(events):
    """Conditional normal-return result for 16-bit scheduler input, not an emulator."""
    if not 0 <= events <= 0xffff:
        raise ValueError('events must be uint16')
    if events & 1:
        return ('0x171de then 0xa2ee', events ^ 1)
    if events & 2:
        return ('0x13d48', events ^ 2)
    return ('none', 0)


if __name__ == '__main__':
    verify(APP.read_bytes())
    counts = {name: 0 for name in ('0x171de then 0xa2ee', '0x13d48', 'none')}
    for events in range(65536):
        counts[handler(events)[0]] += 1
    print('APP pinned; 16-bit handler branches:', counts)
