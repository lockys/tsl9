"""Offline original-bit CFG, bounded tail and native-overlap review."""
from pathlib import Path
import hashlib,importlib.util,json,struct,sys
ROOT=Path(__file__).resolve().parent;W=ROOT.parents[2]
P=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PARSER=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-review/review-vectors.py'
BASELINE=W/'experiments/tsl9-v4160-startup/evidence'
MAINREVIEW=W/'apk-analysis/tsl9-v4160-dependencies-2026-10-20/main-review/review.json'
SHA=lambda b:hashlib.sha256(b).hexdigest()
SX=lambda x,n:x-(1<<n) if x&(1<<(n-1)) else x


def main():
 b=P.read_bytes();assert len(b)==76800 and SHA(b)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
 sys.dont_write_bytecode=True;spec=importlib.util.spec_from_file_location('sealed_host_bit_decoder',PARSER);host=importlib.util.module_from_spec(spec);spec.loader.exec_module(host);host.P=P;host.B=b
 graphs=[host.graph(a) for a in [0x8180,0x9250,0x17bf6]]
 assert [g['captured_extent']['bytes'] for g in graphs]==[42,64,88] and all(g['unvisited_bytes_within_extent']==0 for g in graphs)
 existing=[];baseline_hashes={}
 for name in ['vector-plan.json','callee-plan.json','main-plan.json']:
  p=BASELINE/name;baseline_hashes[name]=SHA(p.read_bytes());x=json.loads(p.read_text());existing.extend(dict(source=name,**s) for s in x['sections'])
 p=BASELINE/'clock-evidence.json';clock=json.loads(p.read_text());baseline_hashes[p.name]=SHA(p.read_bytes());existing.append(dict(source=p.name,originalVA=clock['start'],bytes=clock['bytes']))
 p=BASELINE/'startup-evidence.json';sel=json.loads(p.read_text())['selected'];baseline_hashes[p.name]=SHA(p.read_bytes())
 existing.extend([dict(source=p.name,originalVA=sel['entry_model_VA'],bytes=sel['reset_bytes']),dict(source=p.name,originalVA=sel['initializer_model_address'],bytes=sel['initializer_bytes']),dict(source=p.name,originalVA=sel['data_start'],bytes=sel['ram_carrier_bytes'])])
 overlaps=[]
 for old in existing:
  if isinstance(old['originalVA'],str):old['originalVA']=int(old['originalVA'],0)
  if isinstance(old['bytes'],str):old['bytes']=int(old['bytes'],0)
 for g in graphs:
  start,end=g['captured_extent']['original_va'],g['captured_extent']['end_exclusive']
  for old in existing:
   if max(start,old['originalVA'])<min(end,old['originalVA']+old['bytes']):overlaps.append(dict(new_entry=g['entry'],old=old))
 assert not overlaps
 pairs=[];direct=[];gp=[];instructions=[];control_count=0
 for g in graphs:
  for i in g['instructions']:
   instructions.append(i);pc=i['va'];raw=bytes.fromhex(i['raw_hex']);w=int.from_bytes(raw,'little')
   if len(raw)==4:
    op=w&127
    if op==0x17:
     lo=struct.unpack_from('<I',b,pc+4-0x8000)[0];assert lo&127 in [3,0x13,0x23] and (w>>7)&31==(lo>>15)&31
     imm=(((lo>>25)<<5)|((lo>>7)&31)) if lo&127==0x23 else lo>>20
     pairs.append(dict(highPC=pc,lowPC=pc+4,target=(pc+SX(w&0xfffff000,32)+SX(imm,12))&0xffffffff,low_format='S' if lo&127==0x23 else 'I'))
    if op in [0x6f,0x63]:control_count+=1
    if op in [3,0x13,0x23] and (w>>15)&31==3:
     imm=(((w>>25)<<5)|((w>>7)&31)) if op==0x23 else w>>20
     gp.append(dict(originalPC=pc,displacement=SX(imm,12),numeric_address=(0x20004000+SX(imm,12))&0xffffffff,original_opcode=i['disassembly']))
   else:
    q=w&3;f3=w>>13
    if q==1 and f3 in [1,5,6,7]:control_count+=1
  direct.extend(dict(caller=g['entry'],**c) for c in g['calls'] if 'target' in c)
 core_sites=[i for i in instructions if i['va']<0x10000 and (i['flow'] in ['direct_call','direct_jump','conditional_branch'])]
 assert len(core_sites)==18
 result=dict(schema='ID2966-core-flow-bounded-CFG-v1',passed=True,source=dict(path=str(P),bytes=len(b),sha256=SHA(b)),sealed_main_review_sha256=SHA(MAINREVIEW.read_bytes()),host_parser_sha256=SHA(PARSER.read_bytes()),baseline_native_evidence_sha256=baseline_hashes,
  graphs=graphs,existing_native_sections_checked=existing,overlaps_with_baseline=overlaps,total_captured_bytes=194,core106B_direct_control_count=18,total_direct_control_count=control_count,PCREL_pairs=pairs,direct_calls=direct,
  indirect_calls=[dict(caller=g['entry'],**c) for g in graphs for c in g['calls'] if 'target' not in c],GP_relative_sites=gp,
  bounded_tail=dict(entry=0x17bf6,bytes=88,end_exclusive=0x17c4e,external_tail_target=0x17b92,target_body_not_followed=True,normal_return_not_invented=True),
  native_tail_can_be_included=True,source_types_or_IRQ_ABI_proved=False,network=False,target_executed=False,emulation=False,hardware=False,target_ready=False,ota_verified=False)
 (ROOT/'cfg-review.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
 print(json.dumps(dict(passed=True,bytes=194,sections=3,base_direct_controls=18,total_direct_controls=control_count,PCREL_pairs=len(pairs),overlap=False,tail_target='0x17b92',new_pointer_targets_known=False)))


if __name__=='__main__':main()
