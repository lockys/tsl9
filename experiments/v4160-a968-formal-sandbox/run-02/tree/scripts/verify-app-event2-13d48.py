#!/usr/bin/env python3
"""Pin the original APP event-2 call, 13d48 and its first callee; no execution."""
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
WINDOWS = {
    0x135e6: '41679796ff1f83d6e61a79179797ff1f9387271a638ce60003c757001377f70f11c703c747001377f70f15e383d667004167791701456301d70403c797001377f70f1dcb03c587001375f50f15c54111854781461306c0128145170500001305c5cf06c61797ff1f2305f714ef503fadb2400545410182808280',
    0x13d48: '411106c6eff0bf8941679796ff1f83d646a479179797ff1f938787a36387e60003c757001377f70f01cf83d6670041677917630ad70483c7970093f7f70fa1e709cd814613064006b240814517f5ffff1305255b41016f506fb8ef40efc0938781159c4313072002b307f5406379f700b24023aca114014541016ff04fd8814613063002d1b7b24041018280',
    0x172b6: '411126c206c622c493f71500ae84a9c7eff09ff1938741059c433d4703c4870083c737003d88bd8b639ee700ef00dffb85476319f5000d47a287637387008d4713f4f70f2285ef203fff13c51400b240224492444101828093f725000145e5dbefc03fa313c52400ddb7',
}


def check_windows(data):
    for address, encoded in WINDOWS.items():
        expected = bytes.fromhex(encoded)
        offset = address - 0x8000
        if data[offset:offset + len(expected)] != expected:
            raise ValueError(f'window mismatch at {address:#x}')


def verify(data):
    if len(data) != 76800 or hashlib.sha256(data).hexdigest() != SHA:
        raise ValueError('APP size or SHA-256 mismatch')
    check_windows(data)


if __name__ == '__main__':
    verify(APP.read_bytes())
    print('APP identity and event-2/13d48/135e6 reference windows match')
