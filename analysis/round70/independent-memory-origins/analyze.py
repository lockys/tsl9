"""R70 metadata-only numeric origins and allocated-layout feasibility.
No original BIN, canonical, initialized contents, ROM, UID or target reads/run.
Only retained ELF/receipt/layout metadata and existing reset source are read.
"""
import collections,hashlib,json,pathlib,runpy,sys
OWN=pathlib.Path(__file__).resolve().parent
W=pathlib.Path('C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea')
S=W/'apk-analysis/tsl9-function-hardware/sixty-ninth-round'
D=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9')
BASE=0x20004000;DATA_END=0x20004088;END=0x2000c950;LOAD=0x1a7e0;STACK=0x20010000
GUARDS={}
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def pin(p,expected=None):
 p=pathlib.Path(p);h=sha(p)
 if expected is not None:assert h==expected,(str(p),h)
 GUARDS[str(p)]=h;return p
def read(p,expected=None):return json.loads(pin(p,expected).read_text('utf-8-sig'))
def region(v):
 if BASE<=v<DATA_END:return 'DATA'
 if DATA_END<=v<END:return 'BSS'
 if v==END:return 'BSS-end-point'
 if v==STACK:return 'stack-top-observed-point'
 if v==0x40000:return 'ROM-handoff-observed-origin'
 if v==LOAD:return 'load-image-opaque-initializer-candidate'
 if v<0x20000000:return 'retained-image-code-or-opaque-address; physical-Flash-map-unproved'
 return 'unknown-outside-original-reset-window'

def main():
 pin(__file__);pin(sys.executable)
 for p in(W/'exports/re-tsl9-r69/audit-native.py',W/'exports/re-tsl9-r56/audit-native.py'):pin(p)
 U=runpy.run_path(str(W/'exports/re-tsl9-r69/audit-native.py'));ELF=U['ELF']
 manifest=read(D/'export-manifest.json','b504527664d4b119d5559c8b619a43fd91a408624dd6d7bd5e8587348eac6c03')
 assert(manifest['round'],len(manifest['files']),manifest['source_model_inputs'])==(69,389,259)
 verification=read(D/'verification-local.json','57d5ec96452a1233dddc581bdfdcc5684725401e368a8dbd4f54692a4a145ea5')
 assert verification['passed']and verification['product_manifest_sha256']==GUARDS[str(D/'export-manifest.json')]
 reset_path=D/'experiments/tsl9-contract-model/src/target_reset_fidelity.c'
 source=pin(reset_path).read_text('utf-8');lines=source.splitlines()
 required=['auipc gp, %pcrel_hi(__tsl9_data_start)','auipc sp, %pcrel_hi(__tsl9_stack_top)',
  'auipc a0, %pcrel_hi(__tsl9_data_load)','addi a2, gp, 136','lw t0, 0(a0)','sw t0, 0(a1)',
  'addi a0, gp, 136','auipc a1, %pcrel_hi(__tsl9_bss_end)','sw zero, 0(a0)',
  'bltu a1, a2, .Lreset65_18422','bltu a0, a1, .Lreset65_18442','jal zero, __tsl9_rom_entry']
 source_witness=[dict(source_file=str(reset_path),line=next(i+1 for i,x in enumerate(lines)if q in x),fragment=q)for q in required]
 assert(DATA_END-BASE,END-DATA_END,END-BASE)==(136,35016,35152)
 assert all(v%4==0 for v in(BASE,DATA_END,END,LOAD))
 contract=read(S/'model-root/experiments/tsl9-contract-model/layout/known-runtime-layout.json')
 assert read(D/'experiments/tsl9-contract-model/layout/known-runtime-layout.json')==contract
 codes=[r for g in contract['groups']if g['kind']=='code'for r in g['members']]
 assert len(codes)==284
 # Proposed new spans must not overlap the old retained placement groups.
 assert all(not(LOAD<g['original_va']+g['bytes']and g['original_va']<LOAD+136)for g in contract['groups'])
 assert all(not(BASE<g['original_va']+g['bytes']and g['original_va']<END)for g in contract['groups'])
 def parse(p,l):
  assert p['passed']and l['passed']and not p['native_bin']and not p['linked_image']
  e=ELF(pin(p['object'],p['object_sha256']));le=ELF(pin(l['object'],l['object_sha256']))
  assert len(e.physical)==len(le.physical)==284 and len(e.functions)==len(le.functions)==328
  assert len(p['components'])==34 and len(p['undefined_symbols'])==218 and p['relocations']==1830
  maps=[]
  for obj,output in((e,False),(le,True)):
   m=U['code_map'](obj,codes)
   for g in contract['groups']:
    if g['kind']=='readonly':
     r=g['members'][0];idx=obj.section_names.index(g['output_section']if output else r['input_section'])
     m[idx]=[(0,r['bytes'],r['original_va'])]
   maps.append(U['relocs'](obj,m))
  assert maps[0]==maps[1]and len(maps[0])==1830
  und=set(p['undefined_symbols']);assert und=={x['name']for x in e.symbols if not x['index']and x['name']}
  metadata={}
  for key,rs in p.items():
   if not(key.endswith('_bodies')and isinstance(rs,list)):continue
   for j,r in enumerate(rs):
    if not isinstance(r,dict)or'original_va'not in r:continue
    for k,q in enumerate(r.get('pc_relative_pairs',[])):
     if q['symbol']not in und:continue
     pc=r['original_va']+q['hi_offset'];t=23
     metadata[(pc,t)]=dict(symbol=q['symbol'],addend=q.get('addend',0),original_target=q['original_target'],
      kind='HI23/LO-own-anchor',HI_pc=pc,LO_pc=r['original_va']+q['lo_offset'],
      owner=r['name'],owner_va=r['original_va'],pointer=f'/{key}/{j}/pc_relative_pairs/{k}')
    for k,q in enumerate(r.get('symbolic_jumps',[])):
     if q['symbol']not in und:continue
     pc=r['original_va']+q['offset'];t=q.get('relocation_type',q.get('records',[{}])[0].get('type'))
     assert t==17
     metadata[(pc,t)]=dict(symbol=q['symbol'],addend=q.get('addend',0),original_target=q['original_target'],
      kind='direct-JAL17',pc=pc,owner=r['name'],owner_va=r['original_va'],pointer=f'/{key}/{j}/symbolic_jumps/{k}')
  gathered=collections.defaultdict(list)
  for pc,t,target in maps[0]:
   if target[0]!='U':continue
   assert(pc,t)in metadata,(hex(pc),t,target)
   q=metadata[(pc,t)];assert(q['symbol'],q['addend'])==(target[1],target[2])
   assert 0<=q['original_target']<=0xffffffff
   origin=q['original_target']-q['addend'];assert 0<=origin<=0xffffffff
   gathered[q['symbol']].append(dict(actual_original_pc=pc,actual_relocation_type=t,numeric_origin=origin,**q))
  assert set(gathered)==und
  result=[]
  for n,rs in sorted(gathered.items()):
   values={q['numeric_origin']for q in rs};assert len(values)==1,(n,values)
   origin=next(iter(values));rgn=region(origin);ram=BASE<=origin<=END
   disposition='RAM-section-relative-address-candidate'if ram else'conditional-opaque136B-load-object'if n=='__tsl9_data_load'else'must-remain-outside-this-provider'
   if ram:
    for q in rs:assert BASE<=q['original_target']<=END
   result.append(dict(symbol=n,numeric_origin=origin,region=rgn,HI_references=sum(q['kind']=='HI23/LO-own-anchor'for q in rs),
    references=rs,proposed_disposition=disposition,
    proposed_RAM_offset=origin-BASE if ram else None,
    proposed_symbol_type='OBJECT'if n=='__tsl9_data_start'else'NOTYPE'if ram else None,
    proposed_symbol_size=136 if n=='__tsl9_data_start'else 0 if ram else None,
    proposed_section_relative=ram,original_numeric_identity_is_not_allocation=True))
  all_refs=[q for rs in gathered.values()for q in rs]
  assert len(all_refs)==491 and collections.Counter(q['actual_relocation_type']for q in all_refs)=={23:245,17:246}
  hi_symbols=sum(q['HI_references']>0 for q in result);assert hi_symbols==70
  candidates=[r for r in result if r['proposed_disposition']=='RAM-section-relative-address-candidate'];assert len(candidates)==36
  assert collections.Counter(r['region']for r in candidates)=={'DATA':1,'BSS':34,'BSS-end-point':1}
  conditional=[r for r in result if r['proposed_disposition']=='conditional-opaque136B-load-object'];assert len(conditional)==1
  remaining=[r for r in result if r['proposed_disposition']=='must-remain-outside-this-provider'];assert len(remaining)==181
  assert next(r for r in result if r['symbol']=='__tsl9_stack_top')['proposed_disposition']=='must-remain-outside-this-provider'
  assert sum(s[5]for s in e.sections if s[2]&2 and not s[2]&5)==1441
  return dict(platform_object=dict(path=str(e.path),bytes=e.path.stat().st_size,sha256=sha(e.path)),
   layout_object=dict(path=str(le.path),bytes=le.path.stat().st_size,sha256=sha(le.path)),
   summaries=dict(UND=218,HI_symbols=70,HI_sites=245,direct_UND_sites=246,all_UND_sites=491,
    RAM_candidates=36,conditional_initializer=1,must_remain=181,HI_missing_symbols=148,origin_disagreements=0,unmapped_reference_sites=0),
   symbols=result)
 results=[]
 for lang in('c','cpp'):
  p=read(S/f'platform-{lang}.json');l=read(S/f'layout-green-{lang}.json');r=parse(p,l);r['language']=lang;results.append(r)
 assert results[0]['symbols']==results[1]['symbols']and results[0]['summaries']==results[1]['summaries']
 assert all(sha(p)==h for p,h in GUARDS.items())
 out=dict(schema='R70-independent-memory-numeric-origins',passed=True,
  baseline=dict(round=69,files=389,model_inputs=259,manifest_sha256=GUARDS[str(D/'export-manifest.json')],verification_sha256=GUARDS[str(D/'verification-local.json')]),
  sources_sha256=GUARDS,languages=results,
  original_arithmetic=dict(GP=BASE,DATA_start=BASE,DATA_end=DATA_END,DATA_load=LOAD,DATA_bytes=136,BSS_start=DATA_END,BSS_end=END,BSS_bytes=35016,total_RAM_candidate_bytes=35152,
   stack_top_observed_point=STACK,stack_capacity_or_allocation_proved=False,physical_RAM_capacity_proved=False),
  reset_source_witness=source_witness,
  candidate_spans_do_not_overlap_existing_known_placement_groups=True,
  no_actual_initializer_or_RAM_contents_read=True,
  limitations=['section-relative representation proves a proposed location, not typed object extent, hardware capacity, heap provisioning or pointer callability',
   'data_load requires an exact136B opaque initializer with separate immutable provenance; no content/provenance proof is made here',
   'data_start overlaps first136B of the single NOBITS RAM container intentionally; do not allocate a duplicate object',
   'bss_end is a zero-size one-past point, never an allocated byte',
   'stack_top is outside the candidate and stays an observed point only',
   'RAM0/4/8 are not supplied or initialized by this provider',
   'absolute placement, final relocation ranges, physical memory and resident-ROM ABI remain unproved'],
  safety=dict(new_original_BIN_or_canonical_or_initialized_or_UID_or_ROM_contents_read=False,compiled=False,linked=False,target_executed=False,
   emulated=False,network=False,hardware=False,product_parentstage_oldseal_or_helper_modified=False))
 path=OWN/'origins.json';assert not path.exists();path.write_text(json.dumps(out,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
 print(json.dumps(dict(passed=True,path=str(path),bytes=path.stat().st_size,sha256=sha(path),**results[0]['summaries'])))

if __name__=='__main__':main()
