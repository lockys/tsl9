"""R68 readonly metadata/slice guard, then one final receipt write/readback.
Does not rerun r2, prior producers, recovered arithmetic, compiler or target.
"""
import hashlib,json,pathlib,sys
OWN=pathlib.Path(__file__).resolve().parent

def sha(p):
 h=hashlib.sha256()
 with pathlib.Path(p).open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()

def main():
 names=['audit_static.py','static-evidence.json','contract.json','README.md','final_audit.py']
 assert set(p.name for p in OWN.iterdir())==set(names)
 e=json.loads((OWN/'static-evidence.json').read_text('utf-8'))
 c=json.loads((OWN/'contract.json').read_text('utf-8'))
 assert e['passed']and sha(OWN/'static-evidence.json')==c['evidence_sha256']=='1414cf46921f4643c4c646050329fd9d6f4b958504d9dd20108c06a592084481'
 assert(e['total_code_bytes'],e['total_instructions'],e['fresh_r2_invocations'],e['PC_pairs'])==(216,87,4,0)
 assert e['raw_canonical_parent_fresh_complete']and e['fresh_r2_inputs_exact_separate_admitted_slices']
 assert not e['gap_92D0_9312_read']and not e['whole_runtime_hash_recomputed']
 expected=[(0x935c,0x9388,44,17),(0x9312,0x935c,74,31),(0x9298,0x92d0,56,22),(0x926e,0x9298,42,17)]
 assert[(f['start'],f['end_exclusive'],f['code_bytes'],f['instructions'])for f in e['functions']]==expected
 assert len(e['original_raw_read_scopes'])==4
 for f,s in zip(e['functions'],e['original_raw_read_scopes']):
  assert s['start']==f['start']and s['end_exclusive']==f['end_exclusive']and s['bytes']==f['code_bytes']
  assert f['CFG']['all_reachable']and f['CFG']['nodes']==f['instructions']and f['temporary_slice_removed']
  with pathlib.Path(s['carrier']).open('rb')as stream:
   stream.seek(s['file_offset']);raw=stream.read(s['bytes'])
  assert len(raw)==s['bytes']and hashlib.sha256(raw).hexdigest()==s['sha256']
  assert b''.join(bytes.fromhex(q['bytes'])for q in f['rows'])==raw
 guards=[]
 for p,h in e['source_sha256'].items():
  assert pathlib.Path(p).suffix!='.bin'and sha(p)==h,(p,'source drift')
  guards.append(dict(path=p,bytes=pathlib.Path(p).stat().st_size,sha256=h))
 calls=e['direct_calls'];assert[(q['pc'],q['size'],q['rd'],q['target'])for q in calls]==[
  (0x9362,4,1,0x9d9e),(0x936e,2,1,0x9312),(0x931e,2,1,0x9298),
  (0x933e,2,1,0x926e),(0x9342,2,1,0x926e),(0x9348,2,1,0x926e)]
 assert len(e['conditional_edges'])==3 and len(e['local_jumps'])==1 and len(e['indirect_transfers'])==5
 assert e['GP_memory']==[dict(pc=0x9380,opcode='sb a0, 175(gp)',bytes=1,offset=175,use='write')]
 assert e['confirmed_ROM_pointer_loads']==[dict(pc=0x92a0,destination='a5',slot=0x4004c,width=4,fresh=True),dict(pc=0x92bc,destination='t1',slot=0x4004c,width=4,fresh=True)]
 assert e['product_identity']==dict(round=67,files=380,model_inputs=256,
  manifest_sha256='6ca340e97a1e0e6f15c56a46c5eb4a6d743178dfb0ce591c0688d24462691851')
 assert not any(e['safety'].values())and c['no_physical_or_success_claim']
 assert not c['C11_Cpp17_native_guidance']['compiled_or_object_verified_this_scope']
 assert not c['confirmed'][1]['payload_contract']['all_payload_bytes_initialized_by_ROM_proved']
 assert c['confirmed'][3]['normal_exit_register_contract']['a5']=='0 after the final decrement and mask'
 assert c['communication_corrections_this_scope']==[]
 members=[dict(file=n,bytes=(OWN/n).stat().st_size,sha256=sha(OWN/n))for n in names]
 result=dict(schema='R68-independent-init-check-contract-final-audit',passed=True,
  phase='R67 current product, before parent R68 delivery; source-only review, no unit/platform producer run',
  product_identity=e['product_identity'],product_member_integrity_rerun=False,
  members=members,source_guards=guards,raw_code_scope_guards=e['original_raw_read_scopes'],
  whole_runtime_identity_retained=e['retained_whole_runtime_sha256'],whole_runtime_content_rehashed=False,
  checker_runtime=dict(path=sys.executable,sha256=sha(sys.executable)),
  code_bytes=216,instructions=87,direct_calls=6,conditional_edges=3,local_jumps=1,
  indirect_call=1,indirect_tail=1,RET=3,PC_pairs=0,
  future_native_relocation_contract=e['expected_native_relocation_schema'],
  important_limitations=e['limitations'],safety=e['safety'],final_non_build_file_count=6,
  physical_or_ROM_or_BIN_compatibility_proved=False,
  host_activation_or_success_material_computed=False,
  reran_successful_producer=False,reran_fresh_r2_during_final=False,
  seal_policy='Exactly six non-build files; no changes after this one receipt write and immediate readback')
 out=OWN/'final-audit.json';assert not out.exists()
 out.write_text(json.dumps(result,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
 assert json.loads(out.read_text('utf-8'))==result
 assert set(p.name for p in OWN.iterdir())==set(names+['final-audit.json'])
 assert all(sha(OWN/q['file'])==q['sha256']for q in members)
 print(json.dumps(dict(passed=True,path=str(out),bytes=out.stat().st_size,sha256=sha(out),files=6,
  README_sha256=sha(OWN/'README.md'),evidence_sha256=sha(OWN/'static-evidence.json'))))

if __name__=='__main__':main()
