"""R77 finite-data preservation review. Metadata/code comparison only.

Does not invoke a compiler, producer, original/rebuilt target, emulator, network,
or hardware. Initializer content is never selected. Other retained RO is hashed.
"""
import collections,hashlib,json,pathlib,re,runpy,sys
OWN=pathlib.Path(__file__).resolve().parent;R=OWN.parent;P=R.parent/'seventy-sixth-round';W=R.parents[2]
M=R/'model-root/experiments/tsl9-contract-model';OLD=P/'model-root/experiments/tsl9-contract-model';GUARDS={}

def digest(b):return hashlib.sha256(b).hexdigest()
def sha(p):
 h=hashlib.sha256()
 with pathlib.Path(p).open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def pin(p,h=None):
 p=pathlib.Path(p).resolve();actual=sha(p)
 if h is not None:assert actual==h,(str(p),actual,h)
 GUARDS[str(p)]=dict(bytes=p.stat().st_size,sha256=actual);return p
def read(p,h=None):return json.loads(pin(p,h).read_text(encoding='utf-8-sig'))
def und(e):return{s['name']for s in e.symbols if s['name']and not s['index']}
def desc(q):return dict(path=q['object'],bytes=q['object_bytes'],sha256=q['object_sha256'])

def tools():
 seal=read(P/'independent-implementation-review/final-audit.json','4325c429b59541ca7cf353ff0f5058e719786c93f36dd923035c06fd4d5b8c69')
 p=P/'independent-implementation-review/auditor.py';pin(p,next(x['sha256']for x in seal['members']if x['file']=='auditor.py'))
 h=runpy.run_path(str(p))
 return{n:h[n]for n in('ELF','mapping','origin','relocations','translate','unit_map')}
def artifact(q,ELF):
 assert q['passed']and not q.get('native_bin',False)and not q.get('linked_image',False)
 p=pin(q['object'],q['object_sha256']);assert p.stat().st_size==q['object_bytes'];return ELF(p)
def producer_guards(q):
 for p,h in q.get('source_sha256',{}).items():pin(p,h)
 for k in('compiler','linker'):
  if k in q and k+'_sha256'in q:pin(q[k],q[k+'_sha256'])
def projection(e,c,output=False,memory=None):
 """Only present sections; permits using full-platform layout on a unit."""
 out=collections.defaultdict(list);names={s['name']:s for s in e.symbols if s['name']}
 for g in c['groups']:
  if g['kind']=='code':
   for row in g['members']:
    if row['name']not in e.functions:continue
    f=e.named(row['name']);assert f['size']==row['bytes'];out[f['index']].append((f['value'],f['size'],row['original_va']))
  else:
   row=g['members'][0];n=g['output_section']if output else row['input_section']
   if n in e.section_names:out[e.section_names.index(n)]=[(0,row['bytes'],row['original_va'])]
 if memory:
  for k in('ram','initializer'):
   row=memory[k];out[e.section_names.index(row['output_section'])]=[(0,row['bytes'],row['origin'])]
 return out
def component_map(q):
 out={}
 for c in q['components']:
  n=re.sub(r'-[0-9a-f]{32}\.o$','',pathlib.Path(c['object']).name);assert n not in out;out[n]=c
 return out
def source_ledger():
 def files(root):
  return{str(p.relative_to(root)):p for p in root.rglob('*')if p.suffix in('.c','.h')and
    not any(x.startswith(('build','native'))for x in p.relative_to(root).parts[:-1])}
 old,now=files(OLD),files(M);assert set(old)==set(now)and len(old)==174
 out=[]
 for n in sorted(old):
  a,b=pin(old[n]),pin(now[n]);x,y=a.read_bytes(),b.read_bytes()
  mode='whole-file-identical'
  if pathlib.Path(n).name=='target_dependency_closure.c':
   assert y.startswith(x)and len(y)>len(x);mode='complete-R76-prefix-plus-EOF-append'
  else:assert x==y,n
  out.append(dict(file=n,old_bytes=len(x),current_bytes=len(y),old_sha256=digest(x),current_sha256=digest(y),contract=mode))
 assert sum(x['contract']=='whole-file-identical'for x in out)==173
 return out
def body_preservation(old,now,om,nm,origin):
 assert set(old.functions)==set(now.functions)
 rows=[]
 for n,f in old.functions.items():
  t=now.named(n);assert all(f[k]==t[k]for k in('size','type','binding','visibility')),(n,'symbol metadata')
  assert old.body(f)==now.body(t),(n,'code bytes')
  a,b=origin(old,om,f['index'],f['value']),origin(now,nm,t['index'],t['value']);assert a==b
  rows.append(dict(name=n,original_va=a,bytes=f['size'],binding=f['binding'],visibility=f['visibility'],sha256=digest(old.body(f))))
 assert len(old.physical)==len(now.physical)
 return rows
def providers(e,m,cap,origin,output=False):
 result=[]
 for g in cap['groups']:
  n='.tsl9_ro_'+f"{g['start']:08x}"if output else g['input_section'];i=e.section_names.index(n);s=e.sections[i]
  assert s[1]==1 and s[2]&2 and not s[2]&5 and s[5]==432
  b=e.data(i);assert len(b)==g['bytes']and digest(b)==g['raw_sha256']
  assert not any(sx[1]==4 and sx[7]==i for sx in e.sections)
 for w in cap['windows']:
  f=e.named(w['name']);assert(f['type'],f['binding'],f['visibility'],f['size'])==(1,1,0,w['bytes'])
  assert origin(e,m,f['index'],f['value'])==w['start']
  g=cap['groups'][0];off=w['start']-g['start'];assert f['value']==off
  b=e.data(f['index'])[f['value']:f['value']+f['size']];assert digest(b)==w['raw_sha256']
  result.append(dict(name=w['name'],original_va=w['start'],offset=off,bytes=f['size'],sha256=digest(b)))
 assert not e.named('__tsl9_opaque_address_19d10')['index']
 return result
def old_ro_hashes(old,now,layout,output=False):
 out=[]
 for g in layout['groups']:
  if g['kind']!='readonly':continue
  n=g['output_section']if output else g['members'][0]['input_section'];oi=old.section_names.index(n);ni=now.section_names.index(n)
  a,b=old.sections[oi],now.sections[ni];assert(a[1],a[2],a[5],a[8])==(b[1],b[2],b[5],b[8])
  ah,bh=digest(old.data(oi)),digest(now.data(ni));assert ah==bh
  out.append(dict(section=n,bytes=a[5],sha256=ah))
 assert sum(x['bytes']for x in out)==3023
 return out
def allocated_sections(old,now,new_section):
 a={old.section_names[i]:i for i,s in enumerate(old.sections)if s[2]&2}
 b={now.section_names[i]:i for i,s in enumerate(now.sections)if s[2]&2}
 assert set(b)-set(a)=={new_section}and not set(a)-set(b)
 rows=[]
 for n,i in a.items():
  x,y=old.sections[i],now.sections[b[n]]
  assert all(x[k]==y[k]for k in(1,2,3,5,8,9)),(n,'old allocated-section metadata')
  h=None
  if x[2]&4:
   h=digest(old.data(i));assert h==digest(now.data(b[n]))
  rows.append(dict(section=n,type=x[1],flags=x[2],address=x[3],bytes=x[5],alignment=x[8],executable_sha256=h))
 return dict(count=len(rows),executable_sections=sum(bool(x['flags']&4)for x in rows),
   executable_bytes=sum(x['bytes']for x in rows if x['flags']&4),
   metadata_and_executable_contract_sha256=digest(json.dumps(sorted(rows,key=lambda x:x['section']),sort_keys=True).encode()),
   only_added_allocated_section=new_section)
def audit(final=False):
 GUARDS.clear();pin(__file__);pin(sys.executable);H=tools();ELF,origin,relocations=H['ELF'],H['origin'],H['relocations']
 cap=read(R/'lookup-window-capture.json');scope=read(R/'lookup-window-scope.json');pin(R/'SCOPE.md',cap['scope_sha256'])
 proposal=read(R/'independent-lookup-contract/proposal.json','205819854e73c8565bbae1db1dff52ba5924672f8f6b878ffd4e435e93402bac')
 read(R/'independent-lookup-contract/final-audit.json','f032667e1866b711f060b53bba3b8d351f108d1bee2e7ea858e8800af9287df2')
 assert cap['passed']and cap['provider_count']==2 and cap['disjoint_groups']==1 and cap['selected_bytes']==432
 assert not cap['original_object_extents_proved']and not cap['other_opaque_identity_ROM_payload_selected']and not cap['raw_values_printed']
 provided={x['name']for x in cap['windows']};assert provided==set(proposal['proposed_view']['provider_whitelist'][i]['name']for i in range(2))
 assert[(x['start'],x['end_exclusive'],x['bytes'])for x in cap['windows']]==[(0x19B70,0x19D10,416),(0x19CB0,0x19D20,112)]
 oldlayout=read(OLD/'layout/known-runtime-layout.json');layout=read(M/'layout/known-runtime-layout.json')
 oldmem=read(OLD/'layout/runtime-memory.json');memory=read(M/'layout/runtime-memory.json')
 og={g['output_section']:g for g in oldlayout['groups']};ng={g['output_section']:g for g in layout['groups']}
 assert set(ng)-set(og)=={'.tsl9_ro_00019b70'}and not set(og)-set(ng)
 assert all(ng[k]==v for k,v in og.items());assert ng['.tsl9_ro_00019b70']['bytes']==432
 assert layout['readonly_bytes']==oldlayout['readonly_bytes']+432==3455
 rows=source_ledger();records=[]
 for lang in('c','cpp'):
  q={k:read(R/f'{k}-{lang}.json')for k in(('unit','platform','layout','memory','host')if final else('unit','platform'))}
  oldq={k:read(P/f'{k}-{lang}.json')for k in('unit','platform','layout','memory')}
  el={k:artifact(v,ELF)for k,v in q.items()if k!='host'};oe={k:artifact(v,ELF)for k,v in oldq.items()}
  maps={k:projection(e,layout,k in('layout','memory'),memory if k=='memory'else None)for k,e in el.items()}
  omaps={k:projection(e,oldlayout,k in('layout','memory'),oldmem if k=='memory'else None)for k,e in oe.items()}
  details={}
  for k,e in el.items():
   old=oe[k];m,om=maps[k],omaps[k];bodies=body_preservation(old,e,om,m,origin)
   assert(len(old.functions),len(old.physical))==((263,236)if k=='unit'else(707,618))
   br,nr=relocations(old,om),relocations(e,m);tr,changes=H['translate'](br,e,m)
   assert tr==nr and len(br)==len(nr)==(2369 if k=='unit'else 4591)
   assert{a[2][1]for a in changes}==provided and len(changes)==2
   assert{(a[0],a[1],a[3][1])for a in changes}=={(0xC992,23,0x19B70),(0xCAB6,23,0x19CB0)}
   assert und(e)==und(old)-provided and not und(e)-und(old)
   pv=providers(e,m,cap,origin,k in('layout','memory'))
   expected=101 if k=='unit'else 11 if k=='memory'else 49
   assert len(und(e))==expected
   if k!='unit':
    ro=old_ro_hashes(old,e,oldlayout,k in('layout','memory'))
    assert sum(t==1 and 0x8038<=pc<0x8180 for pc,t,target in nr)==62
    vf,vt=old.named('__tsl9_vector_table'),e.named('__tsl9_vector_table')
    vb=old.data(vf['index'])[vf['value']:vf['value']+vf['size']]
    tb=e.data(vt['index'])[vt['value']:vt['value']+vt['size']]
    assert vf['size']==vt['size']==328 and vb==tb
    assert origin(e,m,vt['index'],vt['value'])==origin(old,om,vf['index'],vf['value'])==0x8038
    vector=dict(words=82,bytes=328,pointer_relocations=62,sha256=digest(tb))
   else:
    ro=[];vector=None
    assert q[k]['dependency_bodies']==oldq[k]['dependency_bodies']
    assert q[k]['callback_entry_aliases']==oldq[k]['callback_entry_aliases']
    assert q[k]['switch_tables']==oldq[k]['switch_tables']
   details[k]=dict(artifact=desc(q[k]),old_physical_preserved=len(old.physical),old_FUNC_names_preserved=len(old.functions),
      old_hidden_FUNC_aliases_preserved=sum(f['binding']==1 and f['visibility']==2 for f in old.functions.values()),
      body_and_original_VA_contract_sha256=digest(json.dumps(sorted(bodies,key=lambda x:x['name']),sort_keys=True).encode()),
      allocated_sections_preserved=allocated_sections(old,e,'.tsl9_ro_00019b70'if k in('layout','memory')else cap['groups'][0]['input_section']),
      vector=vector,old_RO_hashes=ro,providers=pv,relocations=len(nr),only_old_U_to_D=changes,remaining_UND=sorted(und(e)))
  assert len({details[k]['body_and_original_VA_contract_sha256']for k in details if k!='unit'})==1
  oc,nc=component_map(oldq['platform']),component_map(q['platform']);assert set(oc)==set(nc)and len(oc)==37
  changed={n for n in oc if oc[n]['object_sha256']!=nc[n]['object_sha256']};assert changed=={'target_dependency_closure'}
  for c in q['platform']['components']:pin(c['object'],c['object_sha256'])
  public=collections.Counter(s['type']for s in el['platform'].symbols if s['index']and s['binding']==1 and s['visibility']==0)
  assert public=={2:403,1:33}
  if final:
   e,old=el['memory'],oe['memory']
   assert memory['aliases']==oldmem['aliases']and len(memory['aliases'])==38
   for a in memory['aliases']:
    f,t=old.named(a['name']),e.named(a['name']);assert all(f[k]==t[k]for k in('value','size','type','binding','visibility'))
   assert q['memory']['unit_sha256']==oldq['memory']['unit_sha256'];pin(q['memory']['unit_object'],q['memory']['unit_sha256'])
   assert q['memory']['initializer_sha256']==oldq['memory']['initializer_sha256']
   for k,t,flags,n in(('ram',8,3,35152),('initializer',1,2,136)):
    a,b=old.sections[old.section_names.index(oldmem[k]['output_section'])],e.sections[e.section_names.index(memory[k]['output_section'])]
    assert(a[1],a[2],a[3],a[5],a[8])==(b[1],b[2],b[3],b[5],b[8])==(t,flags,0,n,4)
   assert q['memory']['strict_final_link_rejected']and q['memory']['strict_undefined_fatal']==11
   d=pin(q['memory']['strict_diagnostic'],q['memory']['strict_diagnostic_sha256'])
   assert set(re.findall(r'undefined symbol: ([^\r\n]+)',d.read_text()))==und(e)
   host=q['host'];assert host['passed']and host['exit_code']==0 and host['result']['failures']==0
   pin(host['exe'],host['exe_sha256'])
  for v in q.values():producer_guards(v)
  for e in list(el.values())+list(oe.values()):
   assert not e.payload_sections_selected&{'.tsl9_runtime_initializer','.rodata.tsl9_init_image'}
  records.append(dict(language=lang,details=details,components=37,old_raw_components_equal=36,changed_containers=sorted(changed),
    public_FUNC=403,public_OBJECT=33,public_total=436,retained_host_result=q.get('host',{}).get('result'),
    host_and_native_producers_not_executed_by_this_reviewer=True))
 for k in records[0]['details']:
  assert records[0]['details'][k]['artifact']['sha256']==records[1]['details'][k]['artifact']['sha256']
 return dict(schema='r77-independent-finite-data-preservation/v1',passed=True,target_ready=False,
   phase='R77 frozen stage; no destination or publication claim',final_integration=final,
   source_ledger=rows,records=records,new_group_bytes=432,new_providers=sorted(provided),
   no_new_code_functions_or_relocations=True,findings=[],
   limitations=['Retained producer equality and actual ELF/code/relocation checks are distinguished; no producer was rerun.',
     'Admitted432B compiled RO is hashed against capture. Other retained RO is hash-compared; initializer content is not selected.',
     'No original BIN/canonical/data extraction, target execution/emulation, compiler/linker, network or hardware was invoked.',
     'Finite read views do not establish original object allocations, physical/provider ABI, ROM callability, stack/IRQ or OTA compatibility.',
     'Strict final link remains rejected. Unresolved symbols and original19D10/other lookup conditions are not synthesized.'],input_guards=GUARDS.copy())
def save(final=False):
 assert not(OWN/'final-audit.json').exists();j=audit(final);p=OWN/'review.json';p.write_text(json.dumps(j,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 print(json.dumps(dict(passed=True,final_integration=final,bytes=p.stat().st_size,sha256=sha(p),languages=2)))
def seal():
 p=OWN/'review.json';j=json.loads(p.read_text());assert j['final_integration']and j==json.loads(json.dumps(audit(True)))
 members=[]
 for name in('auditor.py','review.json','README.md'):
  f=OWN/name;members.append(dict(file=name,path=str(f),bytes=f.stat().st_size,sha256=sha(f)))
 result=dict(schema='r77-independent-preservation-seal/v1',sealed=True,passed=True,target_ready=False,phase=j['phase'],findings=j['findings'],
    members=members,non_generated_files=4,no_self_hash=True,checker_exit_code=0,
    checker_invocation='auditor.py --final; auditor.py --seal (read-only metadata comparison; no producer invocation)',
    input_guards=j['input_guards'])
 f=OWN/'final-audit.json';assert not f.exists();f.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 for x in members:assert pathlib.Path(x['path']).stat().st_size==x['bytes']and sha(x['path'])==x['sha256']
 assert len(list(OWN.iterdir()))==4
 print(json.dumps(dict(sealed=True,files=4,bytes=f.stat().st_size,sha256=sha(f))))
if __name__=='__main__':
 if '--seal'in sys.argv:seal()
 else:save('--final'in sys.argv)
