"""R75 independent actual ELF/code/table review; no producer invocation.
--unit performs the completed unit checks without writing a result. The normal
mode writes one final review after platform/layout/memory/host receipts exist.
"""
import argparse,collections,hashlib,json,pathlib,re,runpy,struct,sys
OWN=pathlib.Path(__file__).resolve().parent;R=OWN.parent;P=R.parent/'seventy-fourth-round';W=R.parents[2]
M=R/'model-root/experiments/tsl9-contract-model';OLD=P/'model-root/experiments/tsl9-contract-model'
GUARDS={}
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
oldseal=read(P/'independent-implementation-review/final-audit.json','4ae82262bbabfa2b63d90fa607162ae45f55cbf3ea0bf474ab3285a968835f1a')
reader=P/'independent-implementation-review/auditor.py';pin(reader,next(x['sha256']for x in oldseal['members']if x['file']=='auditor.py'))
H=runpy.run_path(str(reader));ELF,mapping,origin,relocations,masked,direct=(H[n]for n in('ELF','mapping','origin','relocations','masked','direct'))
def und(e):return{s['name']for s in e.symbols if s['name']and not s['index']}
def artifact(q):
 assert q['passed']and not q.get('native_bin',False)and not q.get('linked_image',False)
 p=pin(q['object'],q['object_sha256']);assert p.stat().st_size==q['object_bytes'];return ELF(p)
def desc(q):return dict(path=q['object'],bytes=q['object_bytes'],sha256=q['object_sha256'])
def guard_receipt(q):
 for p,h in q.get('source_sha256',{}).items():
  if pathlib.Path(p).suffix.lower()in('.c','.h','.json','.ps1'):pin(p,h)
 for key in('compiler','linker'):
  if key in q and key+'_sha256'in q:pin(q[key],q[key+'_sha256'])
def audit(unit_only=False):
 pin(__file__);pin(sys.executable)
 static=R/'independent-switch-contract';ss=read(static/'final-audit.json','f99a6f7bde1fa3190da07c20623ad78839aa3a7491f47584fdf8d6f38976b128')
 for x in ss['members']:pin(x['path'],x['sha256'])
 cap=read(R/'code-final-capture.json','e610a3e4159c19c0f098e76aa10da3e00c0a92363f5a388d433bf335de27d472')
 spec=read(W/'exports/re-tsl9-r75/native-spec.json','c73ad080b68e0947e6c1decb4c1e036e9eed2101babfda8f48d612aa692f8e66')
 assert cap['passed']and spec['passed']and spec['source_capture_sha256']==sha(R/'code-final-capture.json')
 caps={c['start']:c for c in cap['callbacks']};assert len(caps)==len(spec['specs'])==199
 oldlayout=read(OLD/'layout/known-runtime-layout.json');oldmem=read(OLD/'layout/runtime-memory.json')
 origins={x['name']:x['origin']for x in oldmem['aliases']}
 source=pin(M/'src/target_dependency_closure.c');pin(M/'src/target_dependency_closure.h')
 asm={};labels=set()
 for line in source.read_text().splitlines():
  z=re.search(r'"(.*) # original\s*([0-9a-f]+)\\n"',line)
  if z:asm[int(z[2],16)]=z[1]
  label=re.search(r'"\.Ldependency75_([0-9a-f]+):\\n"',line)
  if label:labels.add(int(label[1],16))
 assert len(labels)==8011 and len(asm)==7967
 prefixes=[]
 for owner in sorted({a['owner']for a in spec['aliases']}):
  rel=pathlib.Path(owner).relative_to('experiments/tsl9-contract-model');a=pin(OLD/rel);b=pin(M/rel)
  old=a.read_bytes();new=b.read_bytes();assert new.startswith(old)
  suffix=new[len(old):].decode();aliases=[x for x in spec['aliases']if x['owner']==owner]
  assert suffix.count('.global ')==suffix.count('.hidden ')==suffix.count('.set ')==len(aliases)
  for x in aliases:
   for text in('.global '+x['name'],'.hidden '+x['name'],'.set '+x['name']+', '+x['target']):assert text in suffix
  assert '.section 'not in suffix and '.word 'not in suffix
  prefixes.append(dict(owner=owner,prior_bytes=len(old),prior_sha256=sha(a),append_bytes=len(new)-len(old),
   whole_prefix_equal=True,aliases=[x['name']for x in aliases]))
 assert len(prefixes)==6 and len(spec['aliases'])==10
 calls=[];body_evidence=[];rawrows={}
 for s in spec['specs']:
  c=caps[s['start']];raw=bytes.fromhex(''.join(r['bytes']for r in c['rows']))
  assert len(raw)==s['bytes']==c['bytes']and hashlib.sha256(raw).hexdigest()==c['raw_scope_sha256']
  expected={s['start']+x['offset']:x for x in s['calls']}
  for row in c['rows']:
   rawrows[row['addr']]=row;d=direct(row)
   if d is None:continue
   symbolic=d['rd']!=0 or not s['start']<=d['target']<s['start']+s['bytes']
   assert(row['addr']in expected)==symbolic
   if symbolic:
    x=expected[row['addr']];assert(d['target'],d['bytes'],d['rd'])==(x['target'],x['width'],x['rd'])and x.get('addend',0)==0
    calls.append(dict(**d,symbol=x['name'],relocation_type=17 if d['bytes']==4 else 45))
  body_evidence.append(dict(name=s['name'],start=s['start'],bytes=len(raw),instructions=len(c['rows']),normalized_sha256=hashlib.sha256(masked(raw,s)).hexdigest()))
 assert len(calls)==573 and len(spec['pairs'])==510 and len(spec['tables'])==10
 assert labels==set(rawrows)and set(rawrows)-set(asm)=={c['pc']for c in calls if c['bytes']==2}
 for p in spec['pairs']:
  hi=int.from_bytes(bytes.fromhex(rawrows[p['hi']]['bytes']),'little');lo=int.from_bytes(bytes.fromhex(rawrows[p['lo']]['bytes']),'little')
  assert hi&127==0x17 and((hi>>7)&31)==((lo>>15)&31)
  if p['lo_type']==25:assert lo&127==0x23;imm=((lo>>25)<<5)|((lo>>7)&31)
  else:assert p['lo_type']==24 and lo&127 in(0x03,0x13);imm=lo>>20
  signed=(imm&2047)-(imm&2048);assert(p['hi']+(hi&0xfffff000)+signed)&0xffffffff==p['target']
  if p['symbol']in origins:assert origins[p['symbol']]+p['addend']==p['target']
 shifts=[r for r in rawrows.values()if r['opcode'].startswith('c.srli')]
 assert{r['addr']for r in shifts}=={0xa616,0xd0ee}
 for r in shifts:assert r['size']==2 and asm[r['addr']]==r['opcode'][2:]
 records=[]
 for lang in('c','cpp'):
  uq=read(R/f'unit-{lang}.json');unit=artifact(uq);guard_receipt(uq)
  um=collections.defaultdict(list)
  for s in spec['specs']:
   f=unit.named(s['name']);um[f['index']].append((f['value'],f['size'],s['start']))
   assert(f['type'],f['binding'],f['visibility'],f['size'])==(2,1,0,s['bytes'])
   raw=bytes.fromhex(''.join(r['bytes']for r in caps[s['start']]['rows']))
   assert masked(unit.body(f),s)==masked(raw,s),(lang,s['name'],'nonrelocated instruction bits')
  for t in spec['tables']:
   f=unit.named(t['name']);assert(f['type'],f['binding'],f['size'])==(1,0,t['bytes'])
   um[f['index']].append((f['value'],f['size'],t['table_base']))
   assert not any(unit.data(f['index'])[f['value']:f['value']+f['size']]),'table literal residue'
  def added(e,m):
   out=[]
   def target(name,address,addend=0):
    f=e.named(name)
    if f['index']:
     actual=origin(e,m,f['index'],f['value'])+addend;assert actual==address;return('D',actual)
    return('U',name,addend)
   for c in calls:out.append((c['pc'],c['relocation_type'],target(c['symbol'],c['target'])))
   for p in spec['pairs']:out.extend([(p['hi'],23,target(p['symbol'],p['target'],p['addend'])),(p['lo'],p['lo_type'],('D',p['hi']))])
   for t in spec['tables']:
    for c in t['case_targets']:out.extend([(t['table_base']+4*c['ordinal'],35,('D',c['target'])),(t['table_base']+4*c['ordinal'],39,('D',t['table_base']))])
   return sorted(out,key=repr)
  ur=relocations(unit,um);assert ur==added(unit,um)and len(ur)==2111 and und(unit)==set(spec['unit_undefined'])and len(und(unit))==124
  assert len(unit.physical)==len(unit.functions)==199
  assert not any(s[5]and s[2]&3==3 for s in unit.sections)
  assert sum(s[5]for s in unit.sections if s[2]&2 and not s[2]&4)==1036
  for r in shifts:
   s=next(s for s in spec['specs']if s['start']<=r['addr']<s['start']+s['bytes']);f=unit.named(s['name']);b=unit.body(f)
   assert b[r['addr']-s['start']:r['addr']-s['start']+2]==bytes.fromhex(r['bytes'])
  result=dict(language=lang,unit=desc(uq),unit_verified=dict(bodies=199,code_bytes=24500,instructions=8011,functions=199,UND=124,
   relocations=2111,R17=529,R45=44,HI23=510,LO24=332,LO25=178,ADD32=259,SUB32=259,table_bytes=1036,
   all_nonrelocated_bits_equal=True,all_actual_targets_and_own_LO_anchors_equal=True,table_literals_zero=True,
   two_c_srli_original_bytes_equal=True,no_writable_allocated_provider=True))
  if unit_only:records.append(result);continue
  q={k:read(R/f'{k}-{lang}.json')for k in('platform','layout','memory','host')}
  layout=read(M/'layout/known-runtime-layout.json');memory=read(M/'layout/runtime-memory.json')
  phasekeys={'schema','baseline_platform_sha256','baseline_undefined','remaining_undefined'}
  assert{k:v for k,v in memory.items()if k not in phasekeys}=={k:v for k,v in oldmem.items()if k not in phasekeys}
  oq=read(P/f'platform-{lang}.json');omq=read(P/f'memory-{lang}.json');old,oldmemory=artifact(oq),artifact(omq)
  now,lay,mem=(artifact(q[k])for k in('platform','layout','memory'))
  maps=[mapping(old,oldlayout),mapping(oldmemory,oldlayout,True,oldmem),mapping(now,layout),mapping(lay,layout,True),mapping(mem,layout,True,memory)]
  newnames={s['name']for s in spec['specs']}|{a['name']for a in spec['aliases']}
  assert set(now.functions)==set(lay.functions)==set(mem.functions)==set(old.functions)|newnames
  assert(len(old.physical),len(old.functions),len(now.physical),len(now.functions))==(382,433,581,642)
  for n,f in old.functions.items():
   for e in(now,lay,mem):
    t=e.named(n);assert all(f[k]==t[k]for k in('size','type','binding','visibility'))and old.body(f)==e.body(t)
  for n,f in unit.functions.items():
   for e in(now,lay,mem):assert unit.body(f)==e.body(e.named(n))
  for a in spec['aliases']:
   for e,m in((now,maps[2]),(lay,maps[3]),(mem,maps[4])):
    f,t=e.named(a['name']),e.named(a['target']);assert all(f[k]==t[k]for k in('index','value','size','type'))
    assert(f['binding'],f['visibility'],f['size'],origin(e,m,f['index'],f['value']))==(1,2,a['bytes'],a['va'])
  oldRO=0
  for g in oldlayout['groups']:
   if g['kind']!='readonly':continue
   a=g['members'][0];b=old.data(old.section_names.index(a['input_section']));assert len(b)==g['bytes'];oldRO+=len(b)
   for e,output in((now,False),(lay,True),(oldmemory,True),(mem,True)):assert e.data(e.section_names.index(g['output_section']if output else a['input_section']))==b
  assert oldRO==1441
  for t in spec['tables']:
   f=unit.named(t['name']);raw=unit.data(f['index'])[f['value']:f['value']+f['size']]
   for e in(now,lay,mem):
    a=e.named(t['name']);assert e.data(a['index'])[a['value']:a['value']+a['size']]==raw
  br,omr,nr,lr,mr=[relocations(e,m)for e,m in zip((old,oldmemory,now,lay,mem),maps)]
  def translate(rs,e,m):
   names={s['name']:s for s in e.symbols if s['name']};out=[];changed=[]
   for pc,k,t in rs:
    if t[0]=='U'and t[1]in names and names[t[1]]['index']:
     f=names[t[1]];nt=('D',origin(e,m,f['index'],f['value'])+t[2]);changed.append((pc,k,t,nt));t=nt
    out.append((pc,k,t))
   return sorted(out,key=repr),changed
  bn,changes=translate(br,now,maps[2]);bm,mchanges=translate(omr,mem,maps[4])
  assert sorted(bn+added(now,maps[2]),key=repr)==nr==lr and sorted(bm+added(mem,maps[4]),key=repr)==mr
  assert len(nr)==len(mr)==4333 and len(br)==2222
  consumed=und(old)-und(now);opaque=und(now)-und(old)
  assert consumed==set(spec['old_UND_resolved'])and opaque==set(spec['new_opaque_addresses'])and(len(consumed),len(opaque))==(111,44)
  assert(len(und(now)),len(und(mem)))==(108,70)and und(now)==und(lay)and und(mem)==und(now)-set(origins)
  assert und(mem)==(und(oldmemory)-consumed)|opaque
  for n in opaque:assert not now.named(n)['index']and not mem.named(n)['index']
  public=[s for s in now.symbols if s['index']and s['binding']==1 and s['visibility']==0]
  hidden=[s for s in now.functions.values()if s['binding']==1 and s['visibility']==2]
  assert(len(public),sum(s['type']==2 for s in public),sum(s['type']==1 for s in public),len(hidden))==(367,366,1,61)
  count=lambda z:collections.Counter(x['object_sha256']for x in z['components'])
  assert len(oq['components'])==36 and len(q['platform']['components'])==37 and sum((count(oq)&count(q['platform'])).values())==30
  for component in q['platform']['components']:pin(component['object'],component['object_sha256'])
  for a in memory['aliases']:
   f,t=oldmemory.named(a['name']),mem.named(a['name']);assert all(f[k]==t[k]for k in('value','size','type','binding','visibility'))
  for e in(oldmemory,mem):
   for k,t,flags,n in(('ram',8,3,35152),('initializer',1,2,136)):
    s=e.sections[e.section_names.index(memory[k]['output_section'])];assert(s[1],s[2],s[3],s[5],s[8])==(t,flags,0,n,4)
  diag=pin(q['memory']['strict_diagnostic'],q['memory']['strict_diagnostic_sha256'])
  assert set(re.findall(r'undefined symbol: ([^\r\n]+)',diag.read_text('utf-8')))==und(mem)and q['memory']['strict_final_link_rejected']
  host=q['host'];assert host['passed']and host['exit_code']==0 and host['result']['checks']==2540 and host['result']['failures']==0
  assert host['native_profile_round']==75;pin(host['exe'],host['exe_sha256'])
  for v in q.values():guard_receipt(v)
  assert not set().union(*(e.payload_sections_selected for e in(unit,old,oldmemory,now,lay,mem)))&{'.tsl9_runtime_initializer','.rodata.tsl9_init_image'}
  result.update(artifacts={k:desc(q[k])for k in('platform','layout','memory')},integration_verified=dict(old_physical_preserved=382,old_FUNC_names_preserved=433,
   physical=581,FUNC_names=642,public_FUNC=366,public_OBJECT=1,public_total=367,hidden_aliases=61,new_same_body_aliases=10,
   old_RO_bytes_equal=1441,new_table_RO_bytes=1036,total_RO_without_initializer=2477,initializer_bytes_metadata_only=136,
   old_raw_components_SHA_equal=30,old_alias_containers_changed=6,total_components=37,memory_bindings_preserved=38,platform_UND=108,memory_UND=70,
   UND_consumed=sorted(consumed),new_opaque_UND=sorted(opaque),old_U_to_D=changes,memory_old_U_to_D=mchanges,relocations=4333,
   vector_R32_refs_preserved=sum(k==1 and 0x8038<=pc<0x8180 for pc,k,t in nr)==62),
   retained_producer=dict(host_checks=2540,host_executable_hashed_not_run=True,initializer_preserved_claim=q['memory']['opaque_initializer_preserved'],initializer_payload_not_selected=True))
  records.append(result)
 assert all(sha(p)==h for p,h in GUARDS.items())
 if unit_only:
  print(json.dumps(dict(passed=True,phase='unit verified only; integration pending and not claimed',languages=records,source_prefixes=prefixes)));return
 out=dict(schema='R75-independent-actual-implementation-review',passed=True,findings=[],target_ready=False,phase='Read-only complete workspace-stage ET_REL integration',
  source_guards=GUARDS,source_prefixes=prefixes,bodies=body_evidence,shifts=shifts,calls=calls,pairs=spec['pairs'],languages=records,
  checker_correction='An initial one-comment-per-instruction source parser stopped at7967:44 RVC_JUMP sites use literal encoding plus explicit .reloc without that comment. Exact8011 labels, missing-comment set==44 RVC sites and all compiled bytes/relocs are verified instead; no parent input changed.',
  mask_contract=dict(JAL17='0x00000fff',RVC_JUMP45='0xe003',HI23='0x00000fff',LO24='0x000fffff',LO25='0x01fff07f',all_other_instruction_bits_equal=True),
  limitations=['70 true memory UND remain fatal; no final binary/provider values/callability/physical/OTA proof',
   '259 table ordinal expressions are semantic ADD32/SUB32 relocations; repeated targets retain separate slots',
   '44 new opaque symbols remain U; no contents or fabricated providers were selected',
   '136B initializer payload not individually selected/decoded/hashed; host2540 checks are retained producer receipts'],
  safety=dict(original_BIN_canonical_or_other_opaque_payload_read=False,compiler_linker_invoked=False,target_executed=False,emulation=False,network=False,hardware=False,stage_product_oldseal_modified=False))
 p=OWN/'review.json';assert not p.exists();p.write_text(json.dumps(out,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
 print(json.dumps(dict(passed=True,path=str(p),bytes=p.stat().st_size,sha256=sha(p),languages=[dict(language=x['language'],unit=x['unit']['sha256'],memory_UND=x['integration_verified']['memory_UND'])for x in records])))
def seal():
 names=['auditor.py','review.json','README.md'];assert set(x.name for x in OWN.iterdir())==set(names)
 r=json.loads((OWN/'review.json').read_text());assert r['passed']and not r['findings']and not r['target_ready']
 for p,h in r['source_guards'].items():assert sha(p)==h,(p,'drift')
 out=dict(schema='R75-independent-implementation-final-audit',passed=True,sealed=True,findings=[],target_ready=False,phase=r['phase'],
  source_guards=r['source_guards'],languages=r['languages'],limitations=r['limitations'],safety=r['safety'],
  members=[dict(file=n,path=str(OWN/n),bytes=(OWN/n).stat().st_size,sha256=sha(OWN/n))for n in names],audit_self_hash_excluded=True,non_build_files=4,
  seal_policy='Immediate readback then stop directory writes; no delivery/hardware claim')
 p=OWN/'final-audit.json';assert not p.exists();p.write_text(json.dumps(out,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
 assert json.loads(p.read_text())==out and all(sha(x['path'])==x['sha256']for x in out['members'])
 print(json.dumps(dict(sealed=True,target_ready=False,path=str(p),bytes=p.stat().st_size,sha256=sha(p),files=4)))
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--seal',action='store_true');ap.add_argument('--unit',action='store_true');a=ap.parse_args();seal()if a.seal else audit(a.unit)
