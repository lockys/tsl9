"""Offline reference/capture metadata only; never opens original BIN/data/ROM."""
from pathlib import Path
from collections import Counter
import copy
import hashlib
import importlib.util
import json
import re
import sys

HERE=Path(__file__).resolve().parent;R=HERE.parent;W=R.parent
P=W/'seventy-first-round/model-root/experiments/tsl9-contract-model'
HEADER=W/'hardware/wchble_rom.h';SEL=W/'ninth-round/rom/official-header.json'
HELPER=W/'seventieth-round/independent-memory-implementation-review/audit.py'
MEMBERS=['README.md','contract.json','audit.py','evidence.json','validation.json']
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(b):return hashlib.sha256(b).hexdigest()
def ident(p):
 assert p.suffix.lower()!='.bin'
 b=p.read_bytes();return {'bytes':len(b),'sha256':sha(b)}
def write(name,obj):(HERE/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def pair_targets(rows):
 out=[]
 for i,r in enumerate(rows):
  if not r['opcode'].startswith('auipc '):continue
  lo=rows[i+1];hi=int.from_bytes(bytes.fromhex(r['bytes']),'little');low=int.from_bytes(bytes.fromhex(lo['bytes']),'little')
  assert r['size']==lo['size']==4 and hi&127==0x17 and low&127==0x13 and (low>>12)&7==0
  rd=(hi>>7)&31;assert (low>>15)&31==rd and (low>>7)&31==rd
  imm=low>>20;imm=imm-4096 if imm&2048 else imm
  target=(r['addr']+(hi&0xfffff000)+imm)&0xffffffff
  out.append({'HI_site':r['addr'],'LO_site':lo['addr'],'target':target,'HI_type':23,'LO_type':24})
 return out

def expected_valid(x):
 return x['platform']['UND']==218 and x['platform']['relocations']==1840 and x['memory']['bindings']==38 and x['memory']['UND']==180 and x['memory']['NOBITS_bytes']==35152 and x['memory']['initializer_bytes']==136 and x['BLE_unit']['UND']==9 and x['BLE_unit']['relocations']==42

def collect():
 contract=read(HERE/'contract.json');cap=read(R/'callback87c4-code.json');corrected=read(R/'callback87c4-code-corrected.json')
 for k in ['start','end_exclusive','bytes','instructions','rows','edges','external','raw_scope_sha256','runtime_sha256','canonical_sha256']:assert cap[k]==corrected[k]
 assert (cap['start'],cap['end_exclusive'],cap['bytes'],cap['instructions'])==(0x87c4,0x8a3c,632,217)
 assert len(cap['external'])==15 and all(x['kind']=='ucall' for x in cap['external'])
 pairs=pair_targets(cap['rows']);assert len(pairs)==5
 assert Counter(x['target'] for x in pairs)==Counter({0x2000b18c:2,0x2000bdf8:2,0x19a78:1})
 assert 0x2000bdf8-0x20004000==32248<35152
 rows={x['addr']:x for x in cap['rows']};edges={tuple(e) for e in cap['edges']}
 path=[x['addr'] for x in cap['rows'] if x['addr']<=0x87e4]+[0x8836,0x883a,0x8a22,0x8a26,0x8a2a,0x8a2e,0x8a32,0x8a34]
 assert all((a,b) in edges for a,b in zip(path,path[1:]))
 assert all(not rows[a]['opcode'].split(' ',1)[-1].startswith('a0,') and not rows[a]['opcode'].startswith('jalr') for a in path[:-1])
 assert rows[0x8a26]['opcode']=='lw a5, 420(a5)' and rows[0x8a32]['opcode']=='li a1, 0'
 # Authoritative retained public declarations; selected source lines are ASCII.
 b=HEADER.read_bytes();lines=b.splitlines();manifest=read(W/'hardware/official-source-manifest.json')
 origin=next(x for x in manifest if x['filename']=='wchble_rom.h')
 assert sha(b)==origin['sha256'] and len(b)==origin['bytes']==243882
 def segment(lo,hi):return b'\n'.join(lines[lo-1:hi]).decode('ascii',errors='replace')
 assert 'LIB_FLASH_BASE_ADDRESSS   0x00040000' in segment(2713,2717)
 assert 'LIB_FLASH_BASE_ADDRESSS+0x34' in segment(2719,2725)
 assert 'GATTServApp_RegisterService' in segment(3990,3991) and 'BLE_LIB_JT(63)' in segment(3990,3991)
 assert 'uint16_t numAttrs, uint8_t encKeySize,gattServiceCBs_t *pServiceCBs' in segment(3990,3991)
 assert all(x in segment(1823,1828) for x in ['pfnReadAttrCB','pfnWriteAttrCB','pfnAuthorizeAttrCB'])
 assert 'BLE_LIB_JT(92)' in segment(4619,4619) and 'gapRolesCBs_t *pAppCallbacks' in segment(4619,4619)
 assert all(x in segment(2606,2611) for x in ['pfnStateChange','pfnRssiRead','pfnParamUpdate'])
 assert 0x40000+0x34+63*4==0x40130 and 0x40000+0x34+92*4==0x401a4
 sel=read(SEL)
 for name,index,offset in [('GATTServApp_RegisterService',63,304),('GAPRole_PeripheralStartDevice',92,420)]:
  a=next(x for x in sel['aliases'] if x['name']==name);assert a['index']==index and a['offset']==offset
 for name,fields in [('gattServiceCBs_t',['pfnReadAttrCB','pfnWriteAttrCB','pfnAuthorizeAttrCB']),('gapRolesCBs_t',['pfnStateChange','pfnRssiRead','pfnParamUpdate'])]:
  s=next(x for x in sel['structures'] if x['name']==name);assert all(f in '\n'.join(s['lines']) for f in fields)
 seal=read(HELPER.parent/'final-audit.json');g=next(x for x in seal['members'] if x['path']=='audit.py');assert ident(HELPER)=={k:g[k] for k in ['bytes','sha256']}
 spec=importlib.util.spec_from_file_location('retained_ELF_tables',HELPER);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 p=read(W/'seventy-first-round/platform-c.json');l=read(W/'seventy-first-round/layout-c.json');m=read(W/'seventy-first-round/memory-c.json')
 c=next(x for x in p['components'] if Path(x['object']).name.startswith('target_ble_platform-'));e=module.ELF(c['object'])
 assert (len(e.functions()),len(e.und()),len(e.relocs))==(5,8,32)
 symbol=e.symbol('__tsl9_ble_service_callbacks');assert (symbol['index'],symbol['type'],symbol['size'],symbol['value'])==(0,0,0,0)
 assert len(p['ble_bodies'])==5 and sum(x['expected_bytes'] for x in p['ble_bodies'])==946
 refs=[r for x in p['ble_bodies'] for r in x['pc_relative_pairs'] if r['symbol']=='tsl9_runtime_unported_87c4'];assert len(refs)==3
 main=next(x for x in p['ble_bodies'] if x['name']=='tsl9_runtime_unported_8e82')
 assert [0x8e82+x['hi_offset'] for x in refs]==[0x8ed0,0x8f5a,0x8f6c]
 descriptor=next(q for q in main['pc_relative_pairs'] if q['symbol']=='__tsl9_ble_service_callbacks');assert descriptor['original_target']==0x19a94
 assert p['ble_symbolic_jumps']==10 and p['ble_pc_relative_pairs']==11 and 10+11*2==32
 assert (l['code_physical'],l['function_names'],l['public_exports'],l['hidden_aliases'],l['undefined'],l['relocations'])==(285,329,71,44,217,1830)
 assert (m['aliases_bound'],m['undefined'],m['relocations'],m['readonly_bytes'],m['ram_nobits_bytes'])==(37,180,1830,1577,35152)
 caller=(P/'src/target_ble_platform.c').read_text(encoding='utf-8-sig')
 assert all(x in caller for x in ['lui s0, 0x40','lw a5, 304(s0)','auipc a3, %pcrel_hi(__tsl9_ble_service_callbacks)','li a2, 16 # original 0x8f9c','li a1, 4 # original 0x8f9e','mv a0, gp # original 0x8fa0','jalr a5 # original 0x8fa4'])
 assert ident(P/'src/target_ble_platform.c')['bytes']==27660 and ident(P/'src/target_runtime_memory.c')['bytes']==6778
 front=read(W/'seventy-first-round/current-init-frontier.json');assert (front['known_direct_reachable_bodies'],front['known_direct_transfer_sites'],front['address_UND_symbols'],front['address_UND_sites'])==(120,159,7,9)
 assert len(next(x for x in front['symbols'] if x['symbol']=='tsl9_runtime_unported_87c4')['sites'])==3
 assert expected_valid(contract['expected']) and not contract['descriptor']['original_extent_proved'] and not contract['new_data_windows_admitted']
 cases=[{'case':'reference ABI is a candidate, original extent remains unproved','pass':True}]
 for label,group,key,value in [('naive UND decrease','platform','UND',216),('omit ten new relocs','platform','relocations',1830),('forget new RAM alias','memory','bindings',37),('claim memory UND decrease','memory','UND',179),('allocate BDF8 extent','memory','NOBITS_bytes',35168),('grow opaque initializer','memory','initializer_bytes',148),('unit UND doublecounts existing state','BLE_unit','UND',10)]:
  x=copy.deepcopy(contract['expected']);x[group][key]=value;assert not expected_valid(x);cases.append({'case':label,'rejected':True})
 files=[HEADER,SEL,W/'hardware/official-source-manifest.json',W.parent/'tsl9-official-sdk-feasibility.md',W/'fifty-ninth-round/independent-rom-inventory/README.md',R/'callback87c4-code.json',R/'callback87c4-code-corrected.json',R/'SCOPE.md',P/'src/target_ble_platform.c',P/'src/target_ble_platform.h',P/'src/target_runtime_memory.c',P/'layout/runtime-memory.json',W/'seventy-first-round/platform-c.json',W/'seventy-first-round/layout-c.json',W/'seventy-first-round/memory-c.json',W/'seventy-first-round/current-init-frontier.json',HELPER,HELPER.parent/'final-audit.json']
 return {'schema':'r72-independent-descriptor-evidence-v1','phase':'R72 descriptor/callback planning from retained source/reference/capture; no actual new implementation review','input_guards':[{'path':x.as_posix(),**ident(x)} for x in files],'public_full_header_origin':origin,'public_selected_V130_origin':sel['source'],'selected_V130_is_not_a_current_complete_header_or_ROM':True,'public_header_line_ranges':[[1763,1764],[1793,1808],[1823,1828],[2713,2725],[3990,3991],[2606,2611],[4619,4619]],'caller_descriptor_pair':descriptor,'ELF_descriptor_symbol':symbol,'baseline_unit_metadata':{'functions':5,'UND':8,'relocations':32,'code_bytes':946,'public':2,'hidden':0,'object_claimed_sha256':c['object_sha256'],'ELF_tables_sha256':e.meta_sha},'new_PC_pairs':pairs,'new_indirect_calls':15,'existing_87c4_pairs':refs,'StartDevice_selected_path_no_a0_write':path,'new_data_windows_read':[],'descriptor_original_extent_proved':False,'original_pointer_ABI_proved':False,'public_RV32_ILP32_struct_candidate_bytes':12,'candidate_original_span_not_admitted':True,'derived_expected':contract['expected'],'capture_metadata_note':'Original schema label incorrectly says callbackAEEC; corrected capture is guarded and all code/CFG/span/hash fields are equal. Scope uses numeric87C4..8A3C, never the old label.','limits':['No new original code/BIN/canonical/data/ROM read; capture is a retained parent producer, not an independent fresh decode.','Both authoritative header revisions support the API/structure candidate, not actual resident compatibility or original data contents.','Full public header bytes were hashed; no full V1.30 header, archive or public ROM was acquired.','No target compilation/execution/emulation, network, hardware or product change.'],'observed_preview_notes':['Full public header was not UTF8; initial UTF8 decode stopped. Selected raw-byte line ranges were then decoded as public ASCII declarations; original bytes/hash preserved.','Initial ELF summary accidentally called the relocs list; corrected len(e.relocs) metadata access, without any target producer.']},cases

def main(mode):
 assert not (HERE/'final-audit.json').exists(),'sealed: stop'
 data,cases=collect()
 if mode=='capture':
  write('evidence.json',data);write('validation.json',{'schema':'r72-descriptor-metadata-countercases-v1','cases':cases,'count':len(cases),'failures':0,'target_executed':False,'limit':'Reference/count classification, not ROM ABI or callback simulation.'})
  print(json.dumps({'sources':len(data['input_guards']),'public_versions':2,'original_descriptor_extent_proved':False,'PCpairs':5,'platform_UND_expected':218,'memory_UND_expected':180,'metadata_cases':len(cases)}))
 else:
  assert data==read(HERE/'evidence.json') and len(cases)==read(HERE/'validation.json')['count']
  assert set(x.name for x in HERE.iterdir())==set(MEMBERS)
  write('final-audit.json',{'schema':'r72-independent-descriptor-contract-final-v1','sealed':True,'phase':data['phase'],'input_guards':data['input_guards'],'members':[{'path':n,**ident(HERE/n)} for n in MEMBERS],'non_build_files':6,'build_artifacts':0,'metadata_cases':len(cases),'failures':0,'original_data_windows_read':[],'original_extent_or_pointer_ABI_proved':False,'actual_new_implementation_reviewed':False,'expected':data['derived_expected'],'target_ready':False,'stop_rule':'No further package writes after receipt readback.'})
  f=read(HERE/'final-audit.json')
  for m in f['members']:assert ident(HERE/m['path'])=={k:m[k] for k in ['bytes','sha256']}
  assert len(list(HERE.iterdir()))==6
  print(json.dumps({'sealed':True,'receipt':(HERE/'final-audit.json').as_posix(),**ident(HERE/'final-audit.json'),'non_build_files':6}))

if __name__=='__main__':
 assert len(sys.argv)==2 and sys.argv[1] in ['capture','seal'];main(sys.argv[1])
