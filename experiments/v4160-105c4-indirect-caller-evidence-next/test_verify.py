#!/usr/bin/env python3
"""Negative tests using only in-memory mutations; never modify the BIN."""
from pathlib import Path
import runpy

v = runpy.run_path(str(Path(__file__).with_name('verify.py')), run_name='verifier_test')
data = v['BIN'].read_bytes()


def reject(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise RuntimeError('expected rejection: ' + fn.__name__)


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


v['verify'](data)
reject(v['verify'], data[:-1])
reject(v['verify'], data + b'\0')
for offset in (0, len(data) - 1, 0x107d8 - v['BASE']):
    changed = bytearray(data)
    changed[offset] ^= 1
    reject(v['verify'], bytes(changed))
# Bypass the outer hash intentionally: every single byte in each manually
# bounded window must still be rejected by the independent window check.
count = 0
for pc, expected in v['WINDOWS'].items():
    for n in range(len(bytes.fromhex(expected))):
        changed = bytearray(data)
        changed[pc - v['BASE'] + n] ^= 1
        reject(v['verify_windows'], bytes(changed))
        count += 1
reject(v['read_at'], data, v['BASE'] - 2, 2)
reject(v['read_at'], data, 0x107c7, 2)
reject(v['read_at'], data, v['BASE'] + len(data) - 2, 4)
reject(v['edge'], data, 0x107d6)  # jalr is indirect, never a direct target
reject(v['edge'], data, 0x10846)
reject(v['pair'], data, 0x107c6)
for pc, expected in v['EDGES'].items():
    check(v['edge'](data, pc) == expected, 'edge vector %#x' % pc)
check(v['pair'](data, 0x10bc6) == (13, 0x1056e), 'first callback is not 105c4')
# Synthetic direct decoder tests do not execute firmware and do not rely on
# verify_windows: all four extreme signed C.B displacements in each branch.
# Each vector uses compressed register x8 and base PC 0x8000.
for code, f, displacement in (
    ('01d0', 6, -256), ('7ddc', 6, -2), ('09c0', 6, 2), ('7dcc', 6, 254),
    ('01f0', 7, -256), ('7dfc', 7, -2), ('09e0', 7, 2), ('7dec', 7, 254),
):
    check(v['edge'](bytes.fromhex(code), v['BASE']) ==
          ('cb', f, v['BASE'] + displacement), 'synthetic compressed branch ' + code)
# AUIPC upper immediates +4096/-4096 combined with signed ADDI limits.
check(v['pair'](bytes.fromhex('1715000013050580'), v['BASE']) ==
      (10, 0x8800), 'synthetic positive upper / negative lower')
check(v['pair'](bytes.fromhex('97f6ffff9386f67f'), v['BASE']) ==
      (13, 0x77ff), 'synthetic negative upper / positive lower')
reject(v['pair'], bytes.fromhex('1715000013850580'), v['BASE'])  # wrong source register
reject(v['pair'], bytes.fromhex('3715000013050580'), v['BASE'])  # LUI, not AUIPC
reject(v['pair'], bytes.fromhex('1715000093050580'), v['BASE'])  # mismatched destination
check(v['edge'](bytes.fromhex('09c0'), v['BASE']) != ('cb', 6, v['BASE'] + 4),
      'wrong branch target must not compare equal')
print('OK: hash/length, bounds, indirect rejection, synthetic branch/pair vectors and %d single-byte window mutations' % count)
