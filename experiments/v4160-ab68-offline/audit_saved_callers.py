#!/usr/bin/env python3
"""Audit selected saved ET_REL objects; this is not a build or link proof."""
import argparse
import hashlib
from pathlib import Path
import runpy

PARSER_SHA = '00a231e3bbd881a9961c12fefd15565364cd813250a46a7b20851a6b9f3a2141'
OBJECTS = (
 ('carrier-post_table_code_native.o', '825df2fa1f1ac321e2c49389911d0c8a41cfc4f4db49465642f4a09525099807', '.text.tsl9v4160.post_table_code_10288', 0x10c),
 ('carrier-direct_followup_native.o', '7ca8e6008880c9d2792449d652589fcdf432a775ed8284756ca01b5c59ab7183', '.text.tsl9v4160.direct_followup_137c0', 0x306),
 ('carrier-direct_successors_native.o', '193d10e08206c991dd79010e2cbe4683c85dee1a876fd27fd8c9b2a8d3d304b8', '.text.tsl9v4160.direct_successors_ab68', 0),
)
NAME = '__tsl9v4160_call_ab68'

def need(value, message):
 if not value: raise ValueError(message)

def pinned(path, expected):
 data=path.read_bytes()
 need(hashlib.sha256(data).hexdigest()==expected, 'input identity: '+str(path))
 return data

def check(e, section, offset, provider):
 symbols=[s for s in e.symbols if s['name']==NAME]
 need(len(symbols)==1, 'symbol uniqueness')
 s=symbols[0]
 if provider:
  need(0<s['index']<len(e.sections) and e.sections[s['index']]['name']==section and s['value']==0 and s['size']==10, 'provider definition')
  rel=[(r['offset'],r['type'],r['addend'],r['symbol']['name']) for r in e.relocations if r['owner']==section]
  need(rel==[(0,23,32488,'__tsl9v4160_ram'),(4,24,0,'.Ldirect_successors_0000ab68')], 'provider relocation')
 else:
  need(s['index']==0, 'caller undefined symbol')
  rel=[(r['owner'],r['offset'],r['type'],r['addend']) for r in e.relocations if r['symbol']['name']==NAME]
  need(rel==[(section,offset,17,0)], 'caller relocation')
  matching=[x for x in e.sections if x['name']==section]
  need(len(matching)==1, 'caller section')
  code=e.data(matching[0])[offset:offset+4]
  need(len(code)==4 and int.from_bytes(code,'little') & 0xfff == 0xef, 'caller instruction is JAL ra')

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('object_root',type=Path,help='saved build root containing c and cpp')
 p.add_argument('parser',type=Path,help='saved elf32.py parser')
 a=p.parse_args()
 pinned(a.parser,PARSER_SHA)
 elf=runpy.run_path(str(a.parser))['ELF']
 for lang in ('c','cpp'):
  for i,(name,digest,section,offset) in enumerate(OBJECTS):
   path=a.object_root/lang/name
   pinned(path,digest)
   check(elf(path),section,offset,i==2)
   pinned(path,digest)
   print(f'PASS {lang} {name}: '+('provider' if i==2 else f'JAL relocation {section}+{offset:#x}'))
 pinned(a.parser,PARSER_SHA)
 print('LIMIT: preexisting selected objects and local parser; no fresh build, final link, RAM binding, full call graph or runtime proof')

if __name__=='__main__': main()
