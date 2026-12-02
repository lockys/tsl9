#!/usr/bin/env python3
"""Compare pinned TX instruction traces from entry with a restricted opaque stub.

The existing interpreter permits at most one stub return and modifies only a0
and mapped memory. A second call is a stop, not an emulated provider. No CPU,
real provider, concurrency, reachability, hardware or full ABI claim.
"""
import argparse,importlib.util,json
from pathlib import Path
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[1]
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
m=load('map',HERE/'tx_instruction_map.py'); cpu=load('boundary',ROOT/'scripts/verify-tx-call-boundary.py')

def compare(orig,cand,n,case,ret,provider_writes,engine=None,stub_override=None):
 regs=[0]*32; regs[1:4]=[0x12345678,0x2000d020,0x20004000]
 regs[8:14]=[8,9,0x1234,0xa7,0x20008000,n]
 mem={a:(a*13+n)&255 for a in range(0x2000d000,0x2000d028)}
 mem.update({a:0 for a in range(0x20004000,0x20004180)})
 mem.update({a:(a*7)&255 for a in range(0x20008000,0x20008000+n)})
 mem.update({a:0 for a in range(0x2000b18c,0x2000b18c+2124)})
 mem.update({a:0 for a in range(0x40050,0x40054)})
 mem.update({a:0 for a in range(0x4013c,0x40140)})
 # case 0 tries the first lane; case 1 matches the reserved sentinel;
 # case 2 matches neither lane and returns without a provider call.
 if case==1: regs[10]=0xfffe
 first=(0x1234,0xfffe,0)[case]
 second=(0x1234,0,0)[case]
 for off,value in ((150,first),(154,second)):
  mem[regs[3]+off]=value&255; mem[regs[3]+off+1]=value>>8
 mem[0x4013c],mem[0x4013d],mem[0x4013e],mem[0x4013f]=0x78,0x56,0x34,0x12
 stub={'target':0x12345678,'return':ret,'writes':provider_writes} if stub_override is None else stub_override
 engine=cpu if engine is None else engine
 one=engine.execute(orig,regs,mem,stub=stub); two=engine.execute(cand,regs,mem,stub=stub)
 # Normalized trace PCs can share labels but some internal temp regs differ;
 # compare externally exposed architectural boundary, writes and memory only.
 for k in ('boundary','target','return_pc','registers','writes','memory','calls'):
  m.need(one.get(k)==two.get(k),f'boundary mismatch: {k}')
 return one

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--receipt',required=True,type=Path);a=p.parse_args()
 raw=a.receipt.read_bytes(); d=json.loads(raw.decode('utf-16' if raw.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8'))
 orig,cand,_=m.construct(m.BIN.read_bytes(),d); count=0; boundaries={}
 for n in (0,1,7,32,255,1039,1040):
  for case in (0,1,2):
   for ret in (0,1,2,0xffffffff):
    for writes in ([],[(0x20008000,1,0xaa)] if n else []):
     result=compare(orig,cand,n,case,ret,writes); key=result['boundary']; boundaries[key]=boundaries.get(key,0)+1; count+=1
 print(f'PASS: {count} comparisons from TX entry, stops={boundaries}')
 print('LIMIT: one opaque stub maximum, only a0/memory changes; second call stops; no ABI or hardware proof')
if __name__=='__main__':main()
