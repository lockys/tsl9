"""Fail-closed identity and byte survey; never executes target code."""
from pathlib import Path
import hashlib
import sys

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SOURCE = ROOT / 'experiments/tsl9-v4160-startup/src/gatt_ingress_native.c'
EXPECTED = bytes.fromhex('8347410303473103a146a207d98f2312f10283476103034751035010a207d98f2313f10283478103034771039305200da207d98f2314f10269b7')


def main():
    data = BIN.read_bytes()
    if len(data) != 76800 or hashlib.sha256(data).hexdigest() != '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667':
        raise ValueError('reference identity mismatch')
    if hashlib.sha256(SOURCE.read_bytes()).hexdigest() != 'b0ce97f95bb7f88e0c7ad2d76c46d6c6303176612c2b12ffa7e02df7b2092c08':
        raise ValueError('source snapshot mismatch')
    if data[0xc774:0xc7ae] != EXPECTED:
        raise ValueError('survey bytes mismatch')
    for start, end in ((0x1441c, 0x1443e), (0x149fc, 0x14a1e), (0x14a96, 0x14a9e), (0x14800, 0x14812)):
        if 0x14774 < end and start < 0x147ae:
            raise ValueError('survey overlaps prior model')
    print('identity and 58-byte bounded survey verified; status=partial-not-approved')
    print('No semantic model or host execution test was established; see README.md')
    return 1


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as exc:
        print('survey error: ' + str(exc), file=sys.stderr)
        sys.exit(1)
