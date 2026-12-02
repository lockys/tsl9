"""Final R50 read-only seal: genuine sources, byte proofs, objects and actual product phase."""
import argparse,hashlib,json,pathlib
from elf_bridge_selector import parse
HERE=pathlib.Path(__file__).resolve().parent;ROUND=HERE.parent
USER_MANIFEST=pathlib.Path(r'C:\Users\locky\Documents\projects\re-tsl9\export-manifest.json')
PRIOR=ROUND/'prior-product/export-manifest.json'
PRIOR_SHA='c34eecf0c4d7b7191b4a09e357e5f7f99a4f9267c72f2ab398098a4b96e817be'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(65536),b''):h.update(b)
 return h.hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--expected-current-manifest',required=True);a=ap.parse_args()
 current=sha(USER_MANIFEST);assert current==a.expected_current_manifest!=PRIOR_SHA and sha(PRIOR)==PRIOR_SHA
 product=read(USER_MANIFEST);assert product['round']==50 and len(product['files'])==284 and product['source_model_inputs']==205 and product['prior_manifest_sha256']==PRIOR_SHA
 root=pathlib.Path(product['destination']).resolve();assert root==USER_MANIFEST.parent.resolve();product_guards=[]
 for row in product['files']:
  p=(root/row['file']).resolve();assert p.is_relative_to(root) and p.stat().st_size==row['bytes'] and sha(p)==row['sha256'];product_guards.append((p,row['sha256']))
 guards={str(USER_MANIFEST):current,str(PRIOR):PRIOR_SHA,str(pathlib.Path(__file__).resolve()):sha(pathlib.Path(__file__).resolve())};bindings=[];proofs=[];artifacts=[]
 names=['static-evidence.json','peer-byte-evidence.json','native-red-c.json','native-red-cpp.json','native-green-c.json','native-green-cpp.json','platform-bindings.json']
 for name in names:
  p=HERE/name;j=read(p);assert j['guards_unchanged'] and not any(j.get(k,False) for k in ('network','hardware','original_executed','authored_target_executed','emulation','operation_on_device'))
  for raw,digest in j['source_tool_sha256'].items():
   q=pathlib.Path(raw)
   if q==USER_MANIFEST and current!=digest:
    assert digest==PRIOR_SHA and sha(PRIOR)==digest;guards[str(PRIOR)]=digest;bindings.append({'receipt':name,'reported_input':raw,'producer_phase_sha256':digest,'exact_original_input':str(PRIOR),'historical279_202_not_relabeled':True})
   elif q==ROUND/'plan.md' and sha(q)!=digest:
    old=HERE/'initial-plan.md';parent_old=ROUND/'historical-producer/plan-initial.md';assert sha(old)==sha(parent_old)==digest
    guards[str(old)]=guards[str(parent_old)]=digest;guards[str(q)]=sha(q)
    bindings.append({'receipt':name,'reported_input':raw,'producer_input_sha256':digest,'exact_original_input':str(old),'parent_historical_preimage':str(parent_old),'current_input_sha256':sha(q),'reason':'initial preview-gap inference corrected before native freeze; original producer preserved'})
   else:assert sha(q)==digest,(name,str(q));guards[str(q)]=digest
  if name=='static-evidence.json':
   assert j['pass'] and j['instructions']==69 and j['body_bytes']==190 and len(j['PC_pairs'])==len(j['direct_edges'])==len(j['ROM_pointer_reads'])==1
   assert j['native_normalization_bytes']==12 and j['native_literal_bytes_required']==178 and j['terminal_suffix']['included']
   assert j['initial_product_baseline']['files']==279 and j['initial_product_baseline']['model_inputs']==202 and j['initial_product_baseline']['all_member_sizes_hashes_verified']
   assert j['selection']['s4_assignment_precedes_length_guard'] and j['selection']['post_copy_input_length_reread'] and j['selection']['post_copy_handle_reread'] and j['selection']['post_copy_length_not_rechecked_against8']
  elif name=='peer-byte-evidence.json':
   assert j['pass'] and j['instructions']==96 and j['body_bytes']==280 and len(j['PC_pairs'])==1 and not j['direct_edges']
   assert j['canonical_complete_direct_file_verified'] and j['canonical_records']==96 and j['canonical_byte_opcode_width_matches'] and not j['canonical_gap_observed'] and not j['canonical_modified'] and j['prior_preview_gap_inference_rejected']
   assert not j['peer_semantics_independently_reviewed'] and j['native_normalization_bytes']==8 and j['native_literal_bytes_required']==272
  elif name.startswith('native-red-'):
   assert not j['pass'] and j['expected_red'] and j['actual_exit_code']==1 and len(j['body_mismatches'])==2 and all(b['bytes']==2 for b in j['bodies'])
  elif name.startswith('native-green-'):
   assert j['pass'] and j['actual_exit_code']==0 and not j['body_mismatches'] and len(j['bodies'])==2 and sum(b['bytes'] for b in j['bodies'])==470
   assert sum(b['bytes'] for b in j['bodies'] if b['deep_semantic_scope'])==190 and sum(b['bytes'] for b in j['bodies'] if b['peer_byte_binding_only'])==280
   assert len(j['PC_pair_proofs'])==2 and len(j['direct_edge_proofs'])==1 and j['unit_relocations']==5 and len(j['exports'])==1 and len(j['undefined'])==2
   assert not j['writable_allocated'] and not j['allocated_nonexec_data_bytes'] and sum(hi-lo for b in j['bodies'] for lo,hi in b['normalization_ranges'])==20
  else:assert j['pass'] and j['actual_exit_code']==0
  rows=j['records'] if name=='platform-bindings.json' else ([j] if 'object' in j else [])
  for row in rows:
   obj=pathlib.Path(row['object']);assert sha(obj)==row['object_sha256'] and obj.stat().st_size==row['object_bytes'];guards[str(obj)]=sha(obj);artifacts.append({'receipt':name,'mode':row['mode'],'object':str(obj),'sha256':sha(obj),'bytes':obj.stat().st_size,'compiled_by_this_worker':name.startswith('native-')})
   if 'old_object' in row:
    oldobj=pathlib.Path(row['old_object']);assert sha(oldobj)==row['old_object_sha256'];guards[str(oldobj)]=sha(oldobj);old,new=parse(oldobj),parse(obj)
    for s in old['symbols'].values():
     if s['section'] and s['type']==2 and s['bytes']:assert all(new['symbols'][s['name']][k]==s[k] for k in ('type','bind','visibility','bytes'))
   if name=='platform-bindings.json':
    assert len(row['global_definitions_including_hidden'])==56 and row['public_definition_count']==41 and len(row['hidden_definitions'])==15 and len(row['undefined'])==55 and row['relocations']==615
    assert row['old_named_function_count']==242 and row['old_physical_body_count']==227 and row['current_named_function_count']==244 and row['current_physical_body_count']==229 and len(row['old_named_functions_literal_bytes_preserved'])==242
    assert len(row['old_component_comparison'])==20 and all(x['unchanged'] for x in row['old_component_comparison']) and len(row['hidden_alias_proofs'])==15
    assert row['one_new_data_dependency_explicit_UND'] and row['existing_BLE_state_symbol_reused'] and row['allocated_nonexec_data_bytes']==353 and row['all_old_allocated_nonexec_data_preserved_no_new_data']
    assert row['old_vector_table']['words']==82 and row['old_vector_table']['relocations']==62 and row['old_vector_table']['data_and_target_map_preserved']
    assert row['existing_caller_bindings']==[{'caller':'tsl9_entry_can_consume_12a68','offset':88,'type':17,'target':'tsl9_runtime_unported_82c8','now_defined':True}]
  proofs.append({'receipt':name,'sha256':sha(p),'pass':j['pass'],'expected_red':j.get('expected_red',False)})
 copies=read(HERE/'snapshot-unit.json');assert len(copies['copies'])==6 and len(copies['auxiliary'])==1
 snap=read(HERE/'platform-snapshot-manifest.json');assert len(snap['items'])==46 and len(snap['auxiliary'])==1 and not snap['original_bin_copied'] and len(snap['guarded_not_copied'])==1
 for row in copies['copies']+copies['auxiliary']+snap['items']+snap['auxiliary']:
  p,q=pathlib.Path(row['source']),pathlib.Path(row['copy']);assert sha(p)==sha(q)==row['sha256'];guards[str(p)]=guards[str(q)]=row['sha256']
 initial=read(HERE/'initial-static-input-copies.json');assert len(initial)==2
 for row in initial:
  p,q=pathlib.Path(row['source']),pathlib.Path(row['copy']);assert sha(q)==row['sha256'];guards[str(q)]=row['sha256']
  if sha(p)!=row['sha256']:assert p==ROUND/'plan.md' and sha(ROUND/'historical-producer/plan-initial.md')==row['sha256'];guards[str(p)]=sha(p)
  else:guards[str(p)]=row['sha256']
 parent_tools=[]
 for mode in ('c','cpp'):
  p=HERE/'platform-input'/('stage-image-platform-native-'+mode+'.json');producer=read(p)
  for role in ('compiler','linker'):
   q=pathlib.Path(producer[role]);assert sha(q)==producer[role+'_sha256'];guards[str(q)]=sha(q);parent_tools.append({'producer':str(p),'role':role,'path':str(q),'sha256':sha(q)})
  component=next(x for x in producer['components'] if pathlib.Path(x['object']).name.startswith('target_bridge_frame-'));own=read(HERE/('native-green-'+mode+'.json'));assert component['object_sha256']==own['object_sha256'] and component['object_bytes']==own['object_bytes']
 status=read(HERE/'execution-status.json');integration=read(HERE/'integration-execution-status.json')
 assert status['compiler_only'] and not status['target_executed'] and status['all_expected_exits'] and [r['actual_exit'] for r in status['runs']]==[1,1,0,0]
 assert integration['all_expected_exits'] and integration['parent_native_artifacts_independently_parsed'] and integration['checker_did_not_compile_or_execute_target'] and [r['actual_exit'] for r in integration['runs']]==[0]
 for group in (status,integration):
  for run in group['runs']:assert read(HERE/run['receipt'])['actual_exit_code']==run['actual_exit']
 owned=[]
 for p in sorted(HERE.rglob('*')):
  rel=p.relative_to(HERE)
  if p.is_file() and not any(x.startswith('build-') or x=='__pycache__' for x in rel.parts) and rel.as_posix()!='final-audit.json':owned.append({'path':rel.as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)})
 assert all(sha(pathlib.Path(p))==h for p,h in guards.items()) and all(sha(HERE/p['receipt'])==p['sha256'] for p in proofs) and all(sha(p)==h for p,h in product_guards)
 assert all((HERE/r['path']).stat().st_size==r['bytes'] and sha(HERE/r['path'])==r['sha256'] for r in owned)
 objects=[{'object':p,'sha256':h,'bytes':pathlib.Path(p).stat().st_size} for p,h in sorted(guards.items()) if pathlib.Path(p).suffix=='.o']
 print(json.dumps({'schema':'R50-independent-bridge-selector-final-seal','pass':True,'phase':'sealed-after-parent-R50-product-copy-before-analysis-copy','proof_receipts':proofs,'proof_receipt_count':len(proofs),'validated_selected_artifacts':artifacts,'validated_parent_native_tools':parent_tools,'parent_new_raw_component_matches_independent_object':True,'all_guarded_objects':objects,'all_guarded_object_count':len(objects),'owned_non_generated_files':owned,'owned_file_count_excluding_this_receipt':len(owned),'guarded_inputs_artifacts':guards,'native_input_phase_bindings':bindings,'guards_unchanged':True,'unit_verifier_actual_exits':[1,1,0,0],'integration_verifier_actual_exits':[0],'native_copies':{'unit_RED_GREEN':6,'unit_auxiliary':1,'platform':46,'platform_auxiliary':1,'initial_static_inputs':2},'product_manifest':{'original_R49_and_prior_backup_sha256':PRIOR_SHA,'actual_current_sha256':current,'initial279_202_attestation_preserved':True,'actual_manifest_member_sizes_hashes_verified':True,'actual_manifest_members':284,'actual_source_model_inputs':205,'actual_manifest_members_digest':hashlib.sha256(json.dumps(product['files'],sort_keys=True,separators=(',',':')).encode()).hexdigest(),'current_product_runtime_verified_by_this_worker':False,'product_written_by_this_worker':False},'scope':{'deep_instructions':69,'deep_bytes':190,'peer_byte_only_instructions':96,'peer_byte_only_bytes':280,'whole_unit_reproduced_bytes':470,'PC_pairs':2,'direct_edges':1,'deep_ROM_pointer_reads':1,'canonical_direct_file_complete_both_functions':True,'prior_preview_gap_inference_rejected':True,'canonical_modified':False,'post_RET_suffix_retained':True,'s4_assignment_before_length_guard_and_raw_return':True,'post_copy_length_and_handle_fresh_reads_retained':True,'old_R49_physical_bodies_preserved':227,'old_R49_FUNC_names_preserved':242,'current_physical_bodies':229,'current_FUNC_names':244,'old_raw_SHA_unchanged_per_language':20,'hidden_aliases_preserved':15,'vector_words':82,'vector_targets':62,'readonly_bytes_preserved':353,'one_new_RAM_external_no_allocation':True,'existing_BLE_state_symbol_reused':True,'peer_queue_semantics_independently_reviewed':False,'protected_constant_content_read_or_standalone_hash':False,'physical_ROM_effect_or_hardware_success_proven':False},'original_executed':False,'authored_target_executed':False,'emulation':False,'network':False,'hardware':False,'operation_on_device':False,'final_linked_image':False,'native_bin':False,'physical_abi_verified':False},separators=(',',':')))
if __name__=='__main__':main()

