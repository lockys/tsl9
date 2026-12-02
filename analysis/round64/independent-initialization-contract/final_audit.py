"""Seal R64 retained memory + separately admitted234B leaf evidence."""
import hashlib,json,pathlib,sys
OWN=pathlib.Path(__file__).resolve().parent

def sha(p):
 h=hashlib.sha256()
 with pathlib.Path(p).open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()

def main():
 names=['audit_memory.py','memory-evidence.json','audit_leaf.py','leaf-evidence.json','README.md','final_audit.py']
 assert set(p.name for p in OWN.iterdir())==set(names)
 m=json.loads((OWN/'memory-evidence.json').read_text('utf-8'))
 l=json.loads((OWN/'leaf-evidence.json').read_text('utf-8'))
 assert m['passed']and l['passed']
 assert sha(OWN/'memory-evidence.json')=='9c52d49c269e7527e95a168e1aed6c3c27955d5ff08d67a85b5d47a0f256e5b5'
 assert sha(OWN/'leaf-evidence.json')=='ab18fba4fb2a23f70f2f46ab543d654c23a1cc6aaa87883f28089aab7e9abf57'
 guards={}
 for e in(m,l):
  for p,h in e['source_sha256'].items():
   assert sha(p)==h,(p,'input drift')
   guards[p]=dict(path=p,sha256=h,bytes=pathlib.Path(p).stat().st_size)
 assert m['product_identity']==dict(round=63,files=355,model_inputs=243,
  manifest_sha256='fcde35f804b3a316c60d85ab603d00b494c04c8f2d8d87d51f2446ab87e24e68')
 assert m['current_UND_counts']==dict(numeric_original_BSS_point=34,opaque_original_RO_point=21,
  linker_contract=6,opaque_address_contract=6,unreconstructed_code=155)
 assert len(m['current_UND_entries'])==222 and len({x['symbol']for x in m['current_UND_entries']})==222
 assert len(m['source_backed_checker_cases'])==14
 runtime=m['observed_layouts']['runtime'];boot=m['observed_layouts']['boot']
 assert(runtime['gp'],runtime['sp'],runtime['data_load'],runtime['data_end'],runtime['bss_end'])==(
  0x20004000,0x20010000,0x1a7e0,0x20004088,0x2000c950)
 assert(boot['data_load'],boot['data_end'],boot['bss_end'])==(0x3e90,0x20004068,0x200099a0)
 critical={q['address']:q for q in m['critical_provider_cells']}
 assert critical[0x20004054]['reset_map']['runtime']['source_address']==0x1a834
 assert critical[0x20004058]['reset_map']['runtime']['source_address']==0x1a838
 assert critical[0x2000405c]['reset_map']['runtime']['source_address']==0x1a83c
 assert critical[0x20004180]['reset_map']['runtime']['operation']=='zero'
 assert all(critical[a]['reset_map']['runtime']['operation']=='outside'for a in(0x20000000,0x20000004,0x20000008))
 assert not any(q['provider_ready']for q in critical.values())
 assert not m['original_data_or_new_code_read']
 assert(l['start'],l['end_exclusive'],l['code_bytes'],l['instructions'],l['frame_bytes'])==(0x1849e,0x18588,234,93,16)
 assert l['fresh_r2_invocations']==1 and l['leaf_no_calls']and l['raw_fresh_canonical_complete']
 assert l['initial_parent_no_SP_claim_corrected']and l['PC_pairs']==0
 by={q['addr']:q for q in l['rows']};emap={q['pc']:q for q in l['control_edges']}
 assert by[0x184a8]['opcode']=='addi sp, sp, -16'and by[0x18580]['opcode']=='addi sp, sp, 16'
 assert by[0x18582]['opcode']=='ret'and emap[0x18586]['target']==0x1851e
 assert len(l['MMIO_operations'])==33 and{q['address']for q in l['MMIO_operations']}=={0x40021000,0x40021004,0x40021008}
 assert not any(q.get('rd')==1 for q in l['control_edges'])
 assert l['startup_poll']['maximum_polls_if_no_external_stack_mutation']==4096
 assert l['startup_poll']['fresh_read_after_poll_PC']==0x18510 and len(l['unbounded_waits'])==2
 assert l['normal_return_registers']==dict(a2=0x20000,a3=0x40021000,
  fresh_bit17_zero=dict(a4=0,a5=1),successful_wait_path=dict(a4=8,a5=8))
 # Only abstract SP deltas, not CPU behavior/physical stack validation.
 todo=[(l['start'],0)];states={};exits=[]
 while todo:
  pc,d=todo.pop()
  if pc in states:assert states[pc]==d;continue
  states[pc]=d;q=by[pc];after=d
  if q['opcode'].startswith('addi sp, sp,'):after+=int(q['opcode'].rsplit(',',1)[1],0)
  assert after in(0,-16)
  e=emap.get(pc);n=pc+q['size']
  if e and e['kind']=='conditional':targets=[e['target'],n]
  elif e and e['kind']=='direct':targets=[e['target']]
  elif e and e['kind']=='indirect':assert after==0;exits.append(pc);targets=[]
  else:targets=[n]
  assert all(p in by for p in targets);todo.extend((p,after)for p in targets)
 assert len(states)==93 and exits==[0x18582]
 for e in(m,l):
  assert not any(e[k]for k in('target_executed','emulated','network','hardware'))
 assert not m['compiled']and not l['target_compiled']and not l['raw_data_or_other_original_body_read']
 assert not m['product_or_parentstage_or_oldseal_modified']
 members=[dict(file=n,bytes=(OWN/n).stat().st_size,sha256=sha(OWN/n))for n in names]
 result=dict(schema='R64-independent-initialization-contract-final-audit',passed=True,
  phase='R63 live identity; before parent R64 delivery',product_identity=m['product_identity'],
  members=members,source_guards=list(guards.values()),checker_runtime=dict(path=sys.executable,sha256=sha(sys.executable)),
  memory_inventory_counts=m['current_UND_counts'],UND_inventory_is_current_verifier_contract_not_fresh_ELF=True,
  reset_maps= m['observed_layouts'],checker_proposal_not_implemented_in_product=True,
  new_admission=dict(start=0x1849e,end_exclusive=0x18588,code_bytes=234,instructions=93,
   frame_bytes=16,no_calls=True,MMIO_sites=33,complete_CFG=True,private_frame_abstract_balance=True,
   loop4096_is_not_global_timeout=True,remaining_unbounded_waits=2),
  retained_memory_and_new_leaf_scopes_separated=True,initialized_payload_contents_read=False,
  provider_or_callability_or_physical_memory_or_BIN_readiness_proved=False,
  compiled=False,target_executed=False,emulated=False,network=False,hardware=False,
  reran_old_or_successful_producer=False,final_non_build_file_count=7,
  seal_policy='After this write and immediate readback, no further member mutations')
 out=OWN/'final-audit.json';out.write_text(json.dumps(result,separators=(',',':'))+'\n',encoding='utf-8')
 assert json.loads(out.read_text('utf-8'))==result
 assert set(p.name for p in OWN.iterdir())==set(names+['final-audit.json'])
 assert all(sha(OWN/q['file'])==q['sha256']for q in members)
 print(json.dumps(dict(passed=True,path=str(out),bytes=out.stat().st_size,sha256=sha(out),files=7,
  README_sha256=sha(OWN/'README.md'))))

if __name__=='__main__':main()
