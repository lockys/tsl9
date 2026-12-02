"""R74 actual implementation read-only audit. No compiler/linker/target run.
Opaque initializer section selection is rejected by the sealed ELF reader.
"""
import argparse,collections,hashlib,json,pathlib,re,runpy,struct,sys
OWN=pathlib.Path(__file__).resolve().parent;R=OWN.parent;P=R.parent/'seventy-third-round';W=R.parents[2]
M=R/'model-root/experiments/tsl9-contract-model';OLD=P/'model-root/experiments/tsl9-contract-model'
D=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9');GUARDS={}
def sha(p):
 h=hashlib.sha256()
 with pathlib.Path(p).open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def pin(p,expected=None):
 p=pathlib.Path(p);h=sha(p)
 if expected is not None:assert h==expected,(str(p),h,expected)
 GUARDS[str(p)]=h;return p
def read(p,h=None):return json.loads(pin(p,h).read_text('utf-8-sig'))
oldseal=read(P/'independent-implementation-review/final-audit.json','86a84d679e73ea7b93cb9875f499c2292ba46d9c2412a741ccd3532a6cf6f669')
oldreader=P/'independent-implementation-review/auditor.py'
pin(oldreader,next(x['sha256']for x in oldseal['members']if x['file']=='auditor.py'))
H=runpy.run_path(str(oldreader))  # definitions only, no previous producer/seal run
ELF,mapping,origin,relocations,masked,direct=(H[n]for n in('ELF','mapping','origin','relocations','masked','direct'))
def und(e):return{s['name']for s in e.symbols if s['name']and not s['index']}
def artifact(q):
 assert q['passed']and not q.get('native_bin',False)and not q.get('linked_image',False)
 p=pin(q['object'],q['object_sha256']);assert p.stat().st_size==q['object_bytes'];return ELF(p)
def receipt(q):return dict(path=q['object'],bytes=q['object_bytes'],sha256=q['object_sha256'])
def audit():
 pin(__file__);pin(sys.executable)
 static=R/'independent-code-contract';ss=read(static/'final-audit.json','fcdbbd12c542d9d5aeae54acd0948b0235b135208c0f74dab1eb908444455733')
 for x in ss['members']:pin(x['path'],x['sha256'])
 static_evidence=read(static/'evidence.json');assert static_evidence['passed']and not static_evidence['target_ready']
 prior=read(R/'prior-product/export-manifest.json','7956f1cc337a2fb23bbb9a1e77f3abafd4fc8a56c667973536573fe628b77d37')
 assert(prior['round'],len(prior['files']),prior['source_model_inputs'])==(73,409,267)
 spec=read(W/'exports/re-tsl9-r74/native-spec.json');cap=read(R/'callback-proven-closure-code.json','9b87024c91e94091749cff840182a0baffb8e40ee3dd7b56c813afec8ee28bbb')
 assert cap['passed']and not cap['pending_entries']and not cap['stop_conditions']and spec['aliases']==[]
 caps={x['start']:x for x in cap['callbacks']};assert len(caps)==len(spec['specs'])==66
 layout=read(M/'layout/known-runtime-layout.json');ol=read(OLD/'layout/known-runtime-layout.json')
 memory=read(M/'layout/runtime-memory.json');om=read(OLD/'layout/runtime-memory.json')
 phasekeys={'schema','baseline_platform_sha256','baseline_undefined','remaining_undefined'}
 assert{k:v for k,v in memory.items()if k not in phasekeys}=={k:v for k,v in om.items()if k not in phasekeys}
 assert len(memory['aliases'])==38
 origins={x['name']:x['origin']for x in memory['aliases']}
 # Every previous C/H product member remains byte-for-byte identical.
 preserved=[]
 for x in prior['files']:
  prefix='experiments/tsl9-contract-model/'
  if x['file'].startswith(prefix)and pathlib.Path(x['file']).suffix.lower()in('.c','.h'):
   p=pin(M/x['file'][len(prefix):],x['sha256']);assert p.stat().st_size==x['bytes']
   preserved.append(dict(file=x['file'],bytes=x['bytes'],sha256=x['sha256']))
 assert len(preserved)==170
 pin(M/'src/target_settings_accessors.c');pin(M/'src/target_settings_accessors.h')
 parent=read(R/'native-stage-audit.json');assert parent['passed']and not parent['native_bin']
 calls=[];pairs=spec['pairs'];body_evidence=[]
 for s in spec['specs']:
  c=caps[s['start']];raw=bytes.fromhex(''.join(x['bytes']for x in c['rows']))
  assert len(raw)==c['bytes']==s['bytes']and hashlib.sha256(raw).hexdigest()==c['raw_scope_sha256']
  expected={s['start']+x['offset']:x for x in s['calls']}
  for row in c['rows']:
   d=direct(row)
   if d is None:continue
   symbolic=d['rd']!=0 or not s['start']<=d['target']<s['start']+s['bytes']
   assert(row['addr']in expected)==symbolic
   if symbolic:
    x=expected[row['addr']];assert(d['target'],d['bytes'],d['rd'])==(x['target'],x['width'],x['rd'])
    calls.append(dict(**d,symbol=x['name'],relocation_type=17 if d['bytes']==4 else 45))
  body_evidence.append(dict(name=s['name'],original_va=s['start'],bytes=len(raw),instructions=len(c['rows']),
   normalized_sha256=hashlib.sha256(masked(raw,s)).hexdigest()))
 assert len(calls)==71 and len(pairs)==101
 assert sum(c['relocation_type']==45 and c['rd']==0 for c in calls)==1
 assert sum(p['lo_type']==25 for p in pairs)==13 and sum(p['lo_type']==24 for p in pairs)==88
 staticpairs={(p['hi'],p['lo']):p for p in static_evidence['pairs']}
 for p in pairs:
  sp=staticpairs[p['hi'],p['lo']];assert(p['target'],p['lo_type'])==(sp['target'],sp['lo_type'])
  if p['symbol']in origins:assert origins[p['symbol']]+p['addend']==p['target']
 ramanchors={p['symbol']for p in pairs if 0x20000000<=p['target']<0x30000000}
 assert len(ramanchors)==15 and ramanchors<=set(origins)
 records=[]
 for lang in('c','cpp'):
  q={k:read(R/f'{k}-{lang}.json')for k in('unit','platform','layout','memory','host')}
  oq=read(P/f'platform-{lang}.json');omq=read(P/f'memory-{lang}.json')
  old,oldmem=artifact(oq),artifact(omq);unit,now,lay,mem=(artifact(q[k])for k in('unit','platform','layout','memory'))
  maps=[mapping(old,ol),mapping(oldmem,ol,True,om),mapping(now,layout),mapping(lay,layout,True),mapping(mem,layout,True,memory)]
  um=collections.defaultdict(list)
  for s in spec['specs']:
   f=unit.named(s['name']);um[f['index']].append((f['value'],f['size'],s['start']))
   raw=bytes.fromhex(''.join(x['bytes']for x in caps[s['start']]['rows']))
   for e in(unit,now,lay,mem):
    t=e.named(s['name']);assert(t['size'],t['type'],t['binding'],t['visibility'])==(s['bytes'],2,1,0)
    assert masked(e.body(t),s)==masked(raw,s),(lang,s['name'],'nonrelocated bits')
  def added(e,m):
   out=[]
   def target(name,address,addend=0):
    f=e.named(name)
    if f['index']:
     actual=origin(e,m,f['index'],f['value'])+addend;assert actual==address;return('D',actual)
    return('U',name,addend)
   for c in calls:out.append((c['pc'],c['relocation_type'],target(c['symbol'],c['target'])))
   for p in pairs:out.extend([(p['hi'],23,target(p['symbol'],p['target'],p['addend'])),(p['lo'],p['lo_type'],('D',p['hi']))])
   return sorted(out,key=repr)
  ur=relocations(unit,um);assert ur==added(unit,um)and len(ur)==273 and len(und(unit))==30
  assert not any(s[5]and s[2]&2 and not s[2]&4 for s in unit.sections),'new unit allocated non-code provider/data'
  newnames={s['name']for s in spec['specs']}
  assert len(old.physical)==316 and len(old.functions)==367
  assert set(now.functions)==set(lay.functions)==set(mem.functions)==set(old.functions)|newnames
  assert len(now.physical)==len(lay.physical)==len(mem.physical)==382 and len(now.functions)==433
  for n,f in old.functions.items():
   for e in(now,lay,mem):
    t=e.named(n);assert all(f[k]==t[k]for k in('size','type','binding','visibility'))and old.body(f)==e.body(t),(lang,n,'old body')
  public=[s for s in now.symbols if s['index']and s['binding']==1 and s['visibility']==0]
  assert len(public)==168 and sum(s['type']==2 for s in public)==167 and sum(s['type']==1 for s in public)==1
  assert next(s for s in public if s['type']==1)['name']=='__tsl9_vector_table'
  hidden=[s for s in now.functions.values()if s['binding']==1 and s['visibility']==2];assert len(hidden)==51
  count=lambda a:collections.Counter(x['object_sha256']for x in a['components'])
  assert len(oq['components'])==35 and len(q['platform']['components'])==36
  assert sum((count(oq)&count(q['platform'])).values())==35
  for component in q['platform']['components']:pin(component['object'],component['object_sha256'])
  ro=0
  for g in ol['groups']:
   if g['kind']!='readonly':continue
   member=g['members'][0];data=old.data(old.section_names.index(member['input_section']));assert len(data)==g['bytes'];ro+=len(data)
   for e,output in((now,False),(lay,True),(oldmem,True),(mem,True)):
    assert e.data(e.section_names.index(g['output_section']if output else member['input_section']))==data
  assert ro==1441
  br,omr,nr,lr,mr=[relocations(e,m)for e,m in zip((old,oldmem,now,lay,mem),maps)]
  def translate(rs,e,m):
   names={s['name']:s for s in e.symbols if s['name']};out=[];changes=[]
   for pc,t,v in rs:
    if v[0]=='U'and v[1]in names and names[v[1]]['index']:
     s=names[v[1]];nv=('D',origin(e,m,s['index'],s['value'])+v[2]);changes.append((pc,t,v,nv));v=nv
    out.append((pc,t,v))
   return sorted(out,key=repr),changes
  tn,changes=translate(br,now,maps[2]);tm,mchanges=translate(omr,mem,maps[4])
  assert sorted(tn+added(now,maps[2]),key=repr)==nr==lr
  assert sorted(tm+added(mem,maps[4]),key=repr)==mr
  assert len(nr)==len(mr)==2222 and len(br)==len(omr)==1949
  consumed=und(old)&newnames;opaque=und(now)-und(old)
  assert len(consumed)==31 and len(opaque)==4 and und(now)==(und(old)-consumed)|opaque
  assert opaque=={'tsl9_runtime_unported_d69a','tsl9_runtime_unported_f384','tsl9_runtime_unported_f42c','__tsl9_const_1a7d0'}
  assert und(mem)==(und(oldmem)-consumed)|opaque and len(und(now))==175 and len(und(mem))==137
  assert und(now)==und(lay)and und(mem)==und(now)-set(origins)
  for name in opaque:assert not now.named(name)['index']and not mem.named(name)['index']
  for a in memory['aliases']:
   s,t=oldmem.named(a['name']),mem.named(a['name']);assert all(s[k]==t[k]for k in('value','size','type','binding','visibility'))
   idx=mem.section_names.index(memory[a['section']]['output_section']);assert(t['index'],t['value'],t['size'],t['type'])==(idx,a['offset'],a['bytes'],a['type'])
  for e in(oldmem,mem):
   for k,t,fl,n in(('ram',8,3,35152),('initializer',1,2,136)):
    s=e.sections[e.section_names.index(memory[k]['output_section'])];assert(s[1],s[2],s[3],s[5],s[8])==(t,fl,0,n,4)
  diag=pin(q['memory']['strict_diagnostic'],q['memory']['strict_diagnostic_sha256'])
  assert set(re.findall(r'undefined symbol: ([^\r\n]+)',diag.read_text('utf-8')))==und(mem)
  assert q['memory']['strict_final_link_rejected']and not q['memory']['stack_top_bound']
  host=q['host'];assert host['passed']and host['exit_code']==0 and host['result']['checks']==2540 and host['result']['failures']==0
  assert host['native_profile_round']==74 and host['native_source_guards_checked']==100 and len(host['source_sha256'])==109
  pin(host['exe'],host['exe_sha256'])
  for v in q.values():
   for p,h in v.get('source_sha256',{}).items():
    if pathlib.Path(p).suffix.lower()in('.c','.h','.ps1','.json'):pin(p,h)
  assert layout['code_entries']==382 and layout['code_function_names']==433 and layout['undefined']==175 and layout['relocations']==2222
  assert memory['baseline_undefined']==175 and memory['remaining_undefined']==137
  pr=next(x for x in parent['results']if x['language']==lang)
  for k in('unit','platform','layout','memory'):
   assert(pr[k+'_bytes'],pr[k+'_sha256'])==(q[k]['object_bytes'],q[k]['object_sha256'])
  assert(pr['physical'],pr['FUNC_names'],pr['public'],pr['hidden'],pr['components'],pr['platform_UND'],pr['memory_UND'],pr['relocations'])==(382,433,168,51,36,175,137,2222)
  assert set(pr['old_UND_consumed'])==consumed and set(pr['new_opaque_address_UND'])==opaque
  selected=set().union(*(e.payload_sections_selected for e in(old,oldmem,unit,now,lay,mem)))
  assert not selected&{'.tsl9_runtime_initializer','.rodata.tsl9_init_image'}
  records.append(dict(language=lang,artifacts={k:receipt(q[k])for k in('unit','platform','layout','memory')},
   independent=dict(new_bodies=66,new_code_bytes=3400,new_original_instructions=1124,old_physical_preserved=316,old_FUNC_names_preserved=367,
    physical=382,FUNC_names=433,public_FUNC=167,public_OBJECT=1,public_total=168,hidden_aliases_preserved=51,new_aliases=0,
    old_RO_bytes_equal=1441,initializer_bytes_metadata_only=136,initializer_payload_selected=False,old_RAW_components_SHA_preserved=35,total_components=36,
    unit_UND=30,unit_relocations=273,R17_rd1=50,R17_rd0=20,R45_rd0=1,HI23=101,LO24_I=88,LO25_S=13,
    platform_UND=175,memory_UND=137,relocations=2222,memory_bindings_preserved=38,numeric_RAM_anchors=15,
    old_U_to_D=changes,memory_old_U_to_D=mchanges,UND_consumed=sorted(consumed),new_opaque_address_UND=sorted(opaque),
    vector82_R32_62_preserved=sum(t==1 and 0x8038<=pc<0x8180 for pc,t,v in nr)==62,
    strict_final_diagnostic_matches_actual_UND=True,no_new_unit_RO_or_writable_allocated_data=True),
   retained_producer=dict(host_checks=2540,host_executable_hashed_not_executed=True,native_profile_round=74,native_guards=100,total_host_guards=109,
    initializer_payload_preservation_claim=q['memory']['opaque_initializer_preserved'],initializer_equality_not_independently_selected=True)))
 assert all(sha(p)==h for p,h in GUARDS.items())
 out=dict(schema='R74-independent-actual-implementation-review',passed=True,findings=[],target_ready=False,
  phase='Fixed workspace-stage actual ET_REL; historical R73 409/267 producer identity remains exact',
  historical_baseline=dict(round=73,files=409,inputs=267,manifest_sha256='7956f1cc337a2fb23bbb9a1e77f3abafd4fc8a56c667973536573fe628b77d37'),
  source_guards=GUARDS,old_C_H_preserved=preserved,body_evidence=body_evidence,pairs=pairs,calls=calls,languages=records,
  mask_contract=dict(JAL17='0x00000fff',C_J45='0xe003',HI23='0x00000fff',LO24_I='0x000fffff',LO25_S='0x01fff07f',all_other_bits_equal=True),
  limits=['137 actual memory UND remain fatal; no final BIN, resident ROM ABI/callback execution or physical readiness',
   '15 existing zero-size RAM anchors plus signed addends prove numeric identity only, not extent/allocation/type/provider contents',
   '136B initializer payload was never individually selected, decoded or hashed; only retained metadata/whole-artifact identities',
   'Host results and producer behavior are retained receipts, not rerun by this worker'],
  safety=dict(new_original_BIN_canonical_or_data_payload_read=False,compiler_linker_invoked=False,target_executed=False,
   emulation=False,network=False,hardware=False,product_parentstage_oldseal_or_helpers_modified=False))
 p=OWN/'review.json';assert not p.exists();p.write_text(json.dumps(out,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
 print(json.dumps(dict(passed=True,path=str(p),bytes=p.stat().st_size,sha256=sha(p),old_C_H=len(preserved),languages=[dict(language=x['language'],physical=x['independent']['physical'],FUNC=x['independent']['FUNC_names'],UND=x['independent']['memory_UND'],old_U_to_D=len(x['independent']['old_U_to_D']))for x in records])))
def seal():
 names=['auditor.py','review.json','README.md'];assert set(x.name for x in OWN.iterdir())==set(names)
 r=json.loads((OWN/'review.json').read_text());assert r['passed']and not r['target_ready']and not r['findings']
 for p,h in r['source_guards'].items():assert sha(p)==h,(p,'guard drift')
 live=read(D/'export-manifest.json');snapshot=dict(round=live['round'],files=len(live['files']),inputs=live['source_model_inputs'],manifest_sha256=sha(D/'export-manifest.json'),delivery_verified_by_this_worker=False)
 out=dict(schema='R74-independent-implementation-final-audit',passed=True,sealed=True,findings=[],target_ready=False,phase=r['phase'],historical_baseline=r['historical_baseline'],live_product_snapshot=snapshot,
  members=[dict(file=n,path=str(OWN/n),bytes=(OWN/n).stat().st_size,sha256=sha(OWN/n))for n in names],
  source_guards=r['source_guards'],languages=r['languages'],mask_contract=r['mask_contract'],limitations=r['limits'],safety=r['safety'],
  code_contract_seal_unchanged=True,non_build_files=4,seal_policy='Immediate readback then stop directory writes')
 p=OWN/'final-audit.json';assert not p.exists();p.write_text(json.dumps(out,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
 assert json.loads(p.read_text())==out and all(sha(x['path'])==x['sha256']for x in out['members'])
 print(json.dumps(dict(sealed=True,target_ready=False,path=str(p),bytes=p.stat().st_size,sha256=sha(p),files=4,snapshot=snapshot)))
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--seal',action='store_true');a=ap.parse_args();seal()if a.seal else audit()
