#!/usr/bin/env python3
"""Read-only replay of selected original BOOT operand evidence and offline controls."""
import hashlib
import json
import runpy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = 0x1000
BOOT = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2580-V1.0.00-decoded.bin'
REVIEW = ROOT / 'analysis/tsl9-ota-image-contract-2026-10-21/boot-contract/review.json'
SCRIPT = ROOT / 'analysis/tsl9-ota-image-contract-2026-10-21/boot-contract/inspect-boot.py'
EXPECTED = '650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb'


def main():
    boot = BOOT.read_bytes()
    assert len(boot) == 12288 and hashlib.sha256(boot).hexdigest() == EXPECTED
    assert boot == (ROOT / 'apk-analysis/tsl9-server-current/TSL9-boot-api-payload.bin').read_bytes()
    review = json.loads(REVIEW.read_text(encoding='utf-8'))
    rows = review['source_instruction_rows']
    for row in rows:
        raw = bytes.fromhex(row['bytes'])
        assert row['size'] == len(raw)
        assert boot[row['addr'] - BASE:row['addr'] - BASE + len(raw)] == raw
    # Import only definitions; no original run(), r2, target or network execution.
    gate = runpy.run_path(str(SCRIPT), run_name='local_operand_gate')['gates']
    assert gate(boot)
    mutants = [
        ('startup compare', 0x25f8, 4, 0x01000000),
        ('startup load width', 0x25f4, 4, 0x00006000),
        ('jump destination', 0x20e2, 2, 0x0004),
        ('selector', 0x25ec, 2, 0x0004),
        ('W length', 0x2208, 4, 0x00100000),
        ('W bound signedness', 0x2240, 4, 0x00002000),
        ('program length', 0x3068, 4, 0x18000000),
    ]
    for name, pc, width, mask in mutants:
        modified = bytearray(boot)
        offset = pc - BASE
        value = int.from_bytes(modified[offset:offset + width], 'little') ^ mask
        modified[offset:offset + width] = value.to_bytes(width, 'little')
        try:
            gate(modified)
        except AssertionError:
            pass
        else:
            raise AssertionError('operand gate accepted ' + name)
    print(f'PASS: ID2580 hash/API equality; {len(rows)} saved instruction rows match raw bytes')
    print(f'PASS: selected operand gate and {len(mutants)} in-memory operand mutations')
    print('These are source-identity and operand tests, not boot execution or hardware acceptance.')


if __name__ == '__main__':
    main()
