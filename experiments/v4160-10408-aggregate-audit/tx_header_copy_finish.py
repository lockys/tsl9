#!/usr/bin/env python3
"""Compare decoded TX header, loop and tail with shared synthetic RAM.

Begins after admission at 0x8ace. Synthetic bank, live length and addresses;
no provider, fault, MMIO, asynchronous execution, actual CPU or hardware proof.
"""
import argparse, importlib.util, json
from pathlib import Path
H=Path(__file__).resolve().parent

def load(n,f):
 s=importlib.util.spec_from_file_location(n,H/f); x=importlib.util.module_from_spec(s); s.loader.exec_module(x); return x
header=load('header','tx_header_decoder.py'); comp=load('comp','tx_copy_finish_composition.py'); MASK=0xffffffff

def exercise(original,candidate,n,bank,delta,sp_alias=False):
 dest=(0x2000b192+1062*bank)&MASK; source=(dest+delta)&MASK
 r=[0]*32; r[2]=((dest+5+n-28)&MASK if sp_alias else 0x2000d000); r[3]=0x20004000
 r[8],r[9],r[12],r[19]=n,source,bank,0x123456a7
 desc=0x2000b18c+bank*1062
 addresses={(source+i)&MASK for i in range(n)}|{(dest+i)&MASK for i in range(n+6)}
 addresses|={(r[2]+i)&MASK for i in range(12,32)}|{0x40050+i for i in range(4)}|{(desc+i)&MASK for i in range(2,6)}|{(r[3]+148+4*bank)&MASK}
 initial={x:(x*19+n*7)&255 for x in addresses}
 a,am,ae=header.run(original,r,initial); b,bm,be=header.run(candidate,r,initial)
 comp.tail.m.need((a,am,ae)==(b,bm,be),'header mismatch')
 comp.tail.m.need(a[15]==dest and a[11]==0,'header output')
 comp.tail.m.need(ae==[('write',dest,2,0x7f55),('write',(dest+4)&MASK,1,n&255),('write',(dest+3)&MASK,1,(n>>8)&255),('write',(dest+2)&MASK,1,0xa7)],'header event order')
 for i in range(n+1):
  x,a,am,ae=comp.loop.step(original,a,am,False); y,b,bm,be=comp.loop.step(candidate,b,bm,True)
  comp.tail.m.need((x,a,am,ae)==(y,b,bm,be),'loop mismatch'); comp.tail.m.need(x==('exit' if i==n else 'copy'),'loop outcome')
 first=comp.tail.run(original,a,am,False); second=comp.tail.run(candidate,b,bm,True)
 comp.tail.m.need(first==second,'tail mismatch')
 return initial, first

def main():
 p=argparse.ArgumentParser(description=__doc__); p.add_argument('--receipt',required=True,type=Path); a=p.parse_args()
 raw=a.receipt.read_bytes(); data=json.loads(raw.decode('utf-16' if raw.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8'))
 original,candidate,_=comp.tail.m.construct(comp.tail.m.BIN.read_bytes(),data); count=0
 for n in (0,1,2,7,32,255,1039):
  for bank in (0,1):
   for delta in (-1,0,2,4,5,6,8):
    for alias in (False,True): exercise(original,candidate,n,bank,delta,alias); count+=1
 print(f'PASS: {count} header/copy/tail comparisons with shared memory and source/header/stack aliases')
 print('LIMIT: post-admission synthetic ordinary RAM only; no provider, interrupts, faults or hardware')
if __name__=='__main__': main()
