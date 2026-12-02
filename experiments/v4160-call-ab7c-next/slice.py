"""Strict finite decoder and RV32 slice; no provider execution."""
import hashlib
from pathlib import Path

BIN = Path(__file__).resolve().parents[2] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
MASK = 0xffffffff
# Exact instruction encodings are a strict allowlist, not a general decoder.
INS = {0xab7c:'4111', 0xab7e:'26c2', 0xab80:'06c6', 0xab82:'22c4',
       0xab84:'97140020', 0xab88:'83c44436', 0xab8c:'638aa402',
       0xab90:'2a84', 0xab92:'efd00fe7', 0xabc0:'0145', 0xabc2:'d5bf',
       0xabb6:'b240', 0xabb8:'2244', 0xabba:'9244', 0xabbc:'4101',
       0xabbe:'8280'}

def decode(data, pinned=True):
    if pinned and (len(data) != 76800 or hashlib.sha256(data).hexdigest() != SHA):
        raise ValueError('firmware identity')
    for pc, raw in INS.items():
        b = bytes.fromhex(raw); offset = pc - 0x8000
        if data[offset:offset + len(b)] != b:
            raise ValueError('truncated or unexpected instruction at %#x' % pc)
    return dict(INS)

def run(code, memory, registers):
    if code != INS:
        raise ValueError('unvalidated code')
    if len(registers) != 32 or registers[0] != 0 or any(not isinstance(v, int) or not 0 <= v <= MASK for v in registers):
        raise ValueError('invalid registers')
    mem = dict(memory); r = list(registers); trace = []
    def put(addr, val):
        addr &= MASK
        for i in range(4): mem[(addr+i)&MASK] = (val >> (8*i)) & 255
        trace.append(('write', addr, 4, val))
    def get(addr, n):
        addr &= MASK; vals = [mem[(addr+i)&MASK] for i in range(n)]
        if any(not isinstance(v, int) or not 0 <= v <= 255 for v in vals): raise ValueError('invalid byte')
        value = sum(v << (8*i) for i,v in enumerate(vals))
        trace.append(('read', addr, n, value)); return value
    r[2] = (r[2]-16)&MASK
    put(r[2]+4, r[9]); put(r[2]+12, r[1]); put(r[2]+8, r[8])
    r[9] = (0xab84 + 0x20001000)&MASK
    r[9] = get(r[9]+868, 1)
    if r[9] != r[10]:
        r[8] = r[10]
        return {'registers':r, 'memory':mem, 'trace':trace, 'pc':0xab92, 'boundary':'call', 'target':0x8202}
    r[10] = 0
    r[1] = get(r[2]+12, 4); r[8] = get(r[2]+8, 4); r[9] = get(r[2]+4, 4)
    r[2] = (r[2]+16)&MASK
    return {'registers':r, 'memory':mem, 'trace':trace, 'pc':0xabbe, 'boundary':'indirect', 'target':r[1]&~1}
