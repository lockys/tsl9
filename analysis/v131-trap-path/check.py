#!/usr/bin/env python3
"""Offline bounded byte gates; no target execution or image creation."""
import hashlib
import importlib.util
import runpy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FW = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
HEX = ROOT / 'analysis/v131-startup-source/wchble_rom.hex'

def load(path):
    return runpy.run_path(str(ROOT / path))

source = load('analysis/v131-startup-source/check.py')
reuse = load('analysis/resident-entry-reference-2026-10-21/reuse/check-reuse.py')

def require(ok, message):
    if not ok:
        raise ValueError(message)

def gate(fw, raw):
    require(hashlib.sha256(fw).hexdigest() == '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667', 'APP hash')
    require(hashlib.sha256(raw).hexdigest() == source['HEX_SHA'], 'HEX hash')
    mem = source['parse'](raw)
    candidate = bytes(mem[p] for p in range(0x40000, 0x6ea66))
    require(hashlib.sha256(candidate).hexdigest() == source['MAIN_SHA'], 'candidate main hash')
    return operands(fw, candidate, mem)

def operands(fw, candidate, mem):
    # The separate raw gates decode instruction widths, operands and branch targets.
    reuse['raw_gate'](fw, candidate)
    load('analysis/resident-entry-reference-2026-10-21/source/inspect-source.py')['gate'](candidate)
    require(all(p in mem for p in range(0x6eaa4, 0x6eb2c)), 'tail missing')
    require(all(p not in mem for p in range(0x6eb2c, 0x6eb30)), 'missing word recorded')
    def at(addr, n):
        return fw[addr-0x8000:addr-0x8000+n]
    require(at(0x8038, 16) == bytes.fromhex('0080000000000000388701003c870100'), 'first vector words')
    require(at(0x18738, 6) == bytes.fromhex('7300203001a0'), 'vector 2/3 target bytes')
    require(at(0x804c, 4) == bytes.fromhex('48840000'), 'word 5')
    return True

def main():
    gate(FW.read_bytes(), HEX.read_bytes())
    print('PASS: pinned APP and V1.31 raw bounded paths; exception dispatch/handler unresolved; no target execution')

if __name__ == '__main__':
    main()
