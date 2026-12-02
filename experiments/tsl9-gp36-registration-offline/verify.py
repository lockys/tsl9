#!/usr/bin/env python3
"""Read-only reference byte checks and conditional handle-store arithmetic; no target execution."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SDK = ROOT / 'analysis/wch-resident-candidate-2026-10-21/carrier-dec2023/REFERENCE-CANDIDATE-ONLY-00040000-0006EA66.bin'
EV = ROOT / 'experiments/tsl9-resident-gatt-registration/evidence-v1.json'
PINS = ['0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667', '133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22', '1085315443ee0b950e48747a2df1814f30af97ec0d29f1ecc52a7840c904ae1f']

def check(app, sdk, ev):
    if [hashlib.sha256(x).hexdigest() for x in (app, sdk, ev)] != PINS:
        raise ValueError('input hash mismatch')
    def a(pc, n): return app[pc-0x8000:pc-0x8000+n]
    expected = {0x8fb8:'83270413', 0x8fbc:'97160100', 0x8fc0:'938606e4', 0x8fc4:'4146', 0x8fc6:'9145', 0x8fc8:'13850100', 0x8fcc:'8297'}
    for pc, raw in expected.items():
        if a(pc,len(bytes.fromhex(raw))).hex() != raw: raise ValueError('APP instruction %x' % pc)
    if int.from_bytes(sdk[0x130:0x134], 'little') != 0x4cf22: raise ValueError('slot')
    ops = {o['addr']:o for f in json.loads(ev)['selected_functions'] for o in f['operations']}
    for pc in range(0x4ce22, 0x4cf96, 2):
        if pc in ops:
            b = bytes.fromhex(ops[pc]['bytes'])
            if sdk[pc-0x40000:pc-0x40000+len(b)] != b: raise ValueError('SDK instruction %x' % pc)
    for pc, op in {0x4cf3e:'sw a0, 12(sp)',0x4cf46:'qk.c.shsp a1, 8(sp)',0x4cf4a:'jal ra, 0x4ce22',0x4cec0:'qk.c.lhu a5, 0(s0)',0x4ced2:'bltu a4, a5, 0x4cf08',0x4cf08:'lw a2, 4(s0)',0x4cf0a:'slli a0, a4, 0x4',0x4cf10:'add a2, a2, a0',0x4cf12:'qk.c.sh a3, 10(a2)'}.items():
        if ops[pc]['opcode'] != op: raise ValueError('SDK semantics %x' % pc)
    if a(0x1ab60,64).hex() != '020000000c0004000100000038ab010002000000120004000100000042ab01000200000044ab0100020000008840002002000000180004000300000080400020': raise ValueError('initializer')

def overlap(base, count):
    return [i for i in range(count) if base+16*i+10 < 40 and base+16*i+12 > 36]

def tests():
    assert overlap(0,4) == []
    assert overlap(10,4) == [1] # hypothetical shifted/aliased table, not observed
    assert overlap(26,1) == [0]
    assert overlap(30,1) == [] # adjacent, not overlapping
    blobs = [APP.read_bytes(), SDK.read_bytes(), EV.read_bytes()]
    check(*blobs)
    for i, offset in [(0,0x8fc8-0x8000),(1,0x4cf12-0x40000),(1,0x130),(2,0)]:
        mutated = list(blobs); b = bytearray(mutated[i]); b[offset] ^= 1; mutated[i] = bytes(b)
        try: check(*mutated)
        except ValueError: continue
        raise AssertionError('mutation accepted')
    print('PASS: pinned APP/reference/evidence; instruction witnesses; 4 overlap cases; 4 hash mutation negatives; offline only')

if __name__ == '__main__': tests()
