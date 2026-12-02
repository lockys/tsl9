"""Seal existing R65 evidence; no decoder/producer/firmware reruns."""
import collections,hashlib,json,pathlib,sys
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
  assert sha(p)==h,(p,'source drift');guards.append(dict(path=p,sha256=h,bytes=pathlib.Path(p).stat().st_size))
 old=OWN.parents[1]/'sixty-fourth-round/independent-initialization-contract/leaf-evidence.json'
 assert sha(old)=='ab18fba4fb2a23f70f2f46ab543d654c23a1cc6aaa87883f28089aab7e9abf57'
 leaf=json.loads(old.read_text('utf-8'))
 assert leaf['normal_return_registers']==dict(a2=0x20000,a3=0x40021000,
  fresh_bit17_zero=dict(a4=0,a5=1),successful_wait_path=dict(a4=8,a5=8))
 assert all(r in leaf['unchanged_registers']for r in('a0','a1','ra','gp'))
 guards.append(dict(path=str(old),sha256=sha(old),bytes=old.stat().st_size,role='retained clock register contract only'))
 assert(e['code_bytes'],e['instructions'],e['fresh_r2_invocations'])==(148,40,1)
 assert e['raw_canonical_fresh_complete']and e['CFG']['entry_reachable_nodes']==37
 assert [len(q['nodes'])for q in e['CFG']['components']]==[37,1,1,1]
 by={q['addr']:q for q in e['rows']};edges=e['control_edges']
 assert collections.Counter(q['kind']for q in edges)==dict(conditional=4,direct=3,MRET=2)
 direct=sorted((q['pc'],q['size'],q['rd'],q['target'])for q in edges if q['kind']=='direct')
 assert direct==[(0x18474,4,1,0x1849e),(0x18484,4,0,0x40000),(0x18490,2,0,0x18490)]
 assert direct==sorted((int(q['pc'],16),q['bytes'],q['rd'],int(q['target'],16))for q in c['direct_transfers'])
 assert by[0x18488]['bytes']==by[0x1848c]['bytes']=='73002030'and by[0x18490]['bytes']=='01a0'
 assert len(e['PC_pairs'])==6 and len(e['CSR_order'])==5
 assert[(q['pc'],q['CSR'],q['funct3'])for q in e['CSR_order']]==[
  (0x1844e,0xbc0,1),(0x18454,0x804,1),(0x18460,0x300,2),(0x18470,0x305,1),(0x18480,0x341,1)]
 assert[(q['hi_pc'],q['lo_pc'],q['target'])for q in e['PC_pairs']]==[
  (int(q['hi'],16),int(q['lo'],16),int(q['target'],16))for q in c['PC_pairs']]
 assert by[0x18416]['opcode']=='mv a1, gp'and by[0x1841a]['opcode']=='addi a2, gp, 136'
 assert by[0x18432]['opcode']=='addi a0, gp, 136'
 ownership=e['ownership_plan'];assigned={}
 for i,q in enumerate(ownership):
  for a in range(q['start'],q['end_exclusive']):assert a not in assigned;assigned[a]=i
 assert set(assigned)==set(range(0x183fe,0x18492))and len(assigned)==148
 assert[(q['bytes'],q['instructions'])for q in ownership]==[(138,37),(4,1),(4,1),(2,1)]
 assert e['source_level_existing_defaults_verified']and not e['fresh_native_compile_or_ELF_revalidation']
 assert e['product_identity']==dict(round=64,files=361,model_inputs=246,
  manifest_sha256='7854044b990b2b20e093d787159a1235bc794309f2ec1e1279f96b70efabfb9e')
 flags=['initialized_data_or_ROM_or_other_original_body_read','target_compiled','target_executed',
  'emulated','network','hardware','product_or_stage_or_oldseal_modified']
 assert not any(e[k]for k in flags)
 members=[dict(file=n,bytes=(OWN/n).stat().st_size,sha256=sha(OWN/n))for n in names]
 result=dict(schema='R65-independent-reset-contract-final-audit',passed=True,
  phase='R64 live identity; before parent R65 delivery',product_identity=e['product_identity'],
  members=members,source_guards=guards,checker_runtime=dict(path=sys.executable,sha256=sha(sys.executable)),
  observed_composite=dict(bytes=148,instructions=40,entry_bytes=138,entry_instructions=37),
  disjoint_ownership=ownership,original_VA_bytes_covered_once=148,PC_pair_count=6,CSR_site_count=5,
  direct_transfers=[dict(pc=p,size=s,rd=r,target=t)for p,s,r,t in direct],
  relocated_native_contract_not_compiled=True,source_default_preservation_not_fresh_ELF=True,
  retained_clock_contract_assumes_normal_return=True,ROM_or_privileged_state_or_physical_binding_proved=False,
  unknowns=c['unknown'],safety=dict((k,e[k])for k in flags),final_non_build_file_count=6,
  reran_successful_or_old_producer=False,seal_policy='No changes after this write and immediate readback')
 out=OWN/'final-audit.json';out.write_text(json.dumps(result,separators=(',',':'))+'\n',encoding='utf-8')
 assert json.loads(out.read_text('utf-8'))==result
 assert set(p.name for p in OWN.iterdir())==set(names+['final-audit.json'])
 assert all(sha(OWN/q['file'])==q['sha256']for q in members)
 print(json.dumps(dict(passed=True,path=str(out),bytes=out.stat().st_size,sha256=sha(out),files=6,
  README_sha256=sha(OWN/'README.md'))))

if __name__=='__main__':main()
