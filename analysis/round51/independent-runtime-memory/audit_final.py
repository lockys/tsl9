"""R51 final read-only guard and one seal; no target or payload inspection."""
import argparse,hashlib,json,pathlib,re,struct
from elf_bridge_reference import parse
HERE=pathlib.Path(__file__).resolve().parent;ROUND=HERE.parent
USER_MANIFEST=pathlib.Path(r'C:\Users\locky\Documents\projects\re-tsl9\export-manifest.json')
PRIOR=ROUND/'prior-product/export-manifest.json'
PRIOR_SHA='a16c71a0e773366535de81cf0058dfff3a8b3d682c29e28b897942d6cc93bfc6'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(65536),b''):h.update(b)
 return h.hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--expected-current-manifest',required=True);a=ap.parse_args();current=sha(USER_MANIFEST)
 assert current==a.expected_current_manifest!=PRIOR_SHA and sha(PRIOR)==PRIOR_SHA
 product=read(USER_MANIFEST);assert product['round']==51 and len(product['files'])==290 and product['source_model_inputs']==209 and product['prior_manifest_sha256']==PRIOR_SHA
 root=pathlib.Path(product['destination']).resolve();assert root==USER_MANIFEST.parent.resolve();product_guards=[]
 for row in product['files']:
  p=(root/row['file']).resolve();assert p.is_relative_to(root) and p.stat().st_size==row['bytes'] and sha(p)==row['sha256'];product_guards.append((p,row['sha256']))
 initial=read(HERE/'initial-static-input-copies.json');assert len(initial)==4;historical={pathlib.Path(r['source']):r for r in initial}
 guards={str(USER_MANIFEST):current,str(PRIOR):PRIOR_SHA,str(pathlib.Path(__file__).resolve()):sha(pathlib.Path(__file__).resolve())};phase=[];proofs=[];artifacts=[]
 names=['static-evidence.json','origin-evidence.json']+[kind+'-'+stage+'-'+mode+'.json' for kind in ('host','native') for stage in ('red','green') for mode in ('c','cpp')]+['platform-bindings.json'];assert len(names)==11
 for name in names:
  p=HERE/name;j=read(p);assert j['guards_unchanged'] and not any(j.get(k,False) for k in ('network','hardware','original_executed','authored_target_executed','emulation','operation_on_device'))
  for raw,digest in j['source_tool_sha256'].items():
   q=pathlib.Path(raw)
   if q==USER_MANIFEST and current!=digest:
    assert digest==PRIOR_SHA and sha(PRIOR)==digest;guards[str(PRIOR)]=digest;phase.append({'receipt':name,'reported_input':raw,'producer_phase_sha256':digest,'exact_original_input':str(PRIOR),'historical284_205_not_relabeled':True})
   elif q in historical and sha(q)!=digest:
    r=historical[q];copy=pathlib.Path(r['copy']);assert sha(copy)==digest==r['sha256'];guards[str(copy)]=digest;guards[str(q)]=sha(q);phase.append({'receipt':name,'reported_input':raw,'exact_initial_metadata_copy':str(copy),'producer_input_sha256':digest,'current_input_sha256':sha(q)})
   else:assert sha(q)==digest,(name,str(q));guards[str(q)]=digest
  if name=='static-evidence.json':
   assert j['pass'] and j['instructions']==40 and j['code_bytes']==148 and len(j['PC_relative_arithmetic'])==6 and len(j['direct_edges'])==2
   assert j['layout']['data_bytes']==136 and j['layout']['bss_bytes']==35016 and j['layout']['stack_gap']==14000 and j['copy_loop']['word_iterations_if_normal_completion']==34 and j['zero_loop']['word_iterations_if_normal_completion']==8754
   assert j['numeric_checks']['C91C_plus52_equals_BSS_end'] and j['numeric_checks']['GP_plus384_word_inside_BSS'] and j['numeric_checks']['low_RAM_4_8_outside_observed_init']
   assert j['initial_product_baseline']['files']==284 and j['initial_product_baseline']['model_inputs']==205 and j['initial_product_baseline']['all_member_sizes_hashes_verified']
   assert not j['initialized_data_or_table_payload_read'] and not j['protected_constant_content_read_or_standalone_digest']
  elif name=='origin-evidence.json':
   assert j['pass'] and j['initial_name_count']==43 and j['corrected_name_count']==42 and j['all43_names_resolved'] and len(j['oracle_sources'])==14 and j['prior_metadata_references_checked']==121
   assert len(j['RAM_point_origin_names'])==34 and len(j['flash_address_only_names'])==3 and j['RAM_point_origins_inside_observed_BSS'] and not j['RAM_extents_or_physical_mapping_proven']
   assert j['bridge_correction']['same_numeric_origin_proven'] and not j['bridge_correction']['complete_structural_identity_or_allocation_proven']
   assert not j['initialized_data_or_table_payload_read'] and not j['protected_constant_content_read_or_standalone_digest']
  elif name.startswith('host-'):
   red=name.startswith('host-red-');assert j['expected_red']==red and j['actual_exit_code']==(1 if red else 0) and j['compile_exit_code']==0 and j['pass']!=red
   assert j['result']['groups']==5 and j['result']['checks']==86 and j['result']['failures']==(51 if red else 0)
   assert j['authored_host_checker_executed'] and j['original_code_treated_as_data_only'] and j['exe_machine']==0x8664 and not j['initialized_data_or_table_payload_read']
   exe=pathlib.Path(j['exe']);assert sha(exe)==j['exe_sha256'] and exe.stat().st_size==j['exe_bytes']
   with exe.open('rb') as f:f.seek(60);off=struct.unpack('<I',f.read(4))[0];f.seek(off);assert f.read(4)==b'PE\0\0' and struct.unpack('<H',f.read(2))[0]==0x8664
   guards[str(exe)]=sha(exe);artifacts.append({'receipt':name,'role':'authored-x64-host-checker','exe':str(exe),'sha256':sha(exe),'bytes':exe.stat().st_size})
  elif name.startswith('native-'):
   red=name.startswith('native-red-');assert j['expected_red']==red and j['actual_exit_code']==(1 if red else 0) and j['pass']!=red and not j['body_mismatches']
   assert len(j['symbol_reference_errors'])==(1 if red else 0) and len(j['bodies'])==2 and sum(b['bytes'] for b in j['bodies'])==470 and all(b['nonrelocated_bytes_match'] for b in j['bodies'])
   assert len(j['PC_pair_proofs'])==2 and len(j['direct_edge_proofs'])==1 and j['unit_relocations']==5 and len(j['exports'])==1 and len(j['undefined'])==2
   assert not j['writable_allocated'] and not j['allocated_nonexec_data_bytes'] and sum(hi-lo for b in j['bodies'] for lo,hi in b['normalization_ranges'])==20
   assert j['historical_oracle_code_bytes_reused']==470 and not j['new_original_code_ranges_read'] and not j['initialized_data_or_table_payload_read']
   if red:assert j['symbol_reference_errors']==[{'site':'0x82e8','kind':'symbol-reference-only','expected':'__tsl9_config_records','actual':'__tsl9_bridge_slots_c790'}]
  else:assert j['pass'] and j['actual_exit_code']==0
  rows=j['records'] if name=='platform-bindings.json' else ([j] if 'object' in j else [])
  for row in rows:
   obj=pathlib.Path(row['object']);assert sha(obj)==row['object_sha256'] and obj.stat().st_size==row['object_bytes'];guards[str(obj)]=sha(obj);artifacts.append({'receipt':name,'mode':row['mode'],'object':str(obj),'sha256':sha(obj),'bytes':obj.stat().st_size})
   if 'old_object' in row:
    q=pathlib.Path(row['old_object']);assert sha(q)==row['old_object_sha256'];guards[str(q)]=sha(q)
   if name=='platform-bindings.json':
    assert len(row['global_definitions_including_hidden'])==56 and row['public_definition_count']==41 and len(row['hidden_definitions'])==15 and len(row['undefined'])==54 and row['relocations']==615 and row['layout_data_UND_count']==42
    assert row['old_named_function_count']==row['current_named_function_count']==244 and row['old_physical_body_count']==row['current_physical_body_count']==229 and len(row['all_old_named_functions_literal_bytes_preserved'])==244
    assert len(row['old_component_comparison'])==21 and sum(x['unchanged'] for x in row['old_component_comparison'])==20 and [x['name'] for x in row['old_component_comparison'] if not x['unchanged']]==['target_bridge_frame']
    assert row['all615_relocations_preserved_except_single_C790_symbol_rename'] and row['reference_correction']['existing_UND_not_allocation'] and not row['writable_allocated'] and len(row['hidden_alias_proofs'])==15
    assert row['old_vector_table']['words']==82 and row['old_vector_table']['relocations']==62 and row['old_vector_table']['data_and_target_map_preserved'] and row['allocated_nonexec_data_bytes']==353 and row['all_old_allocated_nonexec_data_preserved_no_new_data'] and row['IRQ_and_reset_MEPC_old_bodies_preserved']
    old,new=parse(pathlib.Path(row['old_object'])),parse(obj)
    for q in old['symbols'].values():
     if q['section'] and q['type']==2 and q['bytes']:assert all(new['symbols'][q['name']][k]==q[k] for k in ('type','bind','visibility','bytes'))
  proofs.append({'receipt':name,'sha256':sha(p),'pass':j['pass'],'expected_red':j.get('expected_red',False)})
 static=read(HERE/'static-evidence.json');fixture=(HERE/'test_runtime_memory.c').read_text();array=re.search(r'reset_code\[148\]=\{(.*?)\};',fixture,re.S);assert array
 assert bytes(int(v,16) for v in re.findall(r'0x([0-9a-fA-F]{2})',array.group(1))).hex()==static['raw_hex']
 inputs=read(HERE/'input-snapshot-manifest.json');assert len(inputs['host_selected_RED_GREEN'])==6 and len(inputs['native_RED_GREEN'])==6 and len(inputs['auxiliary'])==3 and inputs['no_original_payload_copied']
 platform=read(HERE/'platform-snapshot-manifest.json');assert len(platform['items'])==46 and len(platform['auxiliary'])==1 and not platform['original_bin_copied'] and len(platform['guarded_not_copied'])==1
 for row in inputs['host_selected_RED_GREEN']+inputs['native_RED_GREEN']+inputs['auxiliary']+platform['items']+platform['auxiliary']:
  p,q=pathlib.Path(row['source']),pathlib.Path(row['copy']);assert sha(p)==sha(q)==row['sha256'];guards[str(p)]=guards[str(q)]=row['sha256']
 for row in initial:
  p,q=pathlib.Path(row['source']),pathlib.Path(row['copy']);assert sha(q)==row['sha256'];guards[str(q)]=row['sha256'];guards[str(p)]=sha(p)
 host_objects=read(HERE/'host-object-audit.json');assert len(host_objects)==4
 for row in host_objects:
  host=read(HERE/pathlib.Path(row['receipt']).name);assert row['exe']==host['exe'] and sha(pathlib.Path(row['exe']))==row['exe_sha256']==host['exe_sha256'] and len(row['objects'])==2
  for q in row['objects']:
   p=pathlib.Path(q['path']);assert sha(p)==q['sha256'] and p.stat().st_size==q['bytes'] and q['machine']==0x8664
   with p.open('rb') as f:assert struct.unpack('<H',f.read(2))[0]==0x8664
   guards[str(p)]=q['sha256']
 freeze=read(HERE/'parent-native-freeze-unit.json');assert freeze['frozen'] and freeze['native_bodies']==2 and freeze['native_original_bytes']==470 and freeze['native_relocations']==5
 for row in freeze['objects']:
  p=pathlib.Path(row['object']);assert sha(p)==row['sha256'] and p.stat().st_size==row['bytes']==1968;guards[str(p)]=row['sha256'];e=parse(p);assert len(e['relocs'])==5 and set(e['undefined'])=={'__tsl9_config_records','__tsl9_ble_state'} and not e['writable']
 parent_tools=[]
 for mode in ('c','cpp'):
  producer=read(HERE/'platform-input'/('stage-image-platform-native-'+mode+'.json'))
  for role in ('compiler','linker'):
   p=pathlib.Path(producer[role]);assert sha(p)==producer[role+'_sha256'];guards[str(p)]=sha(p);parent_tools.append({'mode':mode,'role':role,'path':str(p),'sha256':sha(p)})
  component=next(x for x in producer['components'] if pathlib.Path(x['object']).name.startswith('target_bridge_frame-'));own=read(HERE/('native-green-'+mode+'.json'));assert component['object_sha256']==own['object_sha256'] and component['object_bytes']==own['object_bytes']
 status=read(HERE/'execution-status.json');assert status['all_expected_exits'] and status['host_checker_only_executed'] and not status['target_executed']
 assert [r['actual_exit'] for r in status['runs']]==[1,1,0,0,1,1,0,0,0]
 for run in status['runs']:assert read(HERE/run['receipt'])['actual_exit_code']==run['actual_exit']
 owned=[]
 for p in sorted(HERE.rglob('*')):
  rel=p.relative_to(HERE)
  if p.is_file() and not any(x.startswith('build-') or x=='__pycache__' for x in rel.parts) and rel.as_posix()!='final-audit.json':owned.append({'path':rel.as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)})
 assert all(sha(pathlib.Path(p))==h for p,h in guards.items()) and all(sha(HERE/p['receipt'])==p['sha256'] for p in proofs) and all(sha(p)==h for p,h in product_guards)
 assert all((HERE/r['path']).stat().st_size==r['bytes'] and sha(HERE/r['path'])==r['sha256'] for r in owned)
 objects=[{'object':p,'sha256':h,'bytes':pathlib.Path(p).stat().st_size} for p,h in sorted(guards.items()) if pathlib.Path(p).suffix in ('.o','.obj')]
 print(json.dumps({'schema':'R51-independent-Runtime-memory-final-seal','pass':True,'phase':'sealed-after-parent-R51-product-copy-before-analysis-copy','proof_receipts':proofs,'proof_receipt_count':len(proofs),'validated_selected_artifacts':artifacts,'validated_parent_native_tools':parent_tools,'parent_new_bridge_raw_matches_independent_object':True,'all_guarded_objects':objects,'all_guarded_object_count':len(objects),'owned_non_generated_files':owned,'owned_file_count_excluding_this_receipt':len(owned),'guarded_inputs_artifacts':guards,'native_input_phase_bindings':phase,'guards_unchanged':True,'actual_checker_exits':[1,1,0,0,1,1,0,0,0],'native_copies':{'host_selected_RED_GREEN':6,'native_RED_GREEN':6,'auxiliary':3,'platform':46,'platform_auxiliary':1,'initial_metadata':4},'product_manifest':{'original_R50_and_prior_backup_sha256':PRIOR_SHA,'actual_current_sha256':current,'initial284_205_attestation_preserved':True,'actual_manifest_member_sizes_hashes_verified':True,'actual_manifest_members':290,'actual_source_model_inputs':209,'actual_manifest_members_digest':hashlib.sha256(json.dumps(product['files'],sort_keys=True,separators=(',',':')).encode()).hexdigest(),'current_product_runtime_verified_by_this_worker':False,'product_written_by_this_worker':False},'scope':{'new_original_code_instructions':40,'new_original_code_bytes':148,'new_original_code_range':['0x183fe','0x18492'],'Runtime_copy_bytes':136,'Runtime_BSS_bytes':35016,'copy_words_if_normal_completion':34,'zero_words_if_normal_completion':8754,'numeric_stack_gap_not_physical_capacity':14000,'initial_data_layout_names':43,'corrected_data_layout_names':42,'historical_oracle_files':14,'historical_PC_pair_metadata_refs':121,'all_RAM_name_origins_inside_BSS_points_not_extent_proof':True,'C91C52_exact_BSS_end_and_GP384_inside':True,'low_RAM_callback_slots4_8_not_initialized_by_this_reset':True,'host_fixture_groups_each':5,'host_fixture_checks_each':86,'host_RED_failures_each':51,'host_GREEN_failures':0,'authored_x64_host_checker_only_executed':True,'host_executables':4,'host_COFF_objects':8,'historical_bridge_code_bytes_reused':470,'one_C790_symbol_reference_changed_no_new_allocation':True,'old_and_current_FUNC_names':244,'old_and_current_physical_bodies':229,'old_raw_SHA_unchanged_per_language':20,'hidden_aliases_preserved':15,'vector_words':82,'vector_targets':62,'readonly_native_bytes_preserved':353,'all615_relocations_preserved_except_single_numeric-equivalent_C790_name':True,'BOOT_semantics_independently_reviewed':False,'whole_input_streaming_identity_digests_only_no_payload_extraction':True,'initialized_data_table_or_opaque_content_inspected':False,'physical_RAM_ROM_IRQ_OTA_abi_or_device_success_proven':False},'original_executed':False,'authored_target_executed':False,'emulation':False,'network':False,'hardware':False,'operation_on_device':False,'final_linked_firmware':False,'native_bin':False,'physical_abi_verified':False},separators=(',',':')))
if __name__=='__main__':main()

