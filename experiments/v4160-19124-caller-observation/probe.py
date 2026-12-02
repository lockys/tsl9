#!/usr/bin/env python3
"""Partial offline byte-identity and direct JAL check; not an execution model."""
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE = 0x8000
WINDOWS = {
    'caller': (0x9a6a, 'eff0a06b138564008545eff0a070138564008145eff000701305d4018545eff0806d81451305d401eff0e06cb7e700e0a3860742096723a2e710130700022382e742414723a2e71013070003a383e7421307000823a2e71073200980b24022449244024941018280'),
    'helper': (0x19124, '99c5371702401c4f5d8d08cf8280b7170240984f1345f5ff798d88cf8280'),
    'leaf_19160': (0x19160, '99c5371702405c475d8d48c78280b7170240d8471345f5ff798dc8c78280'),
    'leaf_1917e': (0x1917e, '99c5371702401c4b5d8d08cb8280b7170240984b1345f5ff798d88cb8280'),
}

def require(condition, message):
    if not condition:
        raise ValueError(message)

def check_identity(data):
    require(len(data) == 76800 and hashlib.sha256(data).hexdigest() == SHA, 'BIN identity')

def check_window(data, name):
    address, encoded = WINDOWS[name]
    expected = bytes.fromhex(encoded)
    require(data[address - BASE:address - BASE + len(expected)] == expected, name + ' window')

def jal(data, address):
    word = int.from_bytes(data[address - BASE:address - BASE + 4], 'little')
    require(word & 0x7f == 0x6f, 'not JAL')
    imm = ((word >> 31) << 20) | (((word >> 12) & 255) << 12) | (((word >> 20) & 1) << 11) | (((word >> 21) & 1023) << 1)
    if imm & (1 << 20):
        imm -= 1 << 21
    return (word >> 7) & 31, address + imm, address + 4

def rejected(function, expected):
    try:
        function()
    except ValueError as exc:
        require(str(exc) == expected, 'unexpected rejection: ' + str(exc))
        print('negative rejected:', expected)
        return
    raise ValueError('negative accepted: ' + expected)

def main():
    data = BIN.read_bytes()
    check_identity(data)
    altered = bytearray(data); altered[0] ^= 1
    rejected(lambda: check_identity(altered), 'BIN identity')
    for name, (address, encoded) in WINDOWS.items():
        check_window(data, name)
        altered = bytearray(data); altered[address - BASE] ^= 1
        rejected(lambda: check_window(altered, name), name + ' window')
        print(name, hex(address), 'end', hex(address + len(bytes.fromhex(encoded))), encoded)
    rd, target, return_pc = jal(data, 0x9a6a)
    require((rd, target, return_pc) == (1, 0x19124, 0x9a6e), 'caller JAL')
    print('JAL rd=x%d target=%#x return=%#x' % (rd, target, return_pc))
    print('PARTIAL: identity and bytes only; no instruction decoding beyond JAL or execution')

if __name__ == '__main__':
    main()
