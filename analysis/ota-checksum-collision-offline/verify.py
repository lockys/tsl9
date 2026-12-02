#!/usr/bin/env python3
"""Data-only experiment; never transmits or writes firmware or OTA packages."""
from pathlib import Path
import hashlib

ROOT = Path(__file__).resolve().parents[2]
IMAGE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2581-V4.1.00-decoded.bin'
EXPECTED = '32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc'

def check(page, index, checksum):
    return len(page) == 1026 and int.from_bytes(page[:2], 'big') == index and sum(page) % 65536 == checksum

def wire_sum(page):
    # APK W command + big-endian payload length + payload; header excluded.
    return (0x57 + 0x04 + 0x02 + sum(page)) % 256

def main():
    image = IMAGE.read_bytes()
    assert len(image) == 76800 and hashlib.sha256(image).hexdigest() == EXPECTED
    runtime = ROOT / 'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
    assert image == runtime.read_bytes()
    pages = [i.to_bytes(2, 'big') + image[i*1024:(i+1)*1024] for i in range(75)]
    assert all(check(p, i, sum(p) % 65536) for i, p in enumerate(pages))
    # Work entirely in memory on page zero, preserving its two-byte index.
    original = pages[0]
    code = sum(original) % 65536
    up = next(i for i in range(2, len(original)) if original[i] < 255)
    down = next(i for i in range(2, len(original)) if i != up and original[i] > 0)
    single = bytearray(original); single[up] += 1
    assert not check(single, 0, code) and wire_sum(single) != wire_sum(original)
    paired = bytearray(single); paired[down] -= 1
    assert paired != original and check(paired, 0, code) and wire_sum(paired) == wire_sum(original)
    wrong_index = bytearray(original); wrong_index[1] = 1
    # Recomputed checksum cannot bypass the separate index guard.
    assert not check(wrong_index, 0, sum(wrong_index) % 65536)
    truncated = original[:-1]
    assert not check(truncated, 0, sum(truncated) % 65536)
    print('PASS: 75 synthetic pages; single-byte rejection; paired-byte checksum collision; index and length controls')
    print(f'collision offsets within page: {up}, {down}; CheckCode={code}; W sum8={wire_sum(original)}')
    print('No actual server page, frame, firmware or device executed or written.')

if __name__ == '__main__':
    main()
