"""Bind independently reviewed case graphs, finite tables and actual old storage."""
from pathlib import Path
import hashlib,importlib.util,json,sys
ROOT=Path(__file__).resolve().parent;W=ROOT.parents[2];SHA=lambda b:hashlib.sha256(b).hexdigest()
sys.dont_write_bytecode=True

def main():
 triage=ROOT.parent/'triage/triage.json';relationships=ROOT.parent/'triage/relationships.json'
 t=json.loads(triage.read_text());r=json.loads(relationships.read_text());source=Path(t['source']['path']).read_bytes()
 assert SHA(source)==t['source']['sha256']=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
 assert t['passed'] and t['new_union_bytes']==1968 and t['instruction_count']==683
 assert not t['limits']and not t['unresolved_indirect_sites']and not t['old_storage_overlap']
 assert len(t['graphs'])==len(t['top_level_case_roots'])==13 and len(r['tables'])==3
 pins=[]
 def pin(path,expected=None):
  path=Path(path);digest=SHA(path.read_bytes());assert expected is None or digest==expected
  if not any(row['path']==str(path)for row in pins):pins.append(dict(path=str(path),sha256=digest))
  return digest
 pin(triage,'79ace62bb9dc5265d0798c7db28c9eb28220dced60299d2e1275d801a060ba97');pin(relationships,'75e01d8c34adf13b06366544951a249ea6187a92bf0bd95f907c7d0d1355387a');pin(Path(t['inspect_script']['path']),t['inspect_script']['sha256'])
 pin(t['baseline_receipt']['path'],'f9ffe27c3a912b44695c093cf53bb1034db2850d02cb4f5ecea2cafd20f4e912')
 pin(t['baseline_actual_object']['path'],'31c8aaffed8c0cbd0e5655edd8834b0786e5890f0b79d868e909c3881f375dd1')
 pin(t['prior_table_proof']['path'],t['prior_table_proof']['sha256'])
 for key in ['raw_decoder']:
  pin(t[key]['path'],t[key]['sha256'])
 parser=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-native-stage/audit-vector-native.py';pin(parser)
 spec=importlib.util.spec_from_file_location('sealed_ELF_parser',parser);host=importlib.util.module_from_spec(spec);spec.loader.exec_module(host)
 elf=host.ELF(Path(t['baseline_actual_object']['path']));allocations=t['baseline_allocations'];real=[]
 for symbol in elf.symbols:
  if symbol['binding']!=1 or not 0<symbol['index']<len(elf.sections):continue
  section=elf.sections[symbol['index']]['name']
  if section not in allocations:continue
  real.append(dict(name=symbol['name'],originalVA=allocations[section]['originalVA']+symbol['value'],elf_type=symbol['type'],size=symbol['size'],section=section,section_offset=symbol['value']))
 prior_names={s['name']for s in elf.symbols if s['name']and s['index']==0};prior={};prior_roles={}
 evidence=W/'experiments/tsl9-v4160-startup/evidence'
 for path in sorted(evidence.glob('*-plan.json')):
  p=json.loads(path.read_text());used=False
  for name,meta in p.get('expected_undefined_symbols',{}).items():
   if name not in prior_names or not isinstance(meta,dict):continue
   va=meta['originalVA'];assert name not in prior or prior[name]==va;prior[name]=va
   prior_roles.setdefault(name,[]).append(dict(plan_path=str(path),plan_sha256=SHA(path.read_bytes()),metadata={k:meta[k]for k in['originalVA','role','reference_roles']if k in meta}));used=True
  if used:pin(path)
 oldcfg=W/'apk-analysis/tsl9-v4160-direct-closure-2026-10-20/native/cfg-proof.json';pin(oldcfg,'53d3a473bc1b7f02e05b0cc62cc256b2e21850a19031144e416b26a40367935f')
 older=json.loads(oldcfg.read_text())
 for name in prior_names-set(prior):prior[name]=older['prior_undefined_symbol_identity'][name]
 assert set(prior)==prior_names
 cold=W/'apk-analysis/tsl9-v4160-direct-expansion-2026-10-20/native/cfg-proof.json'
 pin(cold,'7426eb0c195c7f855997df6b07348ba4d0e189cfc92c5a7c10bbdbead1d27265')
 oldgraph=next(g for g in json.loads(cold.read_text())['graphs']if g['entry']==0x12b24)
 boundary=next(i for i in oldgraph['instructions']if i['va']==0x12b7a);assert boundary['raw_hex']=='f240'
 view=dict(name='__tsl9v4160_existing_code_12b7a',section='.text.tsl9v4160.direct_expansion_12b7a',originalVA=0x12b7a,offset=0,type='NOTYPE',elf_type=0,size=0,boundary_cfg_module='direct-expansion',boundary_cfg_sha256=SHA(cold.read_bytes()),boundary_root_originalVA=0x12b24,boundary_raw_hex=boundary['raw_hex'],existing_section_bytes=8,existing_section_sha256='a90ad0c41ec1115be04ef06ecfa20ff05dc3492f06406c44f7f7d9f3fde8abed')
 fragments=[]
 for f in t['physical_ranges']:
  a=f['originalVA'];n=f['bytes'];assert SHA(source[a-0x8000:a-0x8000+n])==f['sha256']
  assert all(max(a,o['originalVA'])>=min(a+n,o['originalVA']+o['bytes'])for o in allocations.values())
  fragments.append({k:f[k]for k in['originalVA','end_exclusive','bytes','sha256','instruction_starts','top_level_case_entries','nested_case_entries']})
 instruction_map={i['va']:i for i in t['instructions']};assert len(instruction_map)==683
 for f in fragments:
  assert {at for va in f['instruction_starts']for at in range(va,va+instruction_map[va]['bytes'])}==set(range(f['originalVA'],f['end_exclusive']))
 nested=t['nested_dispatch_proof'];assert nested['table']==0x1a6d4 and nested['finite_index_domain']==[0,7]and len(nested['entries'])==8
 assert nested['consumer_JR_PC']==0x15362 and nested['source_LBU_PC']==0x1534a
 assert all((nested['table']+e['raw_u32'])&0xfffffffe==e['target']for e in nested['entries'])
 result=dict(schema='ID2966-finite-relative-tables-and-case-CFG-v1',passed=True,source=t['source'],model_base=0x8000,evidence_pins=pins,triage_path=str(triage),triage_sha256=SHA(triage.read_bytes()),relationships_path=str(relationships),relationships_sha256=SHA(relationships.read_bytes()),baseline_receipt=t['baseline_receipt']['path'],baseline_receipt_sha256=t['baseline_receipt']['sha256'],baseline_actual_object=t['baseline_actual_object'],existing_allocations=allocations,baseline_real_symbols=real,prior_undefined_symbol_identity=prior,prior_UND_role_evidence=prior_roles,graphs=t['graphs'],instructions=t['instructions'],physical_fragments=fragments,total_captured_code_bytes=1968,tables=r['tables'],existing_code_views=[view],top_level_case_roots=t['top_level_case_roots'],nested_dispatch_proof=nested,unique_calls=t['unique_calls'],unique_outgoing=t['unique_outgoing'],materialized_addresses=t['materialized_addresses'],r2=t['r2'],limits=[],unresolved_indirect_sites=[],overlaps_with_baseline=[],shared_storage_captured_once=True,full_original_function_extent_or_C_ABI_proved=False,network=False,target_executed=False,emulation=False,hardware=False,native_BIN=False)
 (ROOT/'cfg-proof.json').write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps(dict(code=1968,instructions=683,physical_code_fragments=3,top_level_case_roots=13,tables=len(r['tables']),RO=sum(x['bytes']for x in r['tables']),old_code_views=1)))

if __name__=='__main__':main()
