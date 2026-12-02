#!/usr/bin/env python3
"""Offline source identity and SDK layout check; not a trap emulator."""
from hashlib import sha256
from pathlib import Path
import re

root = Path(__file__).resolve().parent
for name, expected in {
    'qingke-v4-V1.00.pdf': '5828bfdb58b608d5a31c94e53b95d8a6a27eda5a23d7ce299cbaecfca57a44e6',
    'wch-startup-D8W.S': '99b297528dde15c6e368b6014400d0419ee6d6bfffcfbaa920c0f8037d8ce56b',
}.items():
    actual = sha256((root / name).read_bytes()).hexdigest()
    if actual != expected:
        raise SystemExit(f'{name}: SHA-256 mismatch: {actual}')
s = (root / 'wch-startup-D8W.S').read_text(encoding='utf-8')
vector = s.split('_vector_base:', 1)[1].split('.option rvc;', 1)[0]
words = re.findall(r'^\s*\.word\s+(\w+)', vector, re.M)
for index, symbol in {3:'HardFault_Handler', 5:'Ecall_M_Mode_Handler', 8:'Ecall_U_Mode_Handler', 9:'Break_Point_Handler'}.items():
    if words[index] != symbol:
        raise SystemExit(f'SDK slot {index}: {words[index]} != {symbol}')
    print(f'SDK word {index}: {symbol}')
if not re.search(r'la\s+t0,\s*_vector_base\s+ori\s+t0,\s*t0,\s*3\s+csrw\s+mtvec,\s*t0', s):
    raise SystemExit('SDK mtvec setup mismatch')
print('Source hashes and SDK mode setup verified; no hardware dispatch inferred.')
