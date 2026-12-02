#!/usr/bin/env python3
"""Seeded, bounded TX differential cases; synthetic effects, no ROM execution."""
import argparse,collections,importlib.util,json,random
from pathlib import Path
H=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('multi',H/'tx_multicall_clobber.py');multi=importlib.util.module_from_spec(s);s.loader.exec_module(multi)

def cases(seed,count):
 rng=random.Random(seed)
 for i in range(count):
  n=rng.randrange(1,33); actions=[]
  redirected=bool(rng.randrange(2)); slot=0x87654320 if redirected else 0x12345678
  for j in range(2):
   changes={8:rng.randrange(n+1),19:rng.getrandbits(32)}
   if rng.randrange(3)==0: changes[2]=rng.choice((0x2000d000,0x2000d004,0x2000d008))
   writes=[(0x20008000+rng.randrange(n),1,rng.randrange(256)),(0x2000d01c,4,rng.getrandbits(32))]
   if j==0 and redirected: writes.append((0x4013c,4,slot))
   a=multi.action(rng.choice((0,1,2,0xffffffff)),changes,writes)
   if j==1: a['target']=slot
   actions.append(a)
  yield i,n,actions

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--fixture',type=Path,default=H/'tx_difference_fixture.json');p.add_argument('--count',type=int,default=512);a=p.parse_args()
 if not 1<=a.count<=10000: raise ValueError('count outside bounds')
 d=json.loads(a.fixture.read_text(encoding='utf-8'));orig,cand,_=multi.entry.m.construct(multi.entry.m.BIN.read_bytes(),d)
 engine,digest=multi.patched_engine();outcomes=collections.Counter()
 for i,n,actions in cases(0x4160,a.count):
  try: result=multi.entry.compare(orig,cand,n,0,0,[],engine=engine,stub_override=actions)
  except Exception as exc: raise RuntimeError(f'seed 0x4160 case {i}, n={n}, actions={actions!r}') from exc
  outcomes[(result['boundary'],len(result['calls']))]+=1
 print(f'PASS: seed 0x4160, {a.count} cases: {dict(outcomes)}')
 print(f'LIMIT: successful synthetic RAM accesses and normal provider returns; no hardware or full equivalence; interpreter SHA-256 {digest}')
if __name__=='__main__':main()
