"""Finite RV32 instruction decoder and synthetic call boundary, offline only."""
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
IMAGE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
MASK = 0xffffffff
BYTES = {0x14bb2:'efe02fcd', 0x14bb6:'91a0', 0x14c78:'efe02fb0', 0x14c7c:'bdbf', 0x14bfa:'8146', 0x14bfc:'13064006', 0x14c00:'8145', 0x14c02:'1755ffff', 0x14c06:'1305c5a0', 0x14c0a:'ef40afd1'}

def validate(image):
    if hashlib.sha256(image).hexdigest() != SHA:
        raise ValueError('image hash mismatch')
    for pc, raw in BYTES.items():
        b = bytes.fromhex(raw)
        if image[pc-0x8000:pc-0x8000+len(b)] != b:
            raise ValueError('instruction mismatch at %#x' % pc)

def sext(x, n):
    return x - (1 << n) if x & (1 << (n-1)) else x

def step(image, r, pc):
    """Decode only selected instructions; caller validates image before execution."""
    if pc not in BYTES:
        raise ValueError('unsupported PC')
    raw = bytes.fromhex(BYTES[pc])
    if image[pc-0x8000:pc-0x8000+len(raw)] != raw:
        raise ValueError('instruction mismatch')
    w = int.from_bytes(raw, 'little')
    if len(raw) == 2:
        if w & 0xe003 == 0xa001:  # C.J immediate
            imm = ((w>>12 & 1)<<11 | (w>>11 & 1)<<4 | (w>>9 & 3)<<8 | (w>>8 & 1)<<10 | (w>>7 & 1)<<6 | (w>>6 & 1)<<7 | (w>>3 & 7)<<1 | (w>>2 & 1)<<5)
            return (pc + sext(imm, 12)) & MASK
        if w & 0xe003 == 0x4001:  # C.LI
            rd = w >> 7 & 31
            imm = sext((w >> 2 & 31) | ((w >> 12 & 1)<<5), 6)
            if rd: r[rd] = imm & MASK
            return (pc + 2) & MASK
    else:
        op, rd = w & 127, w >> 7 & 31
        if op == 0x6f:  # JAL
            imm = ((w>>31 & 1)<<20 | (w>>21 & 1023)<<1 | (w>>20 & 1)<<11 | (w>>12 & 255)<<12)
            if rd: r[rd] = (pc + 4) & MASK
            return (pc + sext(imm, 21)) & MASK
        if op == 0x17:  # AUIPC
            if rd: r[rd] = (pc + (w & 0xfffff000)) & MASK
            return (pc + 4) & MASK
        if op == 0x13 and (w >> 12 & 7) == 0:  # ADDI
            rs = w >> 15 & 31
            if rd: r[rd] = (r[rs] + sext(w >> 20, 12)) & MASK
            return (pc + 4) & MASK
    raise ValueError('unsupported instruction')

def valid_regs(r):
    return isinstance(r, list) and len(r) == 32 and all(type(v) is int and 0 <= v <= MASK for v in r) and r[0] == 0

def run(image, r, mem, start, provider):
    """Provider gets (registers, shared memory, target), returns PC or None.

    All effects before exceptions remain visible. No real callee is modeled.
    """
    image = bytes(image)
    validate(image)
    if not valid_regs(r) or start not in (0x14bb2, 0x14c78) or not callable(provider):
        raise ValueError('invalid input')
    link = start + 4
    target = step(image, r, start)
    events = [('call', target, link)]
    pc = provider(r, mem, target)
    if not valid_regs(r):
        raise ValueError('invalid provider registers')
    if pc is not None and (type(pc) is not int or not 0 <= pc <= MASK):
        raise ValueError('invalid provider PC')
    events.append(('return', pc))
    if pc != link:
        return pc, events
    pc = step(image, r, pc)
    while pc != 0x9124:
        pc = step(image, r, pc)
    events.append(('call', pc, r[1]))
    return pc, events
