"""Read-only R45 seal audit: original evidence, frozen inputs, artifacts and phase."""
import argparse,hashlib,json,pathlib
HERE=pathlib.Path(__file__).resolve().parent;ROUND=HERE.parent
USER_MANIFEST=pathlib.Path(r'C:\Users\locky\Documents\projects\re-tsl9\export-manifest.json')
PRIOR_MANIFEST=ROUND/'prior-product/export-manifest.json'
ORIGINAL_MANIFEST='95cc39f82c30288d2a05115b316fa60fa26df53a9c581df6b3b85ac78b082f7f'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--expected-current-manifest',required=True);a=ap.parse_args();current=sha(USER_MANIFEST)
 assert current==a.expected_current_manifest and current!=ORIGINAL_MANIFEST,'Seal is required after actual R45 product copy'
 assert sha(PRIOR_MANIFEST)==ORIGINAL_MANIFEST
 product=read(USER_MANIFEST);assert product['round']==45 and len(product['files'])==259 and product['source_model_inputs']==190 and product['prior_manifest_sha256']==ORIGINAL_MANIFEST
 product_root=pathlib.Path(product['destination']).resolve();assert product_root==USER_MANIFEST.parent.resolve();product_guards=[]
 for row in product['files']:
  p=(product_root/row['file']).resolve();assert p.is_relative_to(product_root) and p.stat().st_size==row['bytes'] and sha(p)==row['sha256'],row['file'];product_guards.append((p,row['sha256']))
 product_member_digest=hashlib.sha256(json.dumps(product['files'],sort_keys=True,separators=(',',':')).encode()).hexdigest()
 names=['static-evidence.json','red-c.json','red-cpp.json','green-c.json','green-cpp.json']
 names += ['alias-'+stage+'-'+unit+'-'+mode+'.json' for stage in ('red','green') for unit in ('sgpio','tx') for mode in ('c','cpp')]
 names+=['platform-bindings.json'];assert len(names)==14
 guards={str(USER_MANIFEST):current,str(PRIOR_MANIFEST):ORIGINAL_MANIFEST,str(pathlib.Path(__file__).resolve()):sha(pathlib.Path(__file__).resolve())};proofs=[];artifacts=[];bindings=[]
 for name in names:
  p=HERE/name;j=read(p);assert j['guards_unchanged'] and not any(j.get(k,False) for k in ('network','hardware','original_executed','authored_target_executed','emulation','CAN_SPI_operation'))
  for raw,digest in j['source_tool_sha256'].items():
   q=pathlib.Path(raw)
   if q==USER_MANIFEST and current!=digest:
    assert digest==ORIGINAL_MANIFEST and sha(PRIOR_MANIFEST)==digest;bindings.append({'receipt':name,'reported_input':raw,'native_producer_phase_sha256':digest,'exact_original_input':str(PRIOR_MANIFEST),'not_substituted_with_current_product':True});guards[str(PRIOR_MANIFEST)]=digest
   else:assert sha(q)==digest,(name,str(q));guards[str(q)]=digest
  if name=='static-evidence.json':
   assert j['pass'] and j['instructions']==161 and j['body_bytes']==436 and len(j['PC_pairs'])==2 and len(j['direct_edges'])==4 and len(j['ROM_calls'])==2
   assert j['address_relationships']['second_to_status_delta']==216 and not j['address_relationships']['operand_bytes_or_actual_fill_effect_proven']
   assert j['controller']['maximum_loop_plus_final_reads_each']==65537 and not j['controller']['physical_success_proven'] and not j['descriptor']['helper_return_tested_by_caller']
  elif name.startswith('alias-'):
   named,physical,relocs,size=(8,7,10,30) if j['unit']=='target_scheduler_gpio' else (17,17,37,168)
   assert j['parent_artifact_independently_parsed'] and not j['native_compilation_performed_by_this_checker'] and len(j['all_old_named_bodies_preserved'])==named and j['old_physical_body_count']==physical and j['all_old_relocations_preserved'] and j['relocations']==relocs
   assert not j['old_shared_function_semantics_newly_reviewed']
   if name.startswith('alias-red-'):assert not j['pass'] and j['expected_red'] and len(j['only_failures'])==1 and not j['aliases']
   else:assert j['pass'] and len(j['aliases'])==1 and j['aliases'][0]['bytes']==size and j['aliases'][0]['strong_GLOBAL_HIDDEN'] and j['aliases'][0]['same_section_value_size_body'] and not j['aliases'][0]['new_physical_body']
  elif name.startswith('red-'):assert not j['pass'] and j['expected_red'] and len(j['body_mismatches'])==2 and all(b['bytes']==2 for b in j['bodies'])
  elif name.startswith('green-'):
   assert j['pass'] and sum(b['bytes'] for b in j['bodies'])==436 and len(j['PC_pair_proofs'])==2 and len(j['direct_edge_proofs'])==4 and j['unit_relocations']==23 and len(j['undefined'])==5 and len(j['exports'])==2
   assert not j['writable_allocated'] and not j['allocated_nonexec_data_bytes'] and sum(hi-lo for b in j['bodies'] for lo,hi in b['normalization_ranges'])==32
  else:assert j['pass']
  rows=j['records'] if name=='platform-bindings.json' else ([j] if 'object' in j else [])
  for row in rows:
   obj=pathlib.Path(row['object']);assert sha(obj)==row['object_sha256'] and obj.stat().st_size==row['object_bytes'];guards[str(obj)]=sha(obj);artifacts.append({'receipt':name,'mode':row['mode'],'role':'current-emitted-object','compiled_by_this_worker':name.startswith(('red-','green-')),'object':str(obj),'sha256':sha(obj),'bytes':obj.stat().st_size})
   if 'old_object' in row:
    q=pathlib.Path(row['old_object']);assert sha(q)==row['old_object_sha256'];guards[str(q)]=sha(q)
   if name=='platform-bindings.json':
    assert len(row['global_definitions_including_hidden'])==41 and row['public_definition_count']==34 and len(row['hidden_definitions'])==7 and len(row['undefined'])==36 and row['relocations']==427
    assert row['old_physical_body_count']==163 and row['old_named_function_count']==168 and row['current_physical_body_count']==170 and row['current_named_function_count']==177 and len(row['old_named_functions_literal_bytes_preserved'])==168
    assert len(row['old_component_comparison'])==15 and sum(x['unchanged'] for x in row['old_component_comparison'])==13 and len(row['hidden_alias_proofs'])==7
    assert len(row['existing_caller_bindings'])==2 and all(x['now_defined'] for x in row['existing_caller_bindings']) and row['slots_aux_status_distinct_symbolic_UND_no_allocation_or_alias']
    assert row['old_vector_table']['words']==82 and row['old_vector_table']['relocations']==62 and row['old_vector_table']['data_and_target_map_preserved'] and row['allocated_nonexec_data_bytes']==353 and row['all_old_allocated_nonexec_data_preserved_no_new_data']
  proofs.append({'receipt':name,'sha256':sha(p),'pass':j['pass'],'expected_red':j.get('expected_red',False)})
 baseline=read(HERE/'baseline-evidence.json');assert baseline['pass'] and baseline['files']==254 and not baseline['product_writes'] and baseline['manifest_sha256']==ORIGINAL_MANIFEST
 assert sha(pathlib.Path(baseline['baseline']))==baseline['baseline_sha256'] and sha(pathlib.Path(baseline['script']))==baseline['script_sha256'];guards[baseline['baseline']]=baseline['baseline_sha256'];guards[baseline['script']]=baseline['script_sha256']
 for name,key,count,aux in (('snapshot-manifest.json','copies',6,1),('alias-snapshot-manifest.json','files',12,10)):
  j=read(HERE/name);assert len(j[key])==count and len(j['auxiliary'])==aux
  for row in j[key]+j['auxiliary']:
   p,q=pathlib.Path(row['source']),pathlib.Path(row['copy']);assert sha(p)==sha(q)==row['sha256'];guards[str(p)]=guards[str(q)]=row['sha256']
 j=read(HERE/'platform-snapshot-manifest.json');assert len(j['items'])==36 and not j['original_bin_copied'] and len(j['guarded_not_copied'])==1
 for row in j['items']:
  p,q=pathlib.Path(row['source']),pathlib.Path(row['copy']);assert sha(p)==sha(q)==row['sha256'];guards[str(p)]=guards[str(q)]=row['sha256']
 parent_tools=[]
 parent_receipts=[HERE/'platform-input'/('stage-image-platform-native-'+mode+'.json') for mode in ('c','cpp')]
 parent_receipts += [HERE/('parent-alias-'+stage+'-'+unit+'-'+mode+'.json') for stage in ('red','green') for unit in ('sgpio','tx') for mode in ('c','cpp')]
 for p in parent_receipts:
  producer=read(p)
  for role in ('compiler','linker'):
   q=pathlib.Path(producer[role]);digest=producer[role+'_sha256'];assert sha(q)==digest;guards[str(q)]=digest;parent_tools.append({'producer_receipt':str(p),'role':role,'path':str(q),'sha256':digest})
  if p.parent.name=='platform-input':
   mode='cpp' if p.stem.endswith('-cpp') else 'c';unit=next(r for r in producer['components'] if pathlib.Path(r['object']).name.startswith('target_bus_init-'));own=read(HERE/('green-'+mode+'.json'));assert unit['object_sha256']==own['object_sha256'] and unit['object_bytes']==own['object_bytes']
 status=read(HERE/'execution-status.json');assert status['all_expected_exits'] and status['compiler_only'] and not status['target_executed'] and [r['actual_exit'] for r in status['runs']]==[1,1,0,0]
 integration=read(HERE/'integration-execution-status.json');assert integration['all_expected_exits'] and integration['parent_native_artifacts_independently_parsed'] and integration['checker_did_not_compile_or_execute_target'] and [r['actual_exit'] for r in integration['runs']]==[0,1,1,1,1,0,0,0,0]
 diag=read(HERE/'verifier-diagnostic.json');assert not diag['product_finding'] and sha(HERE/diag['source_preimage'])==diag['wrong_source_sha256'] and len(diag['actual_green_failures'])==2 and all(r['exit']==1 for r in diag['actual_green_failures'])
 snapdiag=read(HERE/'snapshot-diagnostic.json');assert not snapdiag['product_finding'] and snapdiag['actual_exit']==1 and sha(HERE/snapdiag['source_preimage'])==snapdiag['source_preimage_sha256']
 owned=[]
 for p in sorted(HERE.rglob('*')):
  rel=p.relative_to(HERE)
  if p.is_file() and not any(x.startswith('build-') or x=='__pycache__' for x in rel.parts) and rel.as_posix()!='final-audit.json':owned.append({'path':rel.as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)})
 assert all(sha(pathlib.Path(p))==h for p,h in guards.items()) and all(sha(HERE/p['receipt'])==p['sha256'] for p in proofs) and all(sha(p)==h for p,h in product_guards)
 objects=[{'object':p,'sha256':h,'bytes':pathlib.Path(p).stat().st_size} for p,h in sorted(guards.items()) if pathlib.Path(p).suffix=='.o']
 print(json.dumps({'schema':'R45-independent-CAN-init-final-seal','pass':True,'phase':'sealed-after-parent-R45-product-copy-before-analysis-copy','proof_receipts':proofs,'proof_receipt_count':14,'validated_selected_artifacts':artifacts,'validated_parent_native_tools':parent_tools,'parent_platform_new_component_matches_independent_raw_object':True,'all_guarded_objects':objects,'all_guarded_object_count':len(objects),'owned_non_generated_files':owned,'owned_file_count_excluding_this_receipt':len(owned),'guarded_inputs_artifacts':guards,'native_input_phase_bindings':bindings,'guards_unchanged':True,'unit_compilation_verifier_exit_codes':[1,1,0,0],'integration_artifact_verifier_exit_codes':[0,1,1,1,1,0,0,0,0],'native_copies':{'unit_RED_GREEN':6,'unit_auxiliary':1,'alias_RED_GREEN':12,'alias_auxiliary':10,'platform':36},'product_manifest':{'original_R44_and_prior_backup_sha256':ORIGINAL_MANIFEST,'actual_current_sha256':current,'initial254_file_attestation_preserved':True,'actual259_manifest_member_sizes_hashes_verified':True,'actual_manifest_members':259,'actual_source_model_inputs':190,'actual_manifest_members_digest':product_member_digest,'current_product_runtime_verified_by_this_worker':False,'product_written_by_this_worker':False},'scope':{'original_instructions':161,'original_bytes':436,'independent_bodies':2,'external_PC_pairs':2,'direct_edges':4,'ROM_operations':2,'peer5_SPI_semantics_independently_reviewed':False,'old_R44_physical_bodies_preserved':163,'old_R44_FUNC_names_preserved':168,'current_physical_bodies':170,'current_FUNC_names_including_aliases':177,'old_raw_SHA_unchanged_per_language':13,'changed_sgpio_and_tx_old_bodies_relocations_data_preserved':True,'vector_words':82,'vector_targets':62,'readonly_bytes_preserved':353,'new_same_body_gpio_alias_bytes':30,'new_same_body_memset_alias_bytes':168,'aux_to_status_numeric_delta':216,'physical_ROM_fill_effect_or_alias_proven':False,'physical_controller_or_vehicle_function_identified':False},'original_executed':False,'authored_target_executed':False,'emulation':False,'network':False,'hardware':False,'CAN_SPI_operation':False,'final_linked_image':False,'native_bin':False,'physical_abi_verified':False},indent=2))
if __name__=='__main__':main()
