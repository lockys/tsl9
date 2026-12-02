"""R66 final metadata guard; no compiler/linker/original firmware access."""
import hashlib,json,pathlib,sys
OWN=pathlib.Path(__file__).resolve().parent

def sha(p):
 h=hashlib.sha256()
 with pathlib.Path(p).open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()

def main():
 names=['audit_layout.py','layout-evidence.json','placement-constraints.json','README.md','final_audit.py']
 assert set(p.name for p in OWN.iterdir())==set(names)
 e=json.loads((OWN/'layout-evidence.json').read_text('utf-8'))
 c=json.loads((OWN/'placement-constraints.json').read_text('utf-8'))
 assert e['passed']and sha(OWN/'layout-evidence.json')=='efd935e182c1db5a35e15473f41709f551a9646e7c5dd18b0f4d3bba841e035e'
 assert sha(OWN/'placement-constraints.json')=='6d67b5ce24597b06cc55d1c86a8fbd45715b5476630ef78e59ca779cb270a032'
 guards=[]
 for p,h in e['source_sha256'].items():
  assert pathlib.Path(p).suffix!='.bin'and'runtime-linear-disassembly'not in p
  assert sha(p)==h,(p,'input drift')
  guards.append(dict(path=p,sha256=h,bytes=pathlib.Path(p).stat().st_size))
 assert len(guards)==143
 assert e['product_identity']==dict(round=65,files=367,model_inputs=249,
  manifest_sha256='5de9d7a75fd8d18293eaff79809d02842aa0cf3a669ba507a48a2937abc7bdba')
 assert e['atlas_sha256']==c['source_atlas_sha256']=='82aa2818db9acdde2b94534ae551c8674b0a715995516a435e730ba304311f97'
 expected_types={'1':62,'17':609,'23':286,'24':223,'25':63,'35':275,'39':275,'45':25}
 for run in e['runs']:
  assert(run['physical_entries'],run['function_names'],run['code_sections'],run['relocations'])==(278,321,277,1818)
  assert(run['object_bytes'],run['object_sha256'])==(138924,'b5ab804efb533b697e884eb9cc121c2bb42a093f96e8997bd6b073c18cdf1a6d')
  assert len(run['exports'])==67 and sum(x['type']==2 for x in run['exports'])==66
  assert len(run['hidden_aliases'])==43 and len(run['undefined_names'])==221
  assert len(set(run['undefined_names']))==221 and run['relocation_types']==expected_types
  assert not run['section_padding']and run['code_overlap_count']==0 and len(run['original_code_holes'])==76
  assert all(q['input_alignment']==2 for q in run['section_plans'])
  assert sum(q['bytes']for q in run['rows'])==28306
  assert sum(q['bytes']for q in run['original_code_holes'])==43880
  conflict=run['section_placement_contradictions'];assert len(conflict)==1
  assert conflict[0]['section']=='.text'and conflict[0]['required_bases']==[0x8294,0x14aee]
  special=[q for q in run['rows']if q['section']=='.text']
  assert[(q['name'],q['symbol_offset'],q['bytes'],q['original_va'])for q in special]==[
   ('tsl9_dispatch_mode_8294',0,10,0x8294),('tsl9_runtime_unported_14af8',10,1878,0x14af8)]
  assert len(run['section_plans'])==277 and sum(q['exact_single_section_placement_possible']for q in run['section_plans'])==276
  assert all(q['symbol_offset']==0 for q in run['rows']if q['section']!='.text')
  byname={q['name']:q for q in run['rows']}
  for alias in run['hidden_aliases']:
   owner=byname[alias['physical_owner']]
   assert(alias['section'],alias['input_offset'],alias['bytes'],alias['original_va'])==(
    owner['section'],owner['symbol_offset'],owner['bytes'],owner['original_va'])
   assert(alias['binding'],alias['visibility'])==(1,2)
 assert e['runs'][0]['rows']==e['runs'][1]['rows']and e['runs'][0]['section_plans']==e['runs'][1]['section_plans']
 reset=e['reset_composite'];assert[(q['original_va'],q['bytes'])for q in reset]==[(0x183fe,138),(0x18488,4),(0x1848c,4),(0x18490,2)]
 assert sum(q['bytes']for q in reset)==148 and all(q['symbol_offset']==0 for q in reset)
 assert c['current_mapping_blocked']and not e['existing_single_section_mapping_feasible']
 assert len(c['required_source_splits'])==2 and c['preserve']['relocation_count']==1818
 assert c['preserve']['function_names']==321 and len(c['preserve']['hidden_aliases'])==43
 assert all(not q['read_or_hashed_this_round']for q in e['historical_original_inputs_not_read'])
 flags=['original_raw_or_canonical_or_data_or_ROM_read','compiled','linker_invoked','target_executed',
  'emulated','network','hardware','product_or_parentstage_or_oldseal_or_helper_modified']
 assert not any(e[k]for k in flags)
 members=[dict(file=n,bytes=(OWN/n).stat().st_size,sha256=sha(OWN/n))for n in names]
 result=dict(schema='R66-independent-code-layout-final-audit',passed=True,
  phase='R65 live identity; before parent R66 source split/fixed-placement delivery',product_identity=e['product_identity'],
  members=members,source_guards=guards,checker_runtime=dict(path=sys.executable,sha256=sha(sys.executable)),
  input_atlas_sha256=e['atlas_sha256'],platform_sha256=e['runs'][0]['object_sha256'],
  physical_code=278,FUNC_names=321,exports=67,public_FUNC=66,public_OBJECT=1,hidden_aliases=43,
  UND=221,relocations=1818,relocation_types=expected_types,input_exec_sections=277,
  section_padding_count=0,original_code_overlaps=0,holes=76,
  current_mapping_blocked=True,source_split_required=c['required_source_splits'],
  reset_fourpiece_original_VA_constraints_verified=True,
  compiler_or_linker_or_final_relocation_or_BIN_proof=False,
  excluded_original_inputs_not_rehashed=True,safety=dict((k,e[k])for k in flags),
  final_non_build_file_count=6,reran_successful_producer=False,
  seal_policy='After this write and immediate readback, no further member mutations')
 out=OWN/'final-audit.json';out.write_text(json.dumps(result,separators=(',',':'))+'\n',encoding='utf-8')
 assert json.loads(out.read_text('utf-8'))==result
 assert set(p.name for p in OWN.iterdir())==set(names+['final-audit.json'])
 assert all(sha(OWN/q['file'])==q['sha256']for q in members)
 print(json.dumps(dict(passed=True,path=str(out),bytes=out.stat().st_size,sha256=sha(out),files=6,
  README_sha256=sha(OWN/'README.md'))))

if __name__=='__main__':main()
