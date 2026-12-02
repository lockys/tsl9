"""R69 final readonly metadata guard + one seal write/readback. No producer run."""
import hashlib,json,pathlib,sys
OWN=pathlib.Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def main():
 names=['analyze.py','startup-frontier.json','provider-obligations.json','README.md','seal.py']
 assert set(p.name for p in OWN.iterdir())==set(names)
 e=json.loads((OWN/'startup-frontier.json').read_text('utf-8'));p=json.loads((OWN/'provider-obligations.json').read_text('utf-8'))
 assert e['passed']and sha(OWN/'startup-frontier.json')==p['frontier_evidence_sha256']=='4f13ebc4495969fe783d956e20df3ded6b1c3d58a59a831469caf13cb94f9059'
 guards=[]
 for path,h in e['sources_sha256'].items():
  q=pathlib.Path(path);assert q.suffix.lower()!='.bin'and 'runtime-linear-disassembly'not in q.name
  assert sha(q)==h,(path,'source drift');guards.append(dict(path=path,bytes=q.stat().st_size,sha256=h))
 a,b=e['languages'];assert len(e['languages'])==2
 for r in(a,b):
  assert(r['physical'],r['FUNC_names'],r['components'],r['UND'],r['relocations'],r['readonly_bytes'])==(283,327,34,219,1824,1441)
  assert(r['closure_physical_bodies'],r['closure_cross_function_direct_sites'])==(120,159)
  assert not r['direct_UND']and len(r['ordered_init'])==15 and len(r['reachable_nodes'])==120 and len(r['direct_edges'])==159
  assert len(r['address_UND_symbols'])==42 and len(r['address_UND_sites'])==81
  for obj in(r['platform_object'],r['layout_object']):assert pathlib.Path(obj['path']).stat().st_size==obj['bytes']and sha(obj['path'])==obj['sha256']
  assert r['pair_or_direct_normalization_equal_in_platform_and_layout']
  assert r['earliest_linker_visible_address_UND']['pc']==0x12ff2
  assert r['earliest_linker_visible_address_UND']['lo_pc']==0x12ff6
  assert r['earliest_linker_visible_address_UND']['symbol']=='__tsl9_settings_c298'
  assert next(x['ordinal']for x in r['ordered_init']if x['address_UND_symbols'])==5
  assert all(not x['transitive_direct_UND']and x['defined']for x in r['ordered_init'])
  assert len(r['pre_runtime_direct_UND'])==1 and r['pre_runtime_direct_UND'][0]['pc']==0x18484
  assert r['pre_runtime_direct_UND'][0]['target']==['U','__tsl9_rom_entry',0]
  assert {x['symbol']for x in r['reset_address_UND']}=={'__tsl9_data_start','__tsl9_stack_top','__tsl9_data_load','__tsl9_bss_end'}
 assert not any(e['safety'].values())and len(p['next_actions'])==3
 assert len(p['code_declared_symbols_only_referenced_as_addresses_in_this_init_closure'])==6
 assert e['baseline']==dict(round=68,files=386,model_inputs=259,
  manifest_sha256='0e93499f6914548845ea72c443f6161003236d0e7ffa97170add6a0911e354ad',
  verification_sha256='0ba4e3341d29db45ee8999bdb120f44bba2dcebf8cc1534b02e5748b853e5058')
 members=[dict(file=n,bytes=(OWN/n).stat().st_size,sha256=sha(OWN/n))for n in names]
 result=dict(schema='R69-independent-startup-priority-final-audit',passed=True,
  phase='R68 actually delivered metadata baseline; before parent R69 delivery; separate new body never read',baseline=e['baseline'],
  source_guards=guards,members=members,languages=[{k:r[k]for k in('language','physical','FUNC_names','components','UND','relocations','readonly_bytes',
   'platform_object','layout_object','closure_physical_bodies','closure_cross_function_direct_sites')}for r in(a,b)],
  direct_init_UND=0,scoped_address_UND_symbols=42,scoped_address_UND_sites=81,earliest_address_ordinal=5,
  pre_runtime_ROM_direct_UND=1,actual_reset_address_UND=4,
  metadata_query_correction=e['metadata_query_correction'],safety=e['safety'],checker_runtime=dict(path=sys.executable,sha256=sha(sys.executable)),
  product_member_integrity_rerun=False,old_or_native_producer_rerun=False,original_data_or_code_read=False,
  static_closure_not_execution_or_finalBIN_proof=True,non_build_file_count=6,
  seal_policy='Exactly six files, stop modifying after this one receipt write/readback')
 out=OWN/'final-audit.json';assert not out.exists();out.write_text(json.dumps(result,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
 assert json.loads(out.read_text('utf-8'))==result
 assert set(p.name for p in OWN.iterdir())==set(names+['final-audit.json'])
 assert all(sha(OWN/r['file'])==r['sha256']for r in members)
 print(json.dumps(dict(passed=True,path=str(out),bytes=out.stat().st_size,sha256=sha(out),files=6,
  README_sha256=sha(OWN/'README.md'),frontier_sha256=sha(OWN/'startup-frontier.json'))))
if __name__=='__main__':main()
