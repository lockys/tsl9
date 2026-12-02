#!/usr/bin/env python3
"""Read-only evidence survey, not a continuation model or ISA execution."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REF = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
WINDOWS = {
    0x82a8: bytes.fromhex('b707040003a3c704b147b385f50297470020938727f032873146ae9701c5be853a850283ba853e85edbf'),
    0x145a0: bytes.fromhex('83478102034791025010a2074207ba970347710295450545ba970347a1026207ba973eda0347d1028347c1024207a207ba970347b102ba970347e1026207ba973edcef307fcc22579256'),
}


def matches(data):
    return all(data[pc - 0x8000:pc - 0x8000 + len(expected)] == expected
               for pc, expected in WINDOWS.items())


def main():
    result = {'passed': False, 'model_available': False, 'target_executed': False,
              'semantic_boundary_proved': False}
    try:
        data = REF.read_bytes()
        result['reference_sha256'] = hashlib.sha256(data).hexdigest()
        result['reference_pin_matches'] = len(data) == 76800 and result['reference_sha256'] == SHA
        result['windows_match'] = matches(data)
        if not result['reference_pin_matches'] or not result['windows_match']:
            raise ValueError('reference identity or window mismatch')
        rejected = 0
        for pc, expected in WINDOWS.items():
            for i in range(len(expected)):
                changed = bytearray(data)
                changed[pc - 0x8000 + i] ^= 1
                if matches(changed):
                    raise ValueError('window mutation accepted')
                rejected += 1
        result['window_byte_mutations_rejected'] = rejected
        result['evidence_checks_passed'] = True
    except (OSError, ValueError) as exc:
        result['evidence_checks_passed'] = False
        result['error'] = str(exc)
    print(json.dumps(result, sort_keys=True))
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
