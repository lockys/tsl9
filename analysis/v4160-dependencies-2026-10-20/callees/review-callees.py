"""Bounded ID2966 raw-bit CFG audit. Reuses the sealed host-only decoder.
Does not run target code or modify prior parsers / source trees.
"""
from pathlib import Path
import hashlib,importlib.util,json,struct,sys
ROOT=Path(__file__).resolve().parent
W=ROOT.parents[2]
P=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PARSER=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-review/review-vectors.py'
SHA=lambda b:hashlib.sha256(b).hexdigest()
ENTRIES=[0x81b0,0x93ee,0x12bc8,0x18d78,0x18e86,0x19272,0x19296]
SX=lambda x,n:x-(1<<n) if x&(1<<(n-1)) else x


def main():
 b=P.read_bytes();assert len(b)==76800 and SHA(b)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
 sys.dont_write_bytecode=True
 spec=importlib.util.spec_from_file_location('sealed_host_RV32_decoder',PARSER);decoder=importlib.util.module_from_spec(spec);spec.loader.exec_module(decoder)
 decoder.P=P;decoder.B=b
 graphs=[decoder.graph(entry) for entry in ENTRIES]
 # Actual tail branch from19296 makes this adjacent leaf necessary; no guessed
 # first-RET extension or SDK template supplies its bytes.
 tail=next(g for g in graphs if g['entry']==0x19296)
 assert tail['direct_edges_outside_bound']==[0x19282]
 leaf=decoder.graph(0x19282);assert not leaf['direct_edges_outside_bound'];graphs.append(leaf)
 instructions={};owners={};overlap=[]
 for g in graphs:
  assert g['unvisited_bytes_within_extent']==0
  assert all(x['flow'] in ['return','indirect_tail'] for x in g['other_terminals'])
  for i in g['instructions']:
   if i['va'] in instructions:assert i==instructions[i['va']]
   instructions[i['va']]=i
   for addr in range(i['va'],i['va']+i['bytes']):owners.setdefault(addr,[]).append(g['entry'])
 overlap=[dict(originalVA=addr,entries=v) for addr,v in owners.items() if len(v)>1]
 pc_pairs=[];gp_sites=[];abs_lui=[]
 for pc,i in sorted(instructions.items()):
  w=int.from_bytes(bytes.fromhex(i['raw_hex']),'little')
  if i['bytes']!=4:continue
  op=w&127
  if op==0x17:
   lo=struct.unpack_from('<I',b,pc+4-0x8000)[0];lop=lo&127;assert lop in [3,0x13,0x23,0x67] and ((lo>>15)&31)==((w>>7)&31)
   immediate=(((lo>>25)<<5)|((lo>>7)&31)) if lop==0x23 else lo>>20
   pc_pairs.append(dict(highPC=pc,lowPC=pc+4,original_target=(pc+SX(w&0xfffff000,32)+SX(immediate,12))&0xffffffff,low_format='S' if lop==0x23 else 'I'))
  if op in [3,0x13,0x23] and ((w>>15)&31)==3:
   imm=(((w>>25)<<5)|((w>>7)&31)) if op==0x23 else w>>20
   gp_sites.append(dict(originalPC=pc,displacement=SX(imm,12),numeric_address=(0x20004000+SX(imm,12))&0xffffffff))
  if op==0x37:abs_lui.append(dict(originalPC=pc,value=w&0xfffff000,register=(w>>7)&31))
 report=dict(schema='ID2966-seven-callees-CFG-v1',passed=True,source=dict(path=str(P),bytes=len(b),sha256=SHA(b)),host_parser=dict(path=str(PARSER),sha256=SHA(PARSER.read_bytes()),no_bytecode_cache_written=True),
  requested_entries=ENTRIES,additional_proved_tiny_leaf=dict(entry=0x19282,reason='Original19296 direct tail-JAL target; verified entire20-byte leaf returns at19294'),
  graphs=graphs,distinct_instruction_count=len(instructions),physical_captured_bytes=len(owners),overlap_bytes=overlap,PCREL_pairs=pc_pairs,gp_relative_sites=gp_sites,absolute_LUI_witnesses=abs_lui,
  direct_calls=sorted(set(c['target'] for g in graphs for c in g['calls'] if 'target' in c)),indirect_calls=[dict(caller=g['entry'],**c) for g in graphs for c in g['calls'] if 'target' not in c],
  dynamic_pointer_obligations=['Prior platform pointer obligations remain unproved.','81B0 reads function pointer at numeric resident-ROM slot0x4007C, then C.JALR; pointer value/body/ABI unknown.'],
  source_types_or_IRQ_ABI_proved=False,network=False,target_executed=False,emulation=False,hardware=False,target_ready=False,ota_verified=False)
 (ROOT/'cfg-review.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
 print(json.dumps(dict(passed=True,entries=len(graphs),physical_bytes=len(owners),overlap_bytes=len(overlap),extents=[(hex(g['entry']),g['captured_extent']['bytes'],hex(g['captured_extent']['end_exclusive'])) for g in graphs],PCREL_targets=[hex(x['original_target']) for x in pc_pairs],direct_calls=[hex(x) for x in report['direct_calls']]),ensure_ascii=False))


if __name__=='__main__':main()
