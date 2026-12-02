#!/usr/bin/env python3
"""Offline raw-reference scan and reset-copy boundary witness for carrier 1abe0."""
import hashlib
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
IMAGE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE, START, STOP = 0x8000, 0x1abe0, 0x1ac00
RESET = bytes.fromhex('97c1fe1f938161951781ff1f1301e194172500001305654a938501001386010863fac5008322050023a0550011059105e3eac5fe')


def scan(data):
    spec = importlib.util.spec_from_file_location('carrier_scan', ROOT / 'scripts/scan-carrier-1a6a0.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.START, module.STOP = START, STOP
    return module.scan(data)


def verify(data, pin=True):
    if len(data) != 76800 or (pin and hashlib.sha256(data).hexdigest() != SHA):
        raise ValueError('APP identity mismatch')
    if data[0x186aa-BASE:0x186aa-BASE+len(RESET)] != RESET:
        raise ValueError('reset witness changed')
    if data[START-BASE:STOP-BASE] != b'\xff' * 32:
        raise ValueError('carrier bytes changed')
    result = scan(data)
    if result != {'pairs': [], 'literals': []}:
        raise ValueError(f'raw reference candidate: {result}')
    return result


if __name__ == '__main__':
    data = IMAGE.read_bytes()
    print('APP sha256:', hashlib.sha256(data).hexdigest())
    print('bounded scan:', verify(data))
    print('reset source [0x1ab60, 0x1abe0); carrier [0x1abe0, 0x1ac00)')
