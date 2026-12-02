"""Bounded byte witnesses, not an emulator or a proof of callee semantics."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
IMAGE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
BASE = 0x8000
DIGEST = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
# Contiguous instructions, starting at the saved s1 and ending at the call.
INSTRUCTIONS = ['4111','26c2','b7040400','bc44','22c4','1794ff1f','13046412',
                '06c6','2285','13060007','8145','8297','8567','fd17',
                '2311f400','8547','2302f400','93071010','2314f400',
                '93874105','8843','fc44','1146','97750000','9385254f','3105','8297']
WITNESSES = []
pc = 0x1316a
for encoded in INSTRUCTIONS:
    raw = bytes.fromhex(encoded)
    WITNESSES.append((pc, raw))
    pc += len(raw)
WITNESSES.append((0x1a69c, bytes.fromhex('31323334')))


def check_windows(data):
    for pc, expected in WITNESSES:
        off = pc - BASE
        if off < 0 or data[off:off + len(expected)] != expected:
            raise ValueError('witness mismatch at 0x%x' % pc)


def audit(data):
    if len(data) != 0x12c00 or hashlib.sha256(data).hexdigest() != DIGEST:
        raise ValueError('APP size or SHA-256 mismatch')
    check_windows(data)
    return {'sha256': DIGEST, 'call': '0x131b4',
            'pointer': 'word[s1+76], nominal word[0x4004c] conditional on s1 preservation',
            'a0': 'word[gp+84]+12', 'a1': '0x1a69c', 'a2': 4,
            'bytes_at_a1_first_four': '31323334', 'witness_count': len(WITNESSES),
            'target_executed': False, 'hardware_validated': False}


if __name__ == '__main__':
    print(json.dumps(audit(IMAGE.read_bytes()), indent=2))
