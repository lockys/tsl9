"""R67 metadata guards + exact admitted50B readback; no whole BIN hash."""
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
 e=json.loads((OWN/'static-evidence.json').read_text('utf-8'));c=json.loads((OWN/'contract.json').read_text('utf-8'))
 assert e['passed']and sha(OWN/'static-evidence.json')==c['evidence_sha256']
 guards=[]
 for p,h in e['source_sha256'].items():
  assert pathlib.Path(p).suffix!='.bin'
  assert sha(p)==h,(p,'input drift')
  guards.append(dict(path=p,bytes=pathlib.Path(p).stat().st_size,sha256=h))
 scope=e['raw_scope'];assert(scope['start'],scope['end_exclusive'],scope['bytes'])==(0x18caa,0x18cdc,50)
 assert not scope['whole_carrier_hash_recomputed']and not scope['other_raw_bytes_read']
 with pathlib.Path(scope['carrier']).open('rb')as f:f.seek(scope['file_offset']);raw=f.read(50)
 assert hashlib.sha256(raw).hexdigest()==scope['sha256']=='5ea71cc5060b528919272111556388a084fe65e49474efa62683825e4df2eedf'
 assert len(raw)==50 and not(OWN/'.identity-code-scope.bin').exists()
 assert e['temporary_slice_removed']and e['r2_input_was_exact50B_temporary_code_slice']and e['fresh_r2_invocations']==1
 assert e['instructions']==14 and e['raw_canonical_parent_fresh_complete']
 by={q['addr']:q for q in e['rows']}
 assert len(by)==14 and min(by)==0x18caa and max(by)==0x18cda
 key={0x18caa:'lui a4, 0x1ffff',0x18cae:'lw a5, 2024(a4)',0x18cb2:'srli a3, a5, 0x8',
  0x18cbe:'srli a3, a5, 0x10',0x18cc2:'srli a5, a5, 0x18',0x18ccc:'lw a5, 2028(a4)',
  0x18cd4:'srli a5, a5, 0x8',0x18cda:'ret'}
 for pc,op in key.items():assert by[pc]['opcode']==op
 events=e['ordered_memory_operations']
 assert len(events)==8 and [q['pc']for q in events]==[0x18cae,0x18cb6,0x18cba,0x18cc4,0x18cc8,0x18ccc,0x18cd0,0x18cd6]
 assert[(q['address'],q['bytes'])for q in events if q['use']=='read']==[(0x1ffff7e8,4),(0x1ffff7ec,4)]
 assert[(q['offset'],q['bytes'])for q in events if q['use']=='write']==[(i,1)for i in range(6)]
 assert len(e['control_edges'])==1 and e['CFG']==dict(nodes=14,edges=13,all_reachable=True,
  return_PC=0x18cda,no_internal_branch=True,no_external_call=True)
 assert(e['calls'],e['PC_pairs'],e['stack_accesses'])==(0,0,0)
 assert e['expressions']['exit_registers']['a3']=='X>>16 (full16 bits)'
 assert e['expressions']['exit_registers']['a5']=='Y>>8 (full24 bits)'
 assert e['expected_native_contract']['not_compiled_this_round']and c['C11_Cpp17_native_contract']['compiled_or_verified_this_round']is False
 assert c['communication_correction']['code_or_evidence_ever_changed']is False
 assert e['product_identity']==dict(round=66,files=374,model_inputs=253,
  manifest_sha256='e3353091e572d32f8a0d13571cd3add5169e06dd465daae91c26b9299b2571c4')
 flags=['actual_UID_or_original_data_or_ROM_or_next_body_read','identity_replacement_or_validation_bypass',
  'compiled','target_executed','emulated','network','hardware','product_or_parentstage_or_oldseal_or_helper_modified']
 assert not any(e[k]for k in flags)
 members=[dict(file=n,bytes=(OWN/n).stat().st_size,sha256=sha(OWN/n))for n in names]
 result=dict(schema='R67-independent-identity-contract-final-audit',passed=True,
  phase='R66 live identity; before parent R67 delivery',product_identity=e['product_identity'],
  members=members,source_guards=guards,raw_code_scope_guard=scope,
  checker_runtime=dict(path=sys.executable,sha256=sha(sys.executable)),
  instructions=14,code_bytes=50,CFG_nodes=14,memory_events=8,
  actual_memory_contents_not_read=True,normal_exit_incidental_registers_preserved_in_contract=True,
  C11_Cpp17_basic_asm_contract_not_compiled=True,physical_provider_or_identity_or_BIN_success_proved=False,
  communication_correction=c['communication_correction'],safety=dict((k,e[k])for k in flags),
  final_non_build_file_count=6,reran_successful_or_old_producer=False,
  seal_policy='No changes after this write and immediate readback')
 out=OWN/'final-audit.json';out.write_text(json.dumps(result,separators=(',',':'))+'\n',encoding='utf-8')
 assert json.loads(out.read_text('utf-8'))==result
 assert set(p.name for p in OWN.iterdir())==set(names+['final-audit.json'])
 assert all(sha(OWN/q['file'])==q['sha256']for q in members)
 print(json.dumps(dict(passed=True,path=str(out),bytes=out.stat().st_size,sha256=sha(out),files=6,
  README_sha256=sha(OWN/'README.md'))))

if __name__=='__main__':main()
