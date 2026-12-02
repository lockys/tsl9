#!/usr/bin/env python3
"""Temporary in-memory extension of the existing pinned interpreter.

Adds up to two externally specified calls and explicit register clobbers. This
is a bounded experiment, not a CPU emulator or a claim about resident ROM.
"""
import argparse, hashlib, importlib.util, json, types
from pathlib import Path
H=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('entry',H/'tx_entry_provider_comparison.py'); entry=importlib.util.module_from_spec(s);s.loader.exec_module(entry)
SOURCE=entry.ROOT/'scripts/verify-tx-call-boundary.py'

def patched_engine(budget_snapshot=False):
 raw=SOURCE.read_bytes(); text=raw.decode('utf-8')
 start=text.index('    if stub is not None:\n        if not isinstance(stub, dict)')
 end=text.index('\n    def access(',start)
 validate='''    if stub is not None:
        if not isinstance(stub, list) or len(stub)>2:
            raise ValueError('invalid call list')
        for action in stub:
            if not isinstance(action, dict) or set(action)!={'target','return','writes','registers'}:
                raise ValueError('invalid call action')
            if any(type(action[k]) is not int or not 0<=action[k]<=MASK for k in ('target','return')):
                raise ValueError('invalid call target/result')
            if not isinstance(action['writes'], list) or len(action['writes'])>64 or not isinstance(action['registers'], dict):
                raise ValueError('invalid call modifications')
            if any(type(k) is not int or not 1<=k<=31 or k in (1,10) or type(v) is not int or not 0<=v<=MASK for k,v in action['registers'].items()):
                raise ValueError('invalid register clobber')
'''
 text=text[:start]+validate+text[end:]
 replacements=[("if stub is None or calls:","if stub is None or len(calls) >= len(stub):"),
               ("            if target != stub['target'] or stub['target'] & 1:","            action = stub[len(calls)]\n            if target != action['target'] or action['target'] & 1:"),
               ("            for item in stub['writes']:","            for item in action['writes']:"),
               ("            r[10] = stub['return']\n            pc += 2", "            r[10] = action['return']\n            for register, value in action['registers'].items(): r[register] = value\n            pc += 2")]
 if budget_snapshot:
  replacements.append(("    raise ValueError('instruction budget exhausted')", "    return {'pc': pc, 'boundary': 'budget', 'registers': r, 'writes': writes, 'trace': trace, 'memory': mem, 'calls': calls}"))
 for old,new in replacements:
  if text.count(old)!=1: raise ValueError('interpreter adaptation does not match uniquely')
  text=text.replace(old,new)
 module=types.ModuleType('tx_extended'); module.__file__=str(SOURCE)
 exec(compile(text,str(SOURCE),'exec'),module.__dict__)
 return module, hashlib.sha256(raw).hexdigest()

def action(ret, regs=None, writes=None):
 return {'target':0x12345678,'return':ret,'registers':regs or {},'writes':writes or []}

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--receipt',required=True,type=Path);a=p.parse_args()
 raw=a.receipt.read_bytes();d=json.loads(raw.decode('utf-16' if raw.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8'))
 orig,cand,_=entry.m.construct(entry.m.BIN.read_bytes(),d);engine,digest=patched_engine(); outcomes={}; cases=0
 for n in (1,7,32):
  scenarios=[(action(1),), (action(0),action(1)), (action(0),action(0)),
             (action(1,{8:0,19:0xff}),), (action(0,{18:0}),),
             (action(1,{8:1,9:0x20008000},[(0x20008000,1,0xaa)]),),
             (action(0),action(1,{8:1,19:0x55},[(0x2000d01c,4,0x1000)])),
             (action(1,{2:0x2000d004}),),
             (action(0,writes=[(0x4013c,4,0x87654320)]),
              dict(action(1),target=0x87654320))]
  for seq in scenarios:
   result=entry.compare(orig,cand,n,0,0,[],engine=engine,stub_override=list(seq))
   key=(result['boundary'],len(result['calls']));outcomes[key]=outcomes.get(key,0)+1;cases+=1
 print(f'PASS: {cases} entry-to-boundary comparisons with two-call and register-clobber scenarios: {outcomes}')
 print(f'Interpreter source SHA-256: {digest}; source patched only in memory')
 print('LIMIT: synthetic chosen clobbers, normal call return, mapped ordinary RAM; no hardware or ABI guarantee')
if __name__=='__main__':main()
