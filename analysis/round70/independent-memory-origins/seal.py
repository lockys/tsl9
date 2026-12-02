"""R70 readonly guards + synthetic metadata counterconditions; no target run."""
import copy,hashlib,json,pathlib,sys
OWN=pathlib.Path(__file__).resolve().parent
BASE=0x20004000;END=0x2000c950;LOAD=0x1a7e0
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()

def shape_ok(d,rows):
 """Checks proposed metadata shape and reference arithmetic, never contents."""
 ram=d['RAM'];init=d['initializer'];aliases=d['aliases']
 expected={r['symbol']:r for r in rows if r['proposed_disposition']=='RAM-section-relative-address-candidate'}
 if set(aliases)!=set(expected):return False
 if(ram['type'],ram['flags'],ram['bytes'],ram['original_plan'],ram['alignment'])!=(8,3,35152,BASE,4):return False
 if(init['type'],init['flags'],init['bytes'],init['original_plan'],init['alignment'],init['symbol_type'],init['symbol_size'])!=(1,2,136,LOAD,4,1,136):return False
 if init['symbol_section']!=init['section']or init['symbol_offset']!=0 or init['section']==65521:return False
 for n,r in expected.items():
  q=aliases[n];typ=1 if n=='__tsl9_data_start'else 0;size=136 if n=='__tsl9_data_start'else 0
  if(q['section'],q['offset'],q['type'],q['size'])!=(ram['section'],r['numeric_origin']-BASE,typ,size):return False
  if q['section']==65521:return False
  for ref in r['references']:
   if BASE+q['offset']+ref['addend']!=ref['original_target']:return False
 return True

def cases(rows):
 expected=[r for r in rows if r['proposed_disposition']=='RAM-section-relative-address-candidate']
 d=dict(RAM=dict(section=44,type=8,flags=3,bytes=35152,original_plan=BASE,alignment=4),
  initializer=dict(section=45,type=1,flags=2,bytes=136,original_plan=LOAD,alignment=4,symbol_type=1,symbol_size=136,symbol_section=45,symbol_offset=0),
  aliases={r['symbol']:dict(section=44,offset=r['numeric_origin']-BASE,type=1 if r['symbol']=='__tsl9_data_start'else 0,size=136 if r['symbol']=='__tsl9_data_start'else 0)for r in expected})
 assert shape_ok(d,rows)
 records=[dict(name='correct_metadata_shape_only',layout_consistent=True,contents_provider_or_physical_proved=False)]
 mutations=[
  ('RAM_omits_DATA_prefix',('RAM','bytes'),35016),('RAM_PROGBITS_instead_of_NOBITS',('RAM','type'),1),
  ('RAM_executable',('RAM','flags'),7),('RAM_alignment2',('RAM','alignment'),2),
  ('DATA_start_zero_size',('aliases','__tsl9_data_start','size'),0),
  ('DATA_start_NOTYPE',('aliases','__tsl9_data_start','type'),0),
  ('BSS_alias_ABS',('aliases','__tsl9_config_records','section'),65521),
  ('BSS_alias_inherited_OBJECT_size',('aliases','__tsl9_config_records','size'),35152),
  ('BSS_alias_inherited_OBJECT_type',('aliases','__tsl9_config_records','type'),1),
  ('BFB4_rebased_to_BFB0_breaks_negative_addends',('aliases','__tsl9_state_bfb4','offset'),0x2000bfb0-BASE),
  ('endpoint_allocates_byte',('aliases','__tsl9_bss_end','size'),1),
  ('endpoint_last_byte_not_one_past',('aliases','__tsl9_bss_end','offset'),35151),
  ('initializer_short132',('initializer','bytes'),132),('initializer_zero_object_size',('initializer','symbol_size'),0),
  ('initializer_NOBITS',('initializer','type'),8),('initializer_ABS',('initializer','symbol_section'),65521),
  ('initializer_unaligned',('initializer','alignment'),2)]
 for name,path,value in mutations:
  x=copy.deepcopy(d);obj=x
  for k in path[:-1]:obj=obj[k]
  obj[path[-1]]=value;assert not shape_ok(x,rows);records.append(dict(name=name,rejected=True))
 x=copy.deepcopy(d);x['aliases']['__tsl9_stack_top']=dict(section=44,offset=0xc000,type=0,size=0)
 assert not shape_ok(x,rows);records.append(dict(name='stack_point_not_a_RAM_alias',rejected=True))
 x=copy.deepcopy(d);del x['aliases']['__tsl9_ble_heap_2000418c']
 assert not shape_ok(x,rows);records.append(dict(name='missing_existing_RAM_address',rejected=True))
 x=copy.deepcopy(d);x['content_verified']=True
 assert shape_ok(x,rows);records.append(dict(name='metadata_flag_cannot_prove_contents',layout_consistent=True,contents_provider_or_physical_proved=False))
 return records

def main():
 names=['analyze.py','origins.json','candidate-contract.json','README.md','seal.py']
 assert set(p.name for p in OWN.iterdir())==set(names)
 e=json.loads((OWN/'origins.json').read_text('utf-8'));c=json.loads((OWN/'candidate-contract.json').read_text('utf-8'))
 assert e['passed']and sha(OWN/'origins.json')==c['origins_evidence_sha256']=='de829d4fdb1c1e39dc8041eb54f4cb7924d99d0275ba94125bf1a85dd69f85fb'
 guards=[]
 for p,h in e['sources_sha256'].items():
  q=pathlib.Path(p);assert q.suffix.lower()!='.bin'and 'runtime-linear-disassembly'not in q.name
  assert sha(q)==h,(p,'source drift');guards.append(dict(path=p,bytes=q.stat().st_size,sha256=h))
 a,b=e['languages'];assert a['symbols']==b['symbols']and a['summaries']==b['summaries']
 assert a['summaries']==dict(UND=218,HI_symbols=70,HI_sites=245,direct_UND_sites=246,all_UND_sites=491,RAM_candidates=36,conditional_initializer=1,must_remain=181,HI_missing_symbols=148,origin_disagreements=0,unmapped_reference_sites=0)
 for r in(a,b):
  for obj in(r['platform_object'],r['layout_object']):assert pathlib.Path(obj['path']).stat().st_size==obj['bytes']and sha(obj['path'])==obj['sha256']
  assert len(r['symbols'])==218 and sum(len(x['references'])for x in r['symbols'])==491
  assert all(len({q['numeric_origin']for q in x['references']})==1 for x in r['symbols'])
 rows=a['symbols'];ram=[r for r in rows if r['proposed_disposition']=='RAM-section-relative-address-candidate']
 assert len(ram)==36
 bss={r['symbol']for r in ram if r['region']=='BSS'}
 assert bss==set(c['BSS_zero_size_NOTYPE_address_aliases'])and len(bss)==34
 assert {r['symbol']for r in ram if r['region']!='BSS'}=={'__tsl9_data_start','__tsl9_bss_end'}
 assert not c['conditional_opaque_initializer']['exact_contents_provenance_checked_this_scope']
 assert not c['conditional_opaque_initializer']['contents_or_individual_content_hash_read_this_scope']
 assert e['original_arithmetic']['DATA_bytes']==136 and e['original_arithmetic']['BSS_bytes']==35016
 assert e['original_arithmetic']['total_RAM_candidate_bytes']==35152
 assert e['candidate_spans_do_not_overlap_existing_known_placement_groups']and e['no_actual_initializer_or_RAM_contents_read']
 assert not any(e['safety'].values())
 tests=cases(rows)
 members=[dict(file=n,bytes=(OWN/n).stat().st_size,sha256=sha(OWN/n))for n in names]
 result=dict(schema='R70-independent-memory-origins-final-audit',passed=True,
  phase='R69 actual delivered baseline; no R70 provider built or destination changed',baseline=e['baseline'],source_guards=guards,members=members,
  origin_summary=a['summaries'],languages=[{k:r[k]for k in('language','platform_object','layout_object')}for r in(a,b)],
  original_arithmetic=e['original_arithmetic'],metadata_counterconditions=tests,
  actual_new_bindings=0,layout_feasible_RAM_addresses=36,conditional_initializer=1,must_remain=181,
  contents_or_physical_provider_or_BIN_proved=False,synthetic_metadata_only=True,
  safety=e['safety'],checker_runtime=dict(path=sys.executable,sha256=sha(sys.executable)),
  old_or_native_producer_rerun=False,product_member_integrity_rerun=False,non_build_file_count=6,
  seal_policy='Exactly six files; no changes after this one final receipt write/readback')
 out=OWN/'final-audit.json';assert not out.exists();out.write_text(json.dumps(result,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
 assert json.loads(out.read_text('utf-8'))==result
 assert set(p.name for p in OWN.iterdir())==set(names+['final-audit.json'])
 assert all(sha(OWN/r['file'])==r['sha256']for r in members)
 print(json.dumps(dict(passed=True,path=str(out),bytes=out.stat().st_size,sha256=sha(out),files=6,README_sha256=sha(OWN/'README.md'))))
if __name__=='__main__':main()
