"""Synthetic JAL boundary with an explicitly supplied callee; not an RV32 CPU."""
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
IMAGE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
CALL_PC, TARGET, LINK = 0x14ba8, 0x17b92, 0x14bac


def run(image, registers, memory, provider):
    """Run call boundary; provider(regs, memory, target) returns a next PC or None.

    Memory is caller-owned and shared; callback writes are not rolled back on
    exception. None means no synthetic return. No instruction at the provider's
    supplied next PC is executed. Register zero must remain zero.
    """
    if hashlib.sha256(image).hexdigest() != SHA:
        raise ValueError('firmware image hash mismatch')
    if image[CALL_PC - 0x8000:CALL_PC - 0x8000 + 4] != bytes.fromhex('ef20b07e'):
        raise ValueError('call instruction mismatch')
    if (not isinstance(registers, list) or len(registers) != 32 or
            any(type(x) is not int or not 0 <= x <= 0xffffffff for x in registers) or registers[0] != 0):
        raise ValueError('invalid registers')
    if not callable(provider):
        raise ValueError('provider must be callable')
    registers[1] = LINK
    next_pc = provider(registers, memory, TARGET)
    if (len(registers) != 32 or any(type(x) is not int or not 0 <= x <= 0xffffffff for x in registers)
            or registers[0] != 0):
        raise ValueError('provider produced invalid registers')
    if next_pc is not None and (type(next_pc) is not int or not 0 <= next_pc <= 0xffffffff):
        raise ValueError('invalid provider next PC')
    return next_pc
