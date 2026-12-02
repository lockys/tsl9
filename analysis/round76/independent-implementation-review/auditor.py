"""R76 read-only native implementation review; never invokes a producer/target.

--unit writes bounded code-unit evidence. Final integration is added only after
actual admitted data/layout/platform receipts are provided by the parent.
"""
import argparse,collections,copy,hashlib,json,pathlib,re,runpy,struct,sys
OWN=pathlib.Path(__file__).resolve().parent;R=OWN.parent;P=R.parent/'seventy-fifth-round';W=R.parents[2]
M=R/'model-root/experiments/tsl9-contract-model';OLD=P/'model-root/experiments/tsl9-contract-model'
GUARDS={};HISTORICAL_BINDINGS=[]
def sha(p):
 h=hashlib.sha256()
 with pathlib.Path(p).open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def pin(p,h=None):
 p=pathlib.Path(p);actual=sha(p)
 if h is not None:assert actual==h,(str(p),actual,h)
 GUARDS[str(p)]=dict(bytes=p.stat().st_size,sha256=actual);return p
def read(p,h=None):return json.loads(pin(p,h).read_text('utf-8-sig'))
oldseal=read(P/'independent-implementation-review/final-audit.json','b19fc4e65f0542db4aa1c855daf5dc9c737ef9980d5d9e9da6927c61dde0651e')
reader=P/'independent-implementation-review/auditor.py';pin(reader,next(x['sha256']for x in oldseal['members']if x['file']=='auditor.py'))
H=runpy.run_path(str(reader));ELF,mapping,origin,relocations,masked,direct=(H[n]for n in('ELF','mapping','origin','relocations','masked','direct'))
def und(e):return{s['name']for s in e.symbols if s['name']and not s['index']}
def artifact(q):
 assert q['passed']and not q.get('native_bin',False)and not q.get('linked_image',False)
 p=pin(q['object'],q['object_sha256']);assert p.stat().st_size==q['object_bytes'];return ELF(p)
def desc(q):return dict(path=q['object'],bytes=q['object_bytes'],sha256=q['object_sha256'])
def guard_receipt(q,historical_code=False):
 for p,h in q.get('source_sha256',{}).items():
  pp=pathlib.Path(p)
  if historical_code and pp==M/'src/target_dependency_closure.c':
   b=pp.read_bytes()[:1063997];assert len(b)==1063997 and hashlib.sha256(b).hexdigest()==h=='af70f9c793de00828e7e4e3ace3794e0fbc9393faf142c4115f6e7a45a7b110c'
   HISTORICAL_BINDINGS.append(dict(producer_path=str(pp),binding='complete-current-source-prefix',bytes=len(b),sha256=h))
  elif historical_code and pp.name=='verify-target-dependency-closure-native.ps1':
   pre=pin(R/'prior-code-phase'/pp.name,h)
   HISTORICAL_BINDINGS.append(dict(producer_path=str(pp),binding='exact-pre-data-preimage',preimage_path=str(pre),bytes=pre.stat().st_size,sha256=h))
  else:pin(p,h)
 for key in('compiler','linker'):
  if key in q and key+'_sha256'in q:pin(q[key],q[key+'_sha256'])
def unit_map(e,spec):
 m=collections.defaultdict(list)
 for s in spec['specs']:
  f=e.named(s['name']);m[f['index']].append((f['value'],f['size'],s['start']))
 for t in spec['tables']:
  f=e.named(t['name']);m[f['index']].append((f['value'],f['size'],t['table_base']))
 return m
def expected_relocations(e,m,spec):
 out=[]
 def target(name,va,addend=0):
  f=e.named(name)
  if f['index']:
   actual=origin(e,m,f['index'],f['value'])+addend;assert actual==va,(name,actual,va)
   return('D',actual)
  return('U',name,addend)
 for s in spec['specs']:
  for c in s['calls']:out.append((s['start']+c['offset'],17 if c['width']==4 else 45,target(c['name'],c['target'],c.get('addend',0))))
  for p in s['pairs']:
   hi=s['start']+p['offset'];lo=s['start']+p['lo_offset']
   out.extend([(hi,23,target(p['symbol'],p['original_target'],p['addend'])),(lo,p['lo_type'],('D',hi))])
 for t in spec['tables']:
  for c in t['case_targets']:out.extend([(t['table_base']+4*c['ordinal'],35,('D',c['target'])),(t['table_base']+4*c['ordinal'],39,('D',t['table_base']))])
 return sorted(out,key=repr)
def translate(rs,e,m):
 names={s['name']:s for s in e.symbols if s['name']};out=[];changes=[]
 for pc,k,t in rs:
  if t[0]=='U'and t[1]in names and names[t[1]]['index']:
   f=names[t[1]];nt=('D',origin(e,m,f['index'],f['value'])+t[2]);changes.append((pc,k,t,nt));t=nt
  out.append((pc,k,t))
 return sorted(out,key=repr),changes
def without_defined(value):
 if isinstance(value,dict):return{k:without_defined(v)for k,v in value.items()if k!='defined'}
 if isinstance(value,list):return[without_defined(v)for v in value]
 return value
def branch_target(row):
 b=bytes.fromhex(row['bytes']);v=int.from_bytes(b,'little');pc=row['addr']
 if len(b)==4:
  assert v&127==0x63
  x=((v>>31)&1)<<12|((v>>7)&1)<<11|((v>>25)&63)<<5|((v>>8)&15)<<1
  x-=8192 if x&4096 else 0
 else:
  assert len(b)==2 and v&3==1 and v>>13 in(6,7)
  x=((v>>12)&1)<<8|((v>>5)&3)<<6|((v>>2)&1)<<5|((v>>10)&3)<<3|((v>>3)&3)<<1
  x-=512 if x&256 else 0
 return(pc+x)&0xffffffff
def cfg_check(body):
 rows={r['addr']:r for r in body['rows']};edges=set();external=[];conditions=0
 for pc,r in rows.items():
  nxt=pc+r['size'];d=direct(r)
  if d is not None:
   if d['rd']==0:
    if d['target']in rows:edges.add((pc,d['target']))
    else:external.append((pc,d['target'],'jmp',r['size']))
   else:
    assert nxt in rows;edges.add((pc,nxt));external.append((pc,d['target'],'call',r['size']))
  elif r['type']=='cjmp':
   target=branch_target(r);assert target==int(r['opcode'].split(',')[-1].strip(),16)
   assert target in rows and nxt in rows;edges.update(((pc,target),(pc,nxt)));conditions+=1
  elif r['opcode']=='ret':pass
  else:
   assert r['type']not in('ucall','ujmp')and nxt in rows
   edges.add((pc,nxt))
 assert edges=={tuple(x)for x in body['edges']}
 actual=sorted((x['pc'],x['target'],x['kind'],x['bytes'])for x in body['external'])
 assert actual==sorted(external)
 reached={body['start']};pending=[body['start']]
 while pending:
  a=pending.pop()
  for x,y in edges:
   if x==a and y not in reached:reached.add(y);pending.append(y)
 assert reached==set(rows)
 return dict(entry=body['start'],end_exclusive=body['end_exclusive'],instructions=len(rows),
             edges=len(edges),conditional_immediates_checked=conditions,all_rows_reachable_under_returning_call_abstraction=True)
def code_phase_spec():
 current=read(W/'exports/re-tsl9-r76/combined-native-spec.json','94e6be0f42f7b86f13203f7201e6e6184b136e7d029a4fe9751b12d6e9530b4e')
 before=copy.deepcopy(current)
 for k in('data_windows','data_groups','data_capture_sha256'):before.pop(k)
 own={x['name']for x in before['specs']}|{x['name']for x in before['tables']}|{x['name']for x in before['entry_aliases']}
 refs=set()
 for s in before['specs']:
  for x in s['calls']+s['pairs']:
   n=x.get('name',x.get('symbol'));x['defined']=n in own
   if n not in own:refs.add(n)
 before['unit_undefined']=sorted(refs)
 # Reconstruct exact producer bytes, including its Windows CRLF serialization.
 b=(json.dumps(before,indent=2)+'\n').replace('\n','\r\n').encode()
 h=hashlib.sha256(b).hexdigest();assert len(b)==556324 and h=='892eac7d30e0f985f52ec68492b0a1d855e5304eb258714c855437a13a3b6b6e'
 HISTORICAL_BINDINGS.append(dict(producer_path=str(W/'exports/re-tsl9-r76/combined-native-spec.json'),
    binding='deterministic-exact-pre-data-metadata-reconstruction',bytes=len(b),sha256=h,
    removed_data_keys=['data_windows','data_groups','data_capture_sha256'],
    active_defined_restored_to_original_unit_own_membership=True,unit_undefined=115,serialization='UTF-8/CRLF/indent2/trailing-newline'))
 return before,current

def audit_unit():
 pin(__file__);pin(sys.executable)
 cs=read(R/'independent-code-reference-contract/final-audit.json','3734fe51e4286a148bb72c015115adf2817fcde7fe2261b85ea525f619bfe68e')
 for x in cs['members']:pin(x['path'],x['sha256'])
 cap=read(R/'callback-closure-code.json','622fa6e478505a47fdb3b4af67c511b4a40373bdac9ddf2cec59f28f7220621c')
 oldcap=read(P/'code-final-capture.json','e610a3e4159c19c0f098e76aa10da3e00c0a92363f5a388d433bf335de27d472')
 ns=read(W/'exports/re-tsl9-r76/native-spec.json','374f00d28d59854206f075e59f65281c2e14eaae5c86915bbce9ea9a479e7e05')
 both,_=code_phase_spec()
 oldspec=read(W/'exports/re-tsl9-r75/native-spec.json','c73ad080b68e0947e6c1decb4c1e036e9eed2101babfda8f48d612aa692f8e66')
 assert cap['passed']and not any(cap[k]for k in('quarantined','stop_conditions','pending_entries'))
 assert ns['source_capture_sha256']==sha(R/'callback-closure-code.json')
 # Nested active-unit profiles may update U/D expectation, never operands.
 assert without_defined(both['specs'])==without_defined(oldspec['specs']+ns['specs'])
 assert both['pairs']==oldspec['pairs']+ns['pairs']
 assert both['tables']==oldspec['tables']and both['aliases']==oldspec['aliases']
 assert both['entry_aliases']==ns['entry_aliases']and both['new_code_plan_aliases']==ns['aliases']
 assert (len(ns['specs']),sum(s['bytes']for s in ns['specs']))==(37,2276)
 caps={x['start']:x for x in oldcap['callbacks']+cap['callbacks']};assert len(caps)==236
 seeds={x['entry']:x['old_symbol']for x in cap['seed_entries']};assert len(seeds)==27
 assert seeds=={x['va']:x['name']for x in ns['entry_aliases']}
 memory=read(OLD/'layout/runtime-memory.json');origins={x['name']:x['origin']for x in memory['aliases']}
 oldlayout=read(OLD/'layout/known-runtime-layout.json')
 oldranges={(x['original_va'],x['original_va']+x['bytes'])for g in oldlayout['groups']if g['kind']=='code'for x in g['members']}
 assert len(oldranges)==581
 newranges=[(x['start'],x['start']+x['bytes'])for x in ns['specs']]
 assert len(newranges)==37
 for i,(a,b)in enumerate(newranges):
  assert not any(a<y and x<b for x,y in oldranges)
  assert not any(a<y and x<b for x,y in newranges[:i])
 prefixes=[]
 for name in('target_dependency_closure.c','target_dependency_closure.h'):
  a=pin(OLD/'src'/name);b=pin(M/'src'/name);old=a.read_bytes();new=b.read_bytes();assert new.startswith(old)
  prefixes.append(dict(file=name,old_bytes=len(old),old_sha256=sha(a),new_bytes=len(new),new_sha256=sha(b),whole_prefix_equal=True))
 fa=pin(OLD/'src/target_feature_init.c');fb=pin(M/'src/target_feature_init.c','d94034eb0a5346d3739cd5d106a34c42715a7c96558eb2548fdb26fd4e4de6b0')
 before,after=fa.read_bytes(),fb.read_bytes();assert after.startswith(before)
 suffix_feature=after[len(before):].decode();assert len(after)-len(before)==282
 assert suffix_feature.count('.global ')==suffix_feature.count('.hidden ')==suffix_feature.count('.set ')==1
 a=ns['aliases'][0];assert a['name']=='tsl9_internal_r76_b060'and a['bytes']==18
 for text in('.global '+a['name'],'.hidden '+a['name'],'.set '+a['name']+', '+a['target']):assert text in suffix_feature
 initial_hash=hashlib.sha256(before[:4291]+after[len(before):]+before[4291:]).hexdigest()
 assert initial_hash=='3a1f39841fc012db39eef92eaefaa0c81e0ac845aa8478fb6d56bbf518f51c75'
 prefix_correction=dict(status='corrected-before-platform',file='target_feature_init.c',
     initial_bytes=28830,initial_sha256=initial_hash,insertion_offset=4291,
     original_complete_bytes=28548,corrected_bytes=28830,corrected_sha256=sha(fb),
     current_complete_R75_prefix_equal=True,append_bytes=282,
     initial_preimage_reproduced_by_inserting_the_same_alias_block=True,
     instruction_change_observed=False,code_unit_source_guards_affected=False)
 prefixes.append(dict(file='target_feature_init.c',old_bytes=len(before),old_sha256=sha(fa),
     new_bytes=len(after),new_sha256=sha(fb),whole_prefix_equal=True,append_only_alias=a['name']))
 source=(M/'src/target_dependency_closure.c').read_bytes()[:1063997].decode().replace('\r\n','\n')
 suffix=source[len((OLD/'src/target_dependency_closure.c').read_text()):]
 labels={int(x,16)for x in re.findall(r'"\.Lcallback76_([0-9a-f]+):\\n"',suffix)}
 asm={int(m[1],16):m[0]for m in re.findall(r'"(.*?) # original\s*([0-9a-f]+)\\n"',suffix)}
 newpcs={r['addr']for b in cap['callbacks']for r in b['rows']}
 assert labels==newpcs and len(labels)==738
 for a in ns['entry_aliases']:
  for text in('.global '+a['name'],'.hidden '+a['name'],'.set '+a['name']+', '+a['target']):assert text in suffix
 assert suffix.count('.global ')==suffix.count('.hidden ')==suffix.count('.set ')==27
 rawrows={};calls=[];bodies=[]
 cfg=[cfg_check(b)for b in cap['callbacks']]
 assert sum(x['conditional_immediates_checked']for x in cfg)==68
 for s in both['specs']:
  c=caps[s['start']];raw=bytes.fromhex(''.join(r['bytes']for r in c['rows']))
  assert len(raw)==s['bytes']==c['bytes']and len(c['rows'])==c['instructions']
  assert hashlib.sha256(raw).hexdigest()==c['raw_scope_sha256']
  assert [r['addr']for r in c['rows']]==list(_ for _ in _boundaries(c['rows'],s['start'],s['bytes']))
  expected={s['start']+x['offset']:x for x in s['calls']}
  for row in c['rows']:
   rawrows[row['addr']]=row;d=direct(row)
   if d is None:continue
   symbolic=d['rd']!=0 or not s['start']<=d['target']<s['start']+s['bytes']
   assert(row['addr']in expected)==symbolic
   if symbolic:
    x=expected[row['addr']];assert(d['target'],d['bytes'],d['rd'])==(x['target'],x['width'],x['rd'])and x.get('addend',0)==0
    calls.append(dict(**d,symbol=x['name'],new=s['start']in{b['start']for b in cap['callbacks']}))
  bodies.append(dict(name=s['name'],start=s['start'],bytes=len(raw),instructions=len(c['rows']),normalized_sha256=hashlib.sha256(masked(raw,s)).hexdigest()))
 for p in both['pairs']:
  hi=int.from_bytes(bytes.fromhex(rawrows[p['hi']]['bytes']),'little');lo=int.from_bytes(bytes.fromhex(rawrows[p['lo']]['bytes']),'little')
  assert hi&127==0x17 and((hi>>7)&31)==((lo>>15)&31)
  if p['lo_type']==25:assert lo&127==0x23;imm=((lo>>25)<<5)|((lo>>7)&31)
  else:assert p['lo_type']==24 and lo&127 in(0x03,0x13);imm=lo>>20
  signed=(imm&2047)-(imm&2048);assert(p['hi']+(hi&0xfffff000)+signed)&0xffffffff==p['target']
  if p['symbol']in origins:assert origins[p['symbol']]+p['addend']==p['target']
 nc=[c for c in calls if c['new']]
 assert len(nc)==88 and collections.Counter((c['bytes'],c['rd'])for c in nc)=={(4,1):66,(4,0):18,(2,1):1,(2,0):3}
 assert len(ns['pairs'])==85 and collections.Counter(p['lo_type']for p in ns['pairs'])=={24:62,25:23}
 records=[]
 for lang in('c','cpp'):
  q=read(R/f'code-unit-{lang}.json');e=artifact(q);guard_receipt(q,True);m=unit_map(e,both)
  oq=read(P/f'unit-{lang}.json');old=artifact(oq);om=unit_map(old,oldspec)
  opq=read(P/f'platform-{lang}.json');op=artifact(opq);opm=mapping(op,oldlayout)
  closure=[]
  for s in ns['specs']:
   for c in s['calls']:
    if c['target']in{n['start']for n in ns['specs']}:
     assert any(n['start']==c['target']and n['name']==c['name']for n in ns['specs'])
     role='new-direct-closure'
    else:
     alias=next((a for a in ns['aliases']if a['name']==c['name']),None)
     name=alias['target']if alias else c['name'];f=op.named(name)
     assert f['index']and f['type']==2
     assert origin(op,opm,f['index'],f['value'])==c['target']
     if alias:assert f['size']==alias['bytes']==18
     role='existing-body-via-new-hidden-alias'if alias else'existing-R75-definition'
    closure.append(dict(site=s['start']+c['offset'],target=c['target'],symbol=c['name'],role=role))
  assert len(closure)==88
  for s in both['specs']:
   f=e.named(s['name']);assert(f['type'],f['binding'],f['visibility'],f['size'])==(2,1,0,s['bytes'])
   raw=bytes.fromhex(''.join(r['bytes']for r in caps[s['start']]['rows']))
   assert masked(e.body(f),s)==masked(raw,s),(lang,s['name'])
   for item in s['calls']+s['pairs']:
    symbol=item.get('name',item.get('symbol'))
    assert bool(e.named(symbol)['index'])==item['defined'],(lang,s['name'],symbol,'active unit U/D schema')
  for n,f in old.functions.items():
   g=e.named(n);assert old.body(f)==e.body(g)and all(f[k]==g[k]for k in('size','type','binding','visibility'))
  for a in ns['entry_aliases']:
   f,t=e.named(a['name']),e.named(a['target'])
   assert all(f[k]==t[k]for k in('index','value','size','type'))
   assert(f['type'],f['binding'],f['visibility'],f['size'],origin(e,m,f['index'],f['value']))==(2,1,2,a['bytes'],a['va'])
  ro=0
  for t in both['tables']:
   f,o=e.named(t['name']),old.named(t['name']);assert(f['type'],f['binding'],f['size'])==(1,0,t['bytes'])
   b=e.data(f['index'])[f['value']:f['value']+f['size']];a=old.data(o['index'])[o['value']:o['value']+o['size']]
   assert b==a and not any(b);ro+=len(b)
  assert ro==1036 and not any(s[5]and s[2]&3==3 for s in e.sections)
  assert len(e.functions)==263 and len(e.physical)==236 and und(e)==set(both['unit_undefined'])and len(und(e))==115
  ur=relocations(e,m);assert ur==expected_relocations(e,m,both)and len(ur)==2369
  base,changes=translate(relocations(old,om),e,m)
  assert sorted(base+expected_relocations(e,m,dict(specs=ns['specs'],tables=[])),key=repr)==ur
  assert {c[2][1]for c in changes}==set(seeds.values())
  assert all(c[1]==23 and c[2][2]==0 for c in changes)
  assert len(changes)==53
  for c in changes:
   lo=next(p for p in oldspec['pairs']if p['hi']==c[0])
   assert (lo['lo'],lo['lo_type'],('D',lo['hi']))in ur
  records.append(dict(language=lang,artifact=desc(q),old_unit=desc(oq),physical_bodies=236,FUNC_names=263,
      public_FUNC=236,hidden_aliases=27,undefined=115,relocations=2369,old199body_bytes_preserved=True,
      new37body_masked_bytes_equal=True,old_RO1036_preserved=True,all_call_widths_rd_targets_exact=True,
      all_pair_types_signed_addends_targets_and_own_anchors_exact=True,entry_aliases_same_body=True,
      old_HI_U_to_D=changes,all53old_LO_own_anchors_preserved=True,direct_closure=closure))
 assert records[0]['artifact']['sha256']==records[1]['artifact']['sha256']=='b71288a660cd834c30208feab40fd665678a01817efded53c439ade0527c8f6b'
 return dict(schema='r76-independent-implementation-review/v1',passed=True,sealed=False,target_ready=False,
     phase='code-unit-only; integration/data not yet audited',findings=[],corrected_findings=[prefix_correction],
     new_code=dict(bodies=37,roots=27,descendants=10,bytes=2276,instructions=738,direct_edges=88,
                   JAL_rd1=66,JAL_rd0=18,RVC_rd1=1,RVC_rd0=3,HI23=85,LO24=62,LO25=23,new_relocations=258),
     prefixes=prefixes,entry_aliases=ns['entry_aliases'],code_bodies=bodies[-37:],CFG=cfg,calls=nc,
     placement=dict(old_physical_ranges=581,new_nonoverlapping_ranges=37,new_vs_old_code_overlap=False,
                    final_VMA_LMA_or_capacity_proved=False),
     pairs=ns['pairs'],records=records,input_guards=GUARDS.copy(),historical_bindings=HISTORICAL_BINDINGS.copy(),
     limitations=['Only retained capture and compiled ET_REL payloads at admitted code/known old tables selected.',
        'No new original carrier/canonical/data/ROM read, producer invocation, target execution/emulation/network/hardware.',
        'RO data admission, platform/layout/memory, compiled feature-init alias and final product are not yet claimed passed.',
        'Source-prefix equality and masked-byte/relocation equality prove reconstruction identity, not pointer provider, ROM ABI or hardware/OTA readiness.'])
def _boundaries(rows,start,size):
 pc=start
 for row in rows:
  assert row['addr']==pc and row['size']in(2,4)
  yield pc;pc+=row['size']
 assert pc==start+size
def audit_data_unit(base):
 scope=read(R/'data-window-scope.json');data=read(R/'data-window-capture.json')
 assert scope['passed']and data['passed']and data['proposal_sha256']==sha(R/'data-window-scope.json')
 assert data['only_declared_data_slices_selected']and not data['other_opaque_identity_ROM_payload_selected']
 assert (len(data['windows']),len(data['groups']),sum(g['bytes']for g in data['groups']))==(30,27,546)
 assert data['observed_or_requested_bytes']==545 and data['extra_numeric_address_carrier_prefix_bytes']==1
 before,current=code_phase_spec();assert current['data_windows']==data['windows']and current['data_groups']==data['groups']and current['data_capture_sha256']==sha(R/'data-window-capture.json')
 provided={x['name']for x in data['windows']};assert len(provided)==30
 for i,g in enumerate(data['groups']):
  assert g['end_exclusive']-g['start']==g['bytes']
  assert not any(g['start']<x['end_exclusive']and x['start']<g['end_exclusive']for x in data['groups'][:i])
 records=[]
 for lang in('c','cpp'):
  oq=read(R/f'code-unit-{lang}.json');old=artifact(oq);om=unit_map(old,before)
  q=read(R/f'unit-{lang}.json');e=artifact(q);guard_receipt(q);m=unit_map(e,current)
  for g in data['groups']:
   f=e.named(g['name']);assert(f['type'],f['binding'],f['size'])==(1,0,g['bytes'])
   sec=e.sections[f['index']];assert(sec[1],sec[2],sec[3],sec[5],sec[8])==(1,2,0,g['bytes'],4)
   b=e.data(f['index'])[f['value']:f['value']+f['size']]
   assert len(b)==g['bytes']and hashlib.sha256(b).hexdigest()==g['raw_sha256']
   m[f['index']].append((f['value'],f['size'],g['start']))
  for w in data['windows']:
   g=next(g for g in data['groups']if w['name']in g['members']);f=e.named(w['name'])
   assert(f['type'],f['binding'],f['visibility'],f['size'])==(1,1,0,w['end_exclusive']-w['original_point'])
   assert origin(e,m,f['index'],f['value'])==w['original_point']
   b=e.data(f['index']);off=e.named(g['name'])['value']+w['start']-g['start']
   assert hashlib.sha256(b[off:off+w['bytes']]).hexdigest()==w['raw_sha256']
  assert set(e.functions)==set(old.functions)
  for n,f in old.functions.items():
   t=e.named(n);assert old.body(f)==e.body(t)and all(f[k]==t[k]for k in('size','type','binding','visibility'))
  for t in before['tables']:
   f,o=e.named(t['name']),old.named(t['name']);assert e.data(f['index'])[f['value']:f['value']+f['size']]==old.data(o['index'])[o['value']:o['value']+o['size']]
  normal,changes=translate(relocations(old,om),e,m);actual=relocations(e,m)
  assert normal==actual==expected_relocations(e,m,current)and len(actual)==2369
  assert und(e)==und(old)-provided==set(current['unit_undefined'])and len(und(e))==103
  assert und(old)-und(e)==provided&und(old)and len(und(old)-und(e))==12
  assert all(x[2][1]in provided and x[1]==23 for x in changes)
  assert sum(s[5]for s in e.sections if s[2]&2 and not s[2]&4)==1582
  assert not any(s[5]and s[2]&3==3 for s in e.sections)
  public=[s for s in e.symbols if s['index']and s['binding']==1 and s['visibility']==0]
  assert collections.Counter(s['type']for s in public)=={2:236,1:30}
  records.append(dict(language=lang,artifact=desc(q),bodies=236,FUNC_names=263,public_FUNC=236,
       public_OBJECT=30,hidden_FUNC_aliases=27,relocations=2369,undefined=103,
       all_code_and_old_tables_exact_equal_to_pre_data_unit=True,
       admitted_groups=27,provider_views=30,new_readonly_bytes=546,old_readonly_bytes=1036,
       captured_group_hashes_and_provider_offsets_equal=True,no_allocated_writable_provider=True,
       no_new_relocations=True,data_HI_U_to_D=changes))
 assert records[0]['artifact']['sha256']==records[1]['artifact']['sha256']=='4255775174e9b5bdbc10eb710a1f925da1d45a0099535251acd1ab87da5d3c4f'
 base['data_unit']=dict(records=records,windows=data['windows'],groups=data['groups'],
      observed_or_requested_bytes=545,numeric_carrier_prefix_bytes=1,
      original_object_extents_or_ROM_count_units_proved=False,
      worker_selected_original_carrier_slices=False,comparison='compiled bytes vs exact admitted capture group/window hashes')
 base['phase']='code-and-bounded-data-unit; platform/layout/memory not yet audited'
 base['limitations']=[s for s in base['limitations']if not s.startswith('RO data admission')]
 base['limitations'].append('Thirty finite readonly provider views preserve admitted bytes and operands; they do not prove original allocation extents, unconditional bounds or resident-ROM argument units.')
 base['input_guards']=GUARDS.copy();base['historical_bindings']=HISTORICAL_BINDINGS.copy()
 return base
def audit_integration(base):
 ns=read(W/'exports/re-tsl9-r76/native-spec.json');_,spec=code_phase_spec()
 data=read(R/'data-window-capture.json');provided={x['name']for x in data['windows']}
 oldlayout=read(OLD/'layout/known-runtime-layout.json');oldmem=read(OLD/'layout/runtime-memory.json')
 layout=read(M/'layout/known-runtime-layout.json');memory=read(M/'layout/runtime-memory.json')
 phasekeys={'schema','baseline_platform_sha256','baseline_undefined','remaining_undefined'}
 assert{k:v for k,v in memory.items()if k not in phasekeys}=={k:v for k,v in oldmem.items()if k not in phasekeys}
 aliases={x['name']:x['origin']for x in memory['aliases']};assert len(aliases)==38
 newnames={x['name']for x in ns['specs']}|{x['name']for x in ns['entry_aliases']}|{x['name']for x in ns['aliases']}
 records=[]
 def component_map(q):
  out={}
  for c in q['components']:
   name=re.sub(r'-[0-9a-f]{32}\.o$','',pathlib.Path(c['object']).name)
   assert name not in out;out[name]=c
  return out
 for lang in('c','cpp'):
  q={k:read(R/f'{k}-{lang}.json')for k in('unit','platform','layout','memory','host')}
  oldq=read(P/f'platform-{lang}.json');oldmq=read(P/f'memory-{lang}.json')
  old,oldmemory=artifact(oldq),artifact(oldmq)
  unit,now,lay,mem=(artifact(q[k])for k in('unit','platform','layout','memory'))
  om=mapping(old,oldlayout);omm=mapping(oldmemory,oldlayout,True,oldmem)
  nm=mapping(now,layout);lm=mapping(lay,layout,True);mm=mapping(mem,layout,True,memory)
  assert set(now.functions)==set(lay.functions)==set(mem.functions)==set(old.functions)|newnames
  assert(len(old.physical),len(old.functions),len(now.physical),len(now.functions))==(581,642,618,707)
  for name,f in old.functions.items():
   for e in(now,lay,mem):
    t=e.named(name);assert all(f[k]==t[k]for k in('size','type','binding','visibility'))
    assert old.body(f)==e.body(t),(lang,name,'prior physical/alias body')
  for name,f in unit.functions.items():
   for e in(now,lay,mem):assert unit.body(f)==e.body(e.named(name))
  for a in ns['entry_aliases']+ns['aliases']:
   for e,m in((now,nm),(lay,lm),(mem,mm)):
    f,t=e.named(a['name']),e.named(a['target']);assert all(f[k]==t[k]for k in('index','value','size','type'))
    assert(f['type'],f['binding'],f['visibility'],f['size'],origin(e,m,f['index'],f['value']))==(2,1,2,a['bytes'],a['va'])
  old_ro=0
  for g in oldlayout['groups']:
   if g['kind']!='readonly':continue
   row=g['members'][0];b=old.data(old.section_names.index(row['input_section']));assert len(b)==g['bytes'];old_ro+=len(b)
   for e,output in((now,False),(lay,True),(oldmemory,True),(mem,True)):
    assert e.data(e.section_names.index(g['output_section']if output else row['input_section']))==b
  assert old_ro==2477
  for g in data['groups']:
   for e,output in((now,False),(lay,True),(mem,True)):
    name='.tsl9_ro_'+f"{g['start']:08x}"if output else g['input_section']
    i=e.section_names.index(name);b=e.data(i);assert len(b)==g['bytes']and hashlib.sha256(b).hexdigest()==g['raw_sha256']
  for w in data['windows']:
   for e,m in((now,nm),(lay,lm),(mem,mm)):
    f=e.named(w['name']);assert(f['type'],f['binding'],f['visibility'],f['size'])==(1,1,0,w['end_exclusive']-w['original_point'])
    assert origin(e,m,f['index'],f['value'])==w['original_point']
  br,omr=relocations(old,om),relocations(oldmemory,omm)
  nr,lr,mr=relocations(now,nm),relocations(lay,lm),relocations(mem,mm)
  bn,changes=translate(br,now,nm);bm,mchanges=translate(omr,mem,mm)
  added=dict(specs=ns['specs'],tables=[])
  assert sorted(bn+expected_relocations(now,nm,added),key=repr)==nr==lr
  assert sorted(bm+expected_relocations(mem,mm,added),key=repr)==mr
  assert len(nr)==len(mr)==4591 and len(br)==len(omr)==4333
  consumed={a['name']for a in ns['entry_aliases']}|provided;assert len(consumed)==57
  assert und(old)-und(now)==consumed and not und(now)-und(old)
  assert und(mem)==und(oldmemory)-consumed==und(now)-set(aliases)
  assert(len(und(now)),len(und(mem)))==(51,13)and und(now)==und(lay)
  assert und(mem)==set(data['remaining_data_names'])|{'__tsl9_rom_entry','__tsl9_stack_top'}
  assert not mem.named('__tsl9_rom_entry')['index']and not mem.named('__tsl9_stack_top')['index']
  public=[s for s in now.symbols if s['index']and s['binding']==1 and s['visibility']==0]
  hidden=[s for s in now.functions.values()if s['binding']==1 and s['visibility']==2]
  assert collections.Counter(s['type']for s in public)=={2:403,1:31}and len(hidden)==89
  oc,nc=component_map(oldq),component_map(q['platform']);assert len(oc)==len(nc)==37 and set(oc)==set(nc)
  changed={n for n in oc if oc[n]['object_sha256']!=nc[n]['object_sha256']}
  assert changed=={'target_dependency_closure','target_feature_init'}
  for c in q['platform']['components']:pin(c['object'],c['object_sha256'])
  for a in memory['aliases']:
   f,t=oldmemory.named(a['name']),mem.named(a['name'])
   assert all(f[k]==t[k]for k in('value','size','type','binding','visibility'))
  for e in(oldmemory,mem):
   for k,t,flags,n in(('ram',8,3,35152),('initializer',1,2,136)):
    s=e.sections[e.section_names.index(memory[k]['output_section'])]
    assert(s[1],s[2],s[3],s[5],s[8])==(t,flags,0,n,4)
  assert q['memory']['unit_sha256']==oldmq['unit_sha256']=='5fccceecfa6b8557d609c557eaa9917ab3c1bdeb262cca73634674ac1bd4943f'
  pin(q['memory']['unit_object'],q['memory']['unit_sha256'])
  assert q['memory']['initializer_sha256']==oldmq['initializer_sha256']
  diagnostic=pin(q['memory']['strict_diagnostic'],q['memory']['strict_diagnostic_sha256'])
  assert set(re.findall(r'undefined symbol: ([^\r\n]+)',diagnostic.read_text('utf-8')))==und(mem)
  assert q['memory']['strict_final_link_rejected']and q['memory']['strict_undefined_fatal']==13
  host=q['host'];assert host['passed']and host['exit_code']==0 and host['result']['checks']==2540 and host['result']['failures']==0
  assert host['native_profile_round']==76 and host['native_source_guards_checked']==108 and len(host['source_sha256'])==117
  pin(host['exe'],host['exe_sha256'])
  for receipt in q.values():guard_receipt(receipt)
  assert sum(k==1 and 0x8038<=pc<0x8180 for pc,k,t in nr)==62
  assert not set().union(*(e.payload_sections_selected for e in(unit,old,oldmemory,now,lay,mem)))&{'.tsl9_runtime_initializer','.rodata.tsl9_init_image'}
  records.append(dict(language=lang,artifacts={k:desc(q[k])for k in('unit','platform','layout','memory')},
    old_physical_preserved=581,old_FUNC_names_preserved=642,old_hidden_aliases_preserved=61,
    physical=618,FUNC_names=707,public_FUNC=403,public_OBJECT=31,public_total=434,hidden_aliases=89,
    new_code_aliases_same_body=28,old_RO_bytes_equal=2477,new_finite_RO_bytes=546,total_RO_without_initializer=3023,
    old_raw_components_SHA_equal=35,changed_raw_containers=sorted(changed),components=37,
    platform_UND=51,memory_UND=13,remaining_undefined=sorted(und(mem)),consumed_old_UND=sorted(consumed),
    old_U_to_D=changes,memory_old_U_to_D=mchanges,relocations=4591,vector_R32_refs_preserved=62,
    memory_aliases_preserved=38,opaque_memory_unit_whole_SHA_preserved=True,initializer_bytes_metadata_only=136,
    ram_NOBITS_bytes=35152,retained_host_result=dict(checks=2540,failures=0,native_profile=76),
    producer_only_evidence='Host executable was hashed and its actual receipt checked; this worker did not execute it.'))
 for k in('unit','platform','layout','memory'):
  assert records[0]['artifacts'][k]['sha256']==records[1]['artifacts'][k]['sha256']
 correction=pin(R/'VALIDATION-CORRECTION.md')
 base['integration']=dict(records=records,validation_correction_document=str(correction),
    non_native_renderer_failures_treated_as_historical_only=True,
    no_ROM_or_stack_binding_fabricated=True,strict_final_link_remains_rejected=True)
 base['phase']='frozen-R76-stage; independent compiled code/data/relocation audit; no destination verification claim'
 base['limitations']=[x for x in base['limitations']if 'platform/layout/memory not yet audited'not in x]
 base['limitations'].append('Stage receipts remain stage identities. Destination publishing/verification is performed separately by the parent.')
 base['input_guards']=GUARDS.copy();base['historical_bindings']=HISTORICAL_BINDINGS.copy()
 return base
def seal():
 report=read(OWN/'review.json');assert report['passed']and not report['target_ready']and not report['findings']and'integration'in report
 for p,row in report['input_guards'].items():assert pathlib.Path(p).stat().st_size==row['bytes']and sha(p)==row['sha256'],p
 # Historical C is an immutable prefix; original PS has an exact saved preimage.
 for row in report['historical_bindings']:
  if row['binding']=='complete-current-source-prefix':
   with pathlib.Path(row['producer_path']).open('rb')as f:b=f.read(row['bytes'])
   assert hashlib.sha256(b).hexdigest()==row['sha256']
  elif row['binding']=='exact-pre-data-preimage':assert sha(row['preimage_path'])==row['sha256']
 members=[]
 for name in('auditor.py','review.json','README.md'):
  p=OWN/name;members.append(dict(file=name,path=str(p),bytes=p.stat().st_size,sha256=sha(p)))
 result=dict(schema='r76-independent-implementation-seal/v1',sealed=True,passed=True,target_ready=False,
   findings=[],corrected_findings=report['corrected_findings'],phase=report['phase'],
   members=members,non_generated_files=4,no_self_hash=True,input_guards=report['input_guards'],
   historical_bindings=report['historical_bindings'],
   summary=dict(new_bodies=37,new_code_bytes=2276,new_instructions=738,new_code_relocations=258,
     finite_data_groups=27,finite_data_bytes=546,finite_provider_views=30,platform_components=37,
     physical_bodies=618,FUNC_names=707,public_FUNC=403,public_OBJECT=31,hidden_aliases=89,
     relocations=4591,platform_UND=51,memory_UND=13,target_or_original_executed=False))
 p=OWN/'final-audit.json';assert not p.exists();p.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 reread=json.loads(p.read_text());assert reread['sealed']and not reread['target_ready']
 for row in reread['members']:assert pathlib.Path(row['path']).stat().st_size==row['bytes']and sha(row['path'])==row['sha256']
 assert len(list(OWN.iterdir()))==4
 print(json.dumps(dict(sealed=True,files=4,bytes=p.stat().st_size,sha256=sha(p))))
def run():
 report=audit_unit();report=audit_data_unit(report)if ARGS.data or ARGS.full else report
 report=audit_integration(report)if ARGS.full else report
 p=OWN/('review.json'if ARGS.data or ARGS.full else'unit-review.json');p.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 print(json.dumps(dict(passed=True,phase=report['phase'],new=report['new_code'],unit=report['records'][0]['artifact'],review_bytes=p.stat().st_size,review_sha256=sha(p))))
if __name__=='__main__':
 parser=argparse.ArgumentParser()
 for flag in('--unit','--data','--full','--seal'):parser.add_argument(flag,action='store_true')
 ARGS=parser.parse_args();seal()if ARGS.seal else run()
