"""R72 final retained metadata guards and synthetic schema counterconditions."""
import copy,hashlib,json,pathlib,sys
OWN=pathlib.Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def main():
 names=['analyze.py','static-evidence.json','contract.json','README.md','seal.py']
 assert set(p.name for p in OWN.iterdir())==set(names)
 e=json.loads((OWN/'static-evidence.json').read_text('utf-8'));c=json.loads((OWN/'contract.json').read_text('utf-8'))
 assert e['passed']and sha(OWN/'static-evidence.json')==c['evidence_sha256']=='f5d9d904155de7e906860442d8c4d53357f5bdf506518f30925792407f590f39'
 guards=[]
 for p,h in e['sources_sha256'].items():
  q=pathlib.Path(p);assert q.suffix.lower()!='.bin'and 'runtime-linear-disassembly'not in q.name
  assert sha(q)==h,(p,'source drift');guards.append(dict(path=p,bytes=q.stat().st_size,sha256=h))
 raw=b''.join(bytes.fromhex(r['bytes'])for r in e['rows']);assert len(raw)==632 and hashlib.sha256(raw).hexdigest()=='71282c060369bb59e3914b9f28f1fdf97f40c9800c18ac1d2c8d0dc85a01cd4b'
 assert len(e['rows'])==e['CFG']['nodes']==217 and e['CFG']['edge_count']==232 and e['CFG']['all_reachable']
 assert(e['direct_calls'],e['indirect_calls'],e['ROM_pointer_load_sites'],len(e['PC_pairs']))==(0,15,16,5)
 assert sum(q['kind']=='conditional'for q in e['control_edges'])==16 and sum(q['kind']=='direct'for q in e['control_edges'])==10
 assert len(e['SP_memory'])==22 and e['CFG']['return_PC']==0x8834
 assert e['producer_schema_name_stale_AEEC']and e['identity_checked_from_bounds_count_digest_not_schema']
 assert not any(e['safety'].values())and not c['native_obligations']['compiled_this_scope']
 expected=dict(body=(632,217),CFG=(217,232),calls=(0,15),pairs=[(x['HI_pc'],x['LO_pc'],x['original_numeric_target'])for x in e['PC_pairs']],
  GP=[(q['pc'],q['width'],q['offset'])for q in e['direct_GP_memory']],
  store_before_null=(0x8954,0x8956),query_tests=('full32==1@8894','bit0@8978'),
  priority=['low16bit15','bit3','full_task_gate','bit0','bit1','bit2'],return_width=32)
 def accepted(profile):return profile==expected
 assert accepted(expected)
 cases=[dict(name='captured_static_profile',accepted=True,target_behavior_executed=False)]
 changes=[('GP_load_widened','GP',[(0x883e,4,156),(0x8848,1,160)]),
  ('wrong_priority','priority',['low16bit15','full_task_gate','bit3','bit0','bit1','bit2']),
  ('return_truncated16','return_width',16),('null_test_before_pointer_store','store_before_null',(0x8956,0x8954)),
  ('query_status_tests_unified','query_tests',('bit0@8894','bit0@8978')),
  ('RET_used_as_function_end','body',(0x8836-0x87c4,sum(q['addr']<0x8836 for q in e['rows']))),('indirect_calls_made_direct','calls',(15,0)),
  ('role_address_replaced_with_advertising','pairs',expected['pairs'][:-1]+[(0x8a2a,0x8a2e,0x19a84)])]
 for name,key,value in changes:
  x=copy.deepcopy(expected);x[key]=value;assert not accepted(x)
  cases.append(dict(name=name,rejected=True,target_behavior_executed=False))
 assert c['path_contracts']['bit1']['query'].find('only bit0')>=0
 assert c['native_obligations']['expected_HI23_LO24_relocations']==10
 members=[dict(file=n,bytes=(OWN/n).stat().st_size,sha256=sha(OWN/n))for n in names]
 out=dict(schema='R72-independent-callback-contract-final-audit',passed=True,
  phase='R71 actual400/264 baseline, capture contract only, before parent R72 product',baseline=e['baseline'],source_guards=guards,members=members,
  admitted_capture=e['capture'],capture_schema_stale_name_preserved=True,CFG_nodes=217,CFG_edges=232,code_bytes=632,
  indirect_calls=15,ROM_pointer_load_sites=16,conditional=16,local_jumps=10,HI_LO_pairs=5,expected_symbolic_relocations=10,
  static_metadata_counterconditions=cases,future_behavior_cases_executed=False,compiled_native_object_verified_here=False,
  no_new_original_raw_canonical_data_or_ROM_reads=True,ROM_ABI_invocation_or_hardware_success_proved=False,
  safety=e['safety'],old_producer_rerun=False,checker_runtime=dict(path=sys.executable,sha256=sha(sys.executable)),
  non_build_file_count=6,seal_policy='Exactly six files; stop modifying after this one receipt write/readback')
 path=OWN/'final-audit.json';assert not path.exists();path.write_text(json.dumps(out,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
 assert json.loads(path.read_text('utf-8'))==out
 assert set(p.name for p in OWN.iterdir())==set(names+['final-audit.json'])
 assert all(sha(OWN/r['file'])==r['sha256']for r in members)
 print(json.dumps(dict(passed=True,path=str(path),bytes=path.stat().st_size,sha256=sha(path),files=6,README_sha256=sha(OWN/'README.md'))))
if __name__=='__main__':main()
