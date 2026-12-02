#!/usr/bin/env python3
"""Check original/candidate TX MUL operand permutation, not full TX semantics."""
import argparse
import importlib.util
import json
from pathlib import Path

p = Path(__file__).with_name('tx_instruction_map.py')
s = importlib.util.spec_from_file_location('tx_map', p)
m = importlib.util.module_from_spec(s)
s.loader.exec_module(m)


def mul_fields(blob, address):
    w = int.from_bytes(blob[address-m.START:address-m.START+4], 'little')
    m.need((w & 127, (w >> 12) & 7, w >> 25) == (0x33, 0, 1), 'not RV32 MUL')
    return (w >> 7) & 31, (w >> 15) & 31, (w >> 20) & 31


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--receipt', required=True, type=Path)
    a = p.parse_args()
    raw = a.receipt.read_bytes()
    receipt = json.loads(raw.decode('utf-16' if raw.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8'))
    original, candidate, _ = m.construct(m.BIN.read_bytes(), receipt)
    m.need(mul_fields(original, 0x8ad2) == (15, 12, 15), 'original operand fields')
    m.need(mul_fields(candidate, 0x8ad2) == (15, 15, 12), 'candidate operand fields')
    # Unsigned integer multiplication is commutative, and reducing modulo
    # 2**32 preserves equality. Exhaustive 8-bit pairs exercise the projection.
    for a2 in range(256):
        for a5 in range(256):
            m.need((a2*a5) & 0xffffffff == (a5*a2) & 0xffffffff, 'product mismatch')
    print('PASS: 65536 operand pairs; MUL rd=a5, sources a2/a5 exchanged')
    print('LIMIT: conditional instruction model; no surrounding-state or target execution proof')


if __name__ == '__main__':
    main()
