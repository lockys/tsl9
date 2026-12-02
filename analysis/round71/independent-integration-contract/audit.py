"""R71 integration planning from retained source/receipt metadata only."""
from pathlib import Path
import copy
import hashlib
import json
import re
import sys

HERE=Path(__file__).resolve().parent;R=HERE.parent;W=R.parent
D=Path('C:/Users/locky/Documents/projects/re-tsl9')
M=W/'seventieth-round/model-root/experiments/tsl9-contract-model'
OLD=D/'analysis/round70'
MEMBERS=['README.md','contract.json','audit.py','evidence.json','validation.json']
FILES=[R/'callback-aeec-code.json',R/'SCOPE.md',M/'src/target_feature_init.c',M/'src/target_feature_init.h',M/'verify-target-feature-init-native.ps1',M/'verify-image-platform-native.ps1',M/'verify-image-layout-relocatable.ps1',M/'verify-image-memory-relocatable.ps1',M/'layout/known-runtime-layout.json',M/'layout/known-runtime-layout.ld',M/'layout/runtime-memory.json',M/'layout/runtime-memory.ld',OLD/'destination-image-platform-native-c.json',OLD/'destination-image-platform-native-cpp.json',OLD/'destination-image-layout-relocatable-c.json',OLD/'destination-image-layout-relocatable-cpp.json',OLD/'destination-image-memory-relocatable-c.json',OLD/'destination-image-memory-relocatable-cpp.json',OLD/'current-init-frontier.json',D/'export-manifest.json']

def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def ident(p):
 assert p.suffix.lower()!='.bin'
 b=p.read_bytes();return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def write(name,obj):(HERE/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def planned_valid(c):
 return c['feature_unit']=={'physical_bodies':28,'code_bytes':790,'original_instructions':255,'undefined':16,'relocations':59,'public':2,'hidden_aliases':3} and c['platform']=={'physical_bodies':285,'FUNC_names':329,'public':71,'hidden_aliases':44,'undefined':217,'relocations':1830,'readonly_bytes':1441} and c['memory_layer']=={'storage_bindings':37,'undefined':180,'relocations':1830,'readonly_bytes':1577,'initializer_bytes':136,'ram_NOBITS_bytes':35152,'data_destination_bytes':136,'bss_zero_bytes':35016}

def collect():
 contract=read(HERE/'contract.json');cap=read(R/'callback-aeec-code.json')
 assert ident(D/'export-manifest.json')['sha256']==contract['baseline']['manifest_sha256']
 manifest=read(D/'export-manifest.json');assert manifest['round']==70 and len(manifest['files'])==397 and manifest['source_model_inputs']==264
 assert cap['passed'] and (cap['start'],cap['end_exclusive'],cap['bytes'],cap['instructions'])==(0xAEEC,0xAF18,44,14)
 rows=cap['rows'];assert len(rows)==14 and sum(r['size'] for r in rows)==44
 assert rows[0]['addr']==0xAEEC and rows[-1]['addr']+rows[-1]['size']==0xAF18 and rows[-1]['opcode']=='ret'
 assert all(a['addr']+a['size']==b['addr'] for a,b in zip(rows,rows[1:]))
 assert all(r['type'] not in ['call','ucall'] for r in rows)
 assert all('auipc' not in r['opcode'] and 'sp,' not in r['opcode'] for r in rows)
 assert cap['fresh_decoder']['canonical_bytes_opcodes_all_equal'] and not cap['target_executed']
 oldc=M/'src/target_feature_init.c';oldh=M/'src/target_feature_init.h'
 for p,g in zip([oldc,oldh],contract['prefix_guards']):assert ident(p)=={k:g[k] for k in ['bytes','sha256']}
 text=oldc.read_text(encoding='utf-8-sig');old_instructions=re.findall(r'# original 0x([0-9a-f]+)',text)
 assert len(old_instructions)==241 and len(set(old_instructions))==241
 assert 'extern void tsl9_runtime_unported_aeec(void);' in text and '# original 0xaf44' in text
 summaries=[]
 for lang in ['c','cpp']:
  p=read(OLD/f'destination-image-platform-native-{lang}.json');l=read(OLD/f'destination-image-layout-relocatable-{lang}.json');m=read(OLD/f'destination-image-memory-relocatable-{lang}.json')
  assert p['passed'] and l['passed'] and m['passed']
  assert len(p['feature_init_bodies'])==27 and sum(b['expected_bytes'] for b in p['feature_init_bodies'])==746
  calls=[q for b in p['feature_init_bodies'] for q in b['symbolic_jumps']]
  pairs=[q for b in p['feature_init_bodies'] for q in b['pc_relative_pairs']]
  assert len(calls)==27 and len(pairs)==16 and len(calls)+2*len(pairs)==59
  assert p['feature_init_symbolic_jumps']==27 and p['feature_init_pc_relative_pairs']==16
  target=[q for q in pairs if q['symbol']=='tsl9_runtime_unported_aeec'];assert len(target)==1
  q=target[0];assert q['original_target']==0xAEEC
  if 'HI_records' in q:assert q['HI_records'][0]['type']==23 and q['LO_records'][0]['type']==24 and q['HI_records'][0]['addend']==0
  else:assert q['hi_type']==23 and q['lo_type']==24 and q['addend']==0
  assert q['hi_offset']==44 and q['lo_offset']==48 # AF18-relative, not absolute AF44/AF48
  assert len(p['undefined_symbols'])==218 and 'tsl9_runtime_unported_aeec' in p['undefined_symbols']
  assert (l['code_physical'],l['function_names'],l['public_exports'],l['hidden_aliases'],l['undefined'],l['relocations'],l['readonly_bytes'],l['output_allocated_sections'])==(284,328,70,44,218,1830,1441,287)
  assert (m['aliases_bound'],m['undefined'],m['readonly_bytes'],m['ram_nobits_bytes'],m['relocations'])==(37,181,1577,35152,1830)
  assert 'tsl9_runtime_unported_aeec' in m['undefined_symbols'] and not m['native_bin']
  summaries.append({'language':lang,'platform_object_sha_from_receipt':p['object_sha256'],'layout_object_sha_from_receipt':l['object_sha256'],'memory_object_sha_from_receipt':m['object_sha256'],'existing_aeec_pair':q,'new_artifact_bytes_not_predicted':True})
 front=read(OLD/'current-init-frontier.json');assert (front['known_direct_reachable_bodies'],front['known_direct_transfer_sites'],front['address_UND_symbols'],front['address_UND_sites'])==(120,159,8,10)
 aeec=[s for s in front['symbols'] if s['symbol']=='tsl9_runtime_unported_aeec'];assert len(aeec)==1 and aeec[0]['sites']==[{'pc':0xAF44,'type':23,'addend':0,'owner':0xAF18}]
 known=read(M/'layout/known-runtime-layout.json');assert known['code_entries']==284 and len(known['groups'])==287
 memory=read(M/'layout/runtime-memory.json');assert len(memory['aliases'])==37 and not memory['ready_to_flash']
 assert planned_valid(contract['expected'])
 cases=[{'case':'contract-complete-positive','accepted':True}]
 edits=[('new-body-does-not-add-relocs','platform','relocations',1832),('do-not-double-resolve-UND','platform','undefined',216),('do-not-add-hidden-alias','platform','hidden_aliases',45),('do-not-add-RAM','memory_layer','ram_NOBITS_bytes',35156),('do-not-resolve-ROM-provider','memory_layer','undefined',179),('do-not-add-initializer','memory_layer','initializer_bytes',140),('unit-code-scope-exact','feature_unit','code_bytes',792)]
 for name,group,key,value in edits:
  c=copy.deepcopy(contract['expected']);c[group][key]=value;assert not planned_valid(c)
  cases.append({'case':name,'accepted':False})
 guards=[{'path':p.as_posix(),**ident(p)} for p in FILES]
 return {'schema':'r71-integration-contract-evidence-v1','phase':'R71 integration planning from R70 retained metadata; no new implementation review','baseline_manifest_claim':contract['baseline'],'input_guards':guards,'prefix_guards':contract['prefix_guards'],'old_instruction_count_from_reconstructed_source':241,'capture_identity':ident(R/'callback-aeec-code.json'),'capture_scope':{'start':0xAEEC,'end_exclusive':0xAF18,'bytes':44,'instructions':14,'independent_original_raw_or_fresh_read':False},'baseline_receipt_summaries':summaries,'existing_address_frontier_site':aeec[0],'derived_expected':contract['expected'],'no_function_execution_or_target_compilation':True,'no_original_BIN_canonical_data_read':True,'no_initializer_or_ROM_content_read':True,'actual_R71_implementation_verified':False,'observed_preview_limit':'Initial count preview expected original_instructions in compact body entries and exited KeyError after prefix/caller summaries; corrected count uses reconstructed-source instruction-site comments, never a new firmware producer.'},cases

def main(mode):
 assert not (HERE/'final-audit.json').exists(),'sealed: stop'
 data,cases=collect()
 data['checker_count_schema_note']='First capture stopped because compact top-level transfer/pair counts are integers, not lists. Corrected by independently flattening per-body retained arrays and requiring agreement with those integer counts; no target producer was run.'
 if mode=='capture':
  write('evidence.json',data);write('validation.json',{'schema':'r71-planned-count-metadata-cases-v1','cases':cases,'count':len(cases),'failures':0,'target_or_original_code_executed':False,'limit':'Synthetic count/contract mutation only, not callback simulation or new implementation tests.'})
  print(json.dumps({'input_guards':len(data['input_guards']),'baseline_languages':2,'metadata_cases':len(cases),'expected_platform_UND':217,'expected_memory_UND':180,'actual_new_source_reviewed':False}))
 else:
  assert data==read(HERE/'evidence.json') and len(cases)==read(HERE/'validation.json')['count']
  assert set(p.name for p in HERE.iterdir())==set(MEMBERS)
  write('final-audit.json',{'schema':'r71-independent-integration-contract-final-v1','sealed':True,'phase':data['phase'],'baseline':data['baseline_manifest_claim'],'input_guards':data['input_guards'],'members':[{'path':n,**ident(HERE/n)} for n in MEMBERS],'non_build_files':6,'build_artifacts':0,'metadata_cases':len(cases),'failures':0,'actual_R71_implementation_verified':False,'target_ready':False,'verdict':'Expected integration deltas and prefix/provenance obligations established; actual new implementation requires a separate review.','stop_rule':'Stop all package writes after receipt readback.'})
  f=read(HERE/'final-audit.json')
  for m in f['members']:assert ident(HERE/m['path'])=={k:m[k] for k in ['bytes','sha256']}
  assert len(list(HERE.iterdir()))==6
  print(json.dumps({'sealed':True,'receipt':(HERE/'final-audit.json').as_posix(),**ident(HERE/'final-audit.json'),'non_build_files':6}))

if __name__=='__main__':
 assert len(sys.argv)==2 and sys.argv[1] in ['capture','seal']
 main(sys.argv[1])
