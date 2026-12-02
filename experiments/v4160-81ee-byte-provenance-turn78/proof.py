#!/usr/bin/env python3
import sys
if not sys.flags.isolated:
    print('{"passed":false,"local_checks":false,"error":"run with -I","pre":{"error":"not read"},"actual":{"error":"not read"},"post":{"error":"not read"}}')
    sys.exit(1)
import hashlib
import json
from pathlib import Path

IMAGE = Path(__file__).resolve().parents[2] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE = 0x8000
WINDOWS = {
 0x186aa:'97c1fe1f938161951781ff1f1301e194172500001305654a938501001386010863fac5008322050023a0550011059105e3eac5fe138501089745ff1f938565276377b500232005001105e36db5fe',
 0x81ee:'17450020034575ce8280',
 0xa84c:'63fdd7049716002083c6566863fee706d1de89ca894763f0d7028d471305f005638af60297170020a38207669717',
 0xa8a6:'63f3e704171700200347b762e303f7f4054517170020a30ef760',
 0xa8d4:'8947e381f6f2094517170020a30cf75e',
 0xa8ec:'171700200347075f6305f7009d47e31ff7ee171700200347775d8d47e308f7ee17170020a304f75c',
}
def need(x, msg):
    if not x: raise ValueError(msg)
def word(data, pc):
    return int.from_bytes(data[pc-BASE:pc-BASE+4], 'little')
def signed(x, bits):
    return x-(1<<bits) if x & (1<<(bits-1)) else x
def pair(data, pc, store, rd, rs2):
    hi, lo = word(data, pc), word(data, pc+4)
    need((hi & 127, hi >> 7 & 31) == (0x17, rd), 'AUIPC fields')
    need((lo & 127, lo >> 12 & 7, lo >> 15 & 31) == ((0x23 if store else 3), (0 if store else 4), rd), 'memory fields')
    if store:
        need(lo >> 20 & 31 == rs2, 'store source')
        imm = signed((lo >> 25 << 5) | (lo >> 7 & 31), 12)
    else:
        need(lo >> 7 & 31 == rs2, 'load destination')
        imm = signed(lo >> 20, 12)
    return (pc + signed(hi & 0xfffff000, 32) + imm) & 0xffffffff

def decode(data):
    need(len(data)==76800, 'size')
    for pc, raw in WINDOWS.items():
        raw=bytes.fromhex(raw)
        need(data[pc-BASE:pc-BASE+len(raw)] == raw, 'window %#x' % pc)
    sites = [(0x81ee,False,10,10),(0xa870,True,15,0),(0xa8b8,True,14,15),(0xa8dc,True,14,15),(0xa90c,True,14,15)]
    addresses = {hex(pc):hex(pair(data,pc,store,rd,rs2)) for pc,store,rd,rs2 in sites}
    need(all(x=='0x2000bed5' for x in addresses.values()), 'effective addresses')
    return {'pair_addresses':addresses,'gp_offset':0x7ed5,'reset_zero_range':['0x20004080','0x2000c958'], 'store_sites':['0xa874','0xa8bc','0xa8e0','0xa910'], 'store_values':[0,None,2,3], 'store_values_scope':'conditional on execution along the checked local instruction sequences; null means unknown; no reachability or last-writer claim'}
def snapshot(path):
    try:
        b=path.read_bytes(); return b, {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
    except OSError as e: return None, {'error':str(e)}
def main():
    args=sys.argv[1:]; path=IMAGE
    if '--image' in args and args.index('--image')+1<len(args): path=Path(args[args.index('--image')+1])
    before,pre=snapshot(path); data,actual=snapshot(path)
    out={'passed':False,'local_checks':False,'input':str(path),'pre':pre,'actual':actual}
    try:
        need(args in ([],['--skip-hash']) or (len(args) in (2,3) and args[0]=='--image' and (len(args)==2 or args[2]=='--skip-hash')), 'usage: proof.py [--image PATH] [--skip-hash]')
        need(before is not None and data is not None and before==data, 'input unreadable or changed')
        out['evidence']=decode(data)
        need('--skip-hash' in args or actual['sha256']==SHA, 'identity mismatch')
        out['local_checks']=True
    except Exception as e: out['error']=str(e)
    finally:
        after,out['post']=snapshot(path)
        if after is None or after!=before or after!=data:
            out['local_checks']=False
            out.setdefault('error','input unreadable or changed')
    print(json.dumps(out,sort_keys=True)); return 1
if __name__=='__main__': sys.exit(main())
