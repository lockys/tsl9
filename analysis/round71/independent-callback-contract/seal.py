"""R71 metadata guards and static synthetic instruction-field rejection only."""
import copy,hashlib,json,pathlib,runpy,sys
OWN=pathlib.Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def main():
 names=['analyze.py','static-evidence.json','contract.json','README.md','seal.py']
 assert set(p.name for p in OWN.iterdir())==set(names)
 e=json.loads((OWN/'static-evidence.json').read_text('utf-8'));c=json.loads((OWN/'contract.json').read_text('utf-8'))
 assert e['passed']and sha(OWN/'static-evidence.json')==c['evidence_sha256']=='690fe3ba5c76ea62dbbf2a48e00fb2f85d562d392a2d35e0f073edefb75632cc'
 guards=[]
 for p,h in e['source_sha256'].items():
  q=pathlib.Path(p);assert q.suffix.lower()!='.bin'and 'runtime-linear-disassembly'not in q.name
  assert sha(q)==h,(p,'source drift');guards.append(dict(path=p,bytes=q.stat().st_size,sha256=h))
 assert e['admitted_capture']['raw_scope_sha256']=='d1f2d0de4dd272831b4492ac0d73127bc4733992f43532c7e711179510e9fe16'
 raw=b''.join(bytes.fromhex(r['bytes'])for r in e['rows']);assert len(raw)==44 and hashlib.sha256(raw).hexdigest()==e['admitted_capture']['raw_scope_sha256']
 assert(e['calls'],e['PC_pairs'],e['expected_external_symbols'],e['expected_relocations'],e['stack_accesses'])==(0,0,0,0,0)
 assert(e['CFG']['nodes'],e['CFG']['edge_count'],e['CFG']['returns'])==(14,16,[0xaf16])and e['CFG']['all_reachable']and not e['CFG']['external']
 assert e['direct_memory_contract']['GP_offsets']==[193,194,195]and e['direct_memory_contract']['width']==1
 assert not any(e['safety'].values())and not c['future_C11_Cpp17_native_verification']['compiled_this_scope']
 # Loading definitions executes no producer main and reads no new firmware.
 U=runpy.run_path(str(OWN/'analyze.py'));decode=U['decode'];expected=U['EXPECTED']
 def accepted(rows):
  if len(rows)!=14 or sum(r['size']for r in rows)!=44:return False
  if [r['pc']for r in rows]!=list(expected):return False
  try:return all(len(bytes.fromhex(r['bytes']))==r['size']and decode(r['pc'],bytes.fromhex(r['bytes']))==expected[r['pc']]for r in rows)
  except(AssertionError,KeyError):return False
 assert accepted(e['rows'])
 cases=[dict(name='captured_instruction_fields',accepted=True,executed_callback_logic=False)]
 mutations=[
  ('mask3_instead_of_bit0',0xaeec,20,0xfff,3),
  ('overwrite_a1_instead_of_a5',0xaeec,7,31,11),
  ('last_counter_omitted',0xaef8,20,0xfff,194),
  ('LW_instead_of_LBU',0xaefe,12,7,2),
  ('signed_LB_instead_of_LBU',0xaefe,12,7,0),
  ('GP192_instead_of_GP193',0xaefe,20,0xfff,0),
  ('signed_BLT_instead_of_BLTU',0xaf02,12,7,4),
  ('SH_instead_of_SB',0xaf08,12,7,1),
  ('BEQ_instead_of_loop_BNE',0xaf0e,12,7,0),
  ('return_XOR3_instead_of_XOR1',0xaf12,20,0xfff,3)]
 for name,pc,shift,mask,value in mutations:
  rows=copy.deepcopy(e['rows']);r=next(r for r in rows if r['pc']==pc)
  word=int.from_bytes(bytes.fromhex(r['bytes']),'little');word=(word&~(mask<<shift))|(value<<shift)
  r['bytes']=word.to_bytes(r['size'],'little').hex()
  assert not accepted(rows);cases.append(dict(name=name,rejected=True,executed_callback_logic=False))
 rows=copy.deepcopy(e['rows']);rows.append(dict(pc=0xaf18,size=2,bytes='8280'))
 assert not accepted(rows);cases.append(dict(name='extra_prologue_or_epilogue_changes_extent',rejected=True,executed_callback_logic=False))
 assert c['confirmed_callback']['bit0_clear']['memory_accesses']==0
 assert c['confirmed_callback']['bit0_set']['read_width_bytes']==1
 assert c['retained_AF18_boundary']['not_an_invocation_proof']
 members=[dict(file=n,bytes=(OWN/n).stat().st_size,sha256=sha(OWN/n))for n in names]
 result=dict(schema='R71-independent-callback-contract-final-audit',passed=True,
  phase='R70 delivered397/264 baseline; capture-only independent static contract, before parent R71 product',baseline=e['baseline'],
  source_guards=guards,members=members,admitted_capture=e['admitted_capture'],
  CFG_nodes=14,CFG_edges=16,GP_offsets=[193,194,195],access_bytes=1,raw32_return_preserved_in_contract=True,
  expected_external_symbols=0,expected_external_relocations=0,compiled_or_native_object_verified_here=False,
  static_field_counterconditions=cases,future_behavior_cases_executed=False,
  no_new_original_raw_or_canonical_or_data_reads=True,safety=e['safety'],
  ROM_invocation_or_callback_ABI_or_hardware_success_proved=False,old_producer_rerun=False,
  checker_runtime=dict(path=sys.executable,sha256=sha(sys.executable)),non_build_file_count=6,
  seal_policy='Exactly six files, stop modifications after this one receipt write/readback')
 out=OWN/'final-audit.json';assert not out.exists();out.write_text(json.dumps(result,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
 assert json.loads(out.read_text('utf-8'))==result
 assert set(p.name for p in OWN.iterdir())==set(names+['final-audit.json'])
 assert all(sha(OWN/r['file'])==r['sha256']for r in members)
 print(json.dumps(dict(passed=True,path=str(out),bytes=out.stat().st_size,sha256=sha(out),files=6,README_sha256=sha(OWN/'README.md'))))
if __name__=='__main__':main()
