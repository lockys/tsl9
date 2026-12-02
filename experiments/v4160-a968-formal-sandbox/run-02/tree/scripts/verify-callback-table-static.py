#!/usr/bin/env python3
"""Pin selected original APP windows; no instruction execution or semantic proof."""
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
WINDOWS = {
    (0x901a, 0x9124): 'aa8f4e18f8866c91f9917f93f91849626c3d7e75df77502761e0e7a97422e411',
    (0x9124, 0x9250): '45dd01a76fedc4bd8d01fdb7ff005f410166a68f171d52420d19da2cbba2e992',
    (0x1333c, 0x13346): 'c1bfb7f7e1a16bef1649fc5eaadf665cf80dab5ac3522c6c99fb80d9144cb785',
    (0x13d48, 0x13e00): 'f6ac1abc8687fd5cc4f096b4a14af7b5a53184f88b7646a60d287b795600b091',
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def check_windows(data):
    for (start, end), expected in WINDOWS.items():
        if digest(data[start - 0x8000:end - 0x8000]) != expected:
            raise ValueError(f'window mismatch: {start:#x}..{end:#x}')


def verify(data):
    if len(data) != 76800 or digest(data) != SHA:
        raise ValueError('APP size or SHA-256 mismatch')
    check_windows(data)


if __name__ == '__main__':
    verify(APP.read_bytes())
    print('Original APP and four callback windows match SHA-256')
