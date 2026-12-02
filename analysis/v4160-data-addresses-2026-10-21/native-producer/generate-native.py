"""Emit only admitted original RO fragments. No native target execution."""
from pathlib import Path
import argparse, ast, hashlib, json
HERE=Path(__file__).resolve().parent;W=HERE.parents[2]
ROOT=W/'experiments/tsl9-v4160-startup'
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
BASE=W/'experiments/tsl9-v4160-startup/build/callback-address-bindings-0b4a6ce2f7784943addbbae92d816c61/verification.json'
sha=lambda b:hashlib.sha256(b).hexdigest()
def pin(p):
 b=p.read_bytes();return dict(path=p.relative_to(W).as_posix(),bytes=len(b),sha256=sha(b))
def rd(p):return json.loads(p.read_bytes())
def encode(v):return(json.dumps(v,indent=2)+'\n').encode()
def need(x,m):
 if not x:raise AssertionError(m)
RECORDS={0x19de0:[0x8b90,0,0x85c8],0x19dfc:[0,0x888c,0],0x1a668:[0x10d30,0x10d2e,0],0x1a674:[0x10c36,0x11544,0x10c34]}
def sections():
 raw=FW.read_bytes();assert sha(raw)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
 assert sha(BASE.read_bytes())=='4902657856615eb9ce94db4c88e93c8d462441067505c1256e7035dce44f77be'
 text=(ROOT/'verify-retained-data-extension.py').read_text(encoding='utf8');tree=ast.parse(text)
 nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name in('intervals','expected_sections','allocations_union')]
 assert len(nodes)==3
 scope=dict(need=need,digest=sha,RECORDS=RECORDS)
 exec(compile(ast.Module(body=nodes,type_ignores=[]),'<pure expected RO intervals>','exec'),scope)
 output=scope['expected_sections'](rd(BASE),raw)
 assert len(output)==21 and sum(s['bytes']for s in output)==285
 origin=dict(path=(ROOT/'verify-retained-data-extension.py').relative_to(W).as_posix(),selected_functions={n.name:dict(source=ast.get_source_segment(text,n),sha256=sha(ast.get_source_segment(text,n).encode()))for n in nodes},baseline=pin(BASE),firmware=pin(FW),reuse_scope='three pure functions only; parent main/import graph is not invoked')
 return output,origin
def emitted(items):
 guard='TSL9_V4160_RETAINED_DATA_NATIVE_H'
 header='#ifndef '+guard+'\n#define '+guard+'\n\n/* Finite source fragments, not original whole-object or ABI declarations. */\n#ifdef __cplusplus\nextern "C" {\n#endif\n'
 for s in items:header+='extern const unsigned char '+s['symbol']+'['+str(s['bytes'])+'];\n'
 header+='#ifdef __cplusplus\n}\n#endif\n#endif\n'
 source='#include "retained_data_native.h"\n\n/* Exact observed source bytes. Pointer words require original VA placement.\n * Available read fragments do not establish runtime bounds or immutability. */\n'
 for s in items:
  source+='\n/* Original '+format(s['originalVA'],'X')+'..'+format(s['originalVA']+s['bytes'],'X')+'; '+s['capture_role']+'. */\n'
  source+='__attribute__((used, aligned(1), section("'+s['name']+'")))\nconst unsigned char '+s['symbol']+'['+str(s['bytes'])+'] = {\n'
  values=list(bytes.fromhex(s['raw_hex']))
  for i in range(0,len(values),16):source+='    '+','.join('0x%02x'%x for x in values[i:i+16])+',\n'
  source+='};\n'
 return source.encode(),header.encode()
def proofs():
 out=[]
 expected={'record-views':('seal.json','8c588d92302d05ef6345f9f536a62b4d2b9bf15b75dcd19f1b62dc145315037c'),'retained-read-domains':('seal.json','78b3c10befe74d2c13d276abceb2d7036bf5ded800d7eda082f114d4dc7b08aa'),'data-obligations':('final-audit.json','2dfcdcc1647b49ed29fd94636665e742d8a59ca49406e79c0c1d53c652267165')}
 for name,(terminal,ident) in expected.items():
  p=HERE.parent/name/terminal;assert p.is_file(),'Required completed proof: '+name
  raw=p.read_bytes();s=json.loads(raw);assert s['passed']
  assert sha(raw)==ident,'Proof seal identity: '+name
  members=s.get('members',s.get('files'));assert members
  if isinstance(members,dict):members=[dict(path=k,**v)for k,v in members.items()]
  for row in members:
   child=p.parent/row['path'];b=child.read_bytes();assert len(b)==row['bytes'] and sha(b)==row['sha256']
  out.append(dict(scope=name,seal=terminal,sha256=sha(raw)))
 return out
def plan(items):
 return dict(schema='ID2966-retained-data-native-plan-v1',source='src/retained_data_native.c',header='src/retained_data_native.h',source_sha256=sha((HERE/'src/retained_data_native.c').read_bytes()),header_sha256=sha((HERE/'src/retained_data_native.h').read_bytes()),source_firmware_sha256=sha(FW.read_bytes()),baseline=pin(BASE),sections=items,defined_symbols=[dict(name=s['symbol'],section=s['name'],originalVA=s['originalVA'],elf_type=1,size=s['bytes'])for s in items],relocations=[],expected_undefined_symbols={},RO_bytes=285,code_bytes=0,proofs=proofs(),word_policy='fixed-originalVA-raw32; no general rebase support',data_runtime_contracts_closed=0,original_C_object_extents_proved=False,original_resident_ABI_proved=False,target_executed=False,emulation=False,network=False,hardware=False,native_BIN=False,OTA_ready=False)
def main():
 p=argparse.ArgumentParser();p.add_argument('--write-sources',action='store_true');p.add_argument('--write-plan',action='store_true');p.add_argument('--check',action='store_true');a=p.parse_args();assert sum((a.write_sources,a.write_plan,a.check))==1
 items,origin=sections();src,hdr=emitted(items)
 files={'src/retained_data_native.c':src,'src/retained_data_native.h':hdr,'sections.json':encode(items),'sections-origin.json':encode(origin)}
 if a.write_sources:
  assert not(HERE/'final-audit.json').exists()
  for name,b in files.items():q=HERE/name;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(b)
 else:
  for name,b in files.items():assert(HERE/name).read_bytes()==b,'Byte-exact generated source: '+name
 if a.write_plan:
  assert not(HERE/'final-audit.json').exists();(HERE/'plan.json').write_bytes(encode(plan(items)))
 elif a.check and(HERE/'plan.json').exists():assert(HERE/'plan.json').read_bytes()==encode(plan(items))
 print(json.dumps(dict(passed=True,readonly=a.check,sections=21,RO_bytes=285,plan_present=(HERE/'plan.json').exists())))
if __name__=='__main__':main()
