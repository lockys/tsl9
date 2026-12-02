#!/usr/bin/env python3
"""Pin bounded source windows; this is not a disassembler or runtime proof."""
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
SPANS = {
    (0x186aa, 0x18734): '9507502c874a03e2c64a28b186a1f56aba9e85c9989dbf0cc053dabc4045bb4d',
    (0x9008, 0x901a): '87dd87b4471d5281a6185185b66e454ac79136553f837e3c9a3c2abdfb85ead5',
    (0x9250, 0x9290): '9c9a241ad1ffb34eab4267c3368c9b5cbd459e1d9f111621eb4716087f8cf60b',
    (0x8e88, 0x8eb2): '129bf39e87cf1c09294a9fb5de5b0e8fa6dc5beab624536f5ff03433bb237395',
    (0x907a, 0x90b0): '901ef49b5e03e522d166f5ea11ae041f799b6733971e69ad6fc8fb252c6923f8',
    (0x135e6, 0x13660): '7b7aaecef25f693b79f672a0e687b6a624c22e9588005652089e6528c612b90a',
    (0x13d48, 0x13dd4): '32ef96a7aaa9a7a8d64bc93b5589b3dda7713a3b4d6cb4cb8129a9e02e4d1d23',
    (0x9124, 0x9250): '45dd01a76fedc4bd8d01fdb7ff005f410166a68f171d52420d19da2cbba2e992',
}


def check_windows(data):
    for (start, end), expected in SPANS.items():
        window = data[start - 0x8000:end - 0x8000]
        if len(window) != end - start or hashlib.sha256(window).hexdigest() != expected:
            raise ValueError(f'window {start:#x}..{end:#x} mismatch or missing')


def verify(data):
    if len(data) != 76800 or hashlib.sha256(data).hexdigest() != SHA:
        raise ValueError('APP identity mismatch or missing bytes')
    check_windows(data)


if __name__ == '__main__':
    verify(APP.read_bytes())
    print('APP identity and bounded windows verified; no runtime ordering proved')
