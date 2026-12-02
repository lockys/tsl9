#!/usr/bin/env python3
"""Bounded prefixes after a synthetic provider clobbers s0 above 65535.

The optional budget snapshot is not a terminal state and does not prove a loop
is infinite. The provider and ordinary RAM are synthetic; source length 1039 is
only the initial entry value, not a post-call invariant.
"""
import importlib.util,json,types
from pathlib import Path
H=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('multi',H/'tx_multicall_clobber.py');multi=importlib.util.module_from_spec(s);s.loader.exec_module(multi)

def run(length,limit=160):
 d=json.loads((H/'tx_difference_fixture.json').read_text(encoding='utf-8'))
 a,b,_=multi.entry.m.construct(multi.entry.m.BIN.read_bytes(),d)
 engine,_=multi.patched_engine(budget_snapshot=True)
 wrapped=types.SimpleNamespace(execute=lambda code,regs,mem,stub:engine.execute(code,regs,mem,limit=limit,stub=stub))
 return multi.entry.compare(a,b,1039,0,0,[],engine=wrapped,stub_override=[multi.action(1,{8:length})])

def main():
 for length in (0x10000,0x10001,0x7fffffff,0xffffffff):
  out=run(length)
  if out['boundary']!='budget':raise ValueError('unexpected boundary before budget')
  gates=sum(1 for pc,*_ in out['trace'] if pc==0x8b10)
  if gates<2:raise ValueError('expected repeated loop gates')
  print(f'PASS: live s0={length:#010x}, budget=160, {gates} loop gates; boundary=budget')
 print('LIMIT: finite prefix only; successful synthetic memory and normal provider return; no termination or hardware claim')
if __name__=='__main__':main()
