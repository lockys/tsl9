"""R71 retained-ELF/source audit; no compiler, target or original carrier access."""
from pathlib import Path
from collections import Counter
import hashlib
import importlib.util
import json
import re
import sys

HERE=Path(__file__).resolve().parent;R=HERE.parent;W=R.parent
P=R/'model-root/experiments/tsl9-contract-model';P70=W/'seventieth-round/model-root/experiments/tsl9-contract-model'
R70=W/'seventieth-round';D=Path('C:/Users/locky/Documents/projects/re-tsl9')
NAME='tsl9_runtime_unported_aeec';BASE='864356429d31b89bbf02f28da136a619852cee7af98096c8fcebd279130ad1ca'
CUR='699cfc16fcfe0b769b7ad9b8819dbd7578010953d0fbc7af0f0d1bdbf2859854'
HELPER=W/'seventieth-round/independent-memory-implementation-review/audit.py'

def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(b):return hashlib.sha256(b).hexdigest()
def ident(p):
 assert p.suffix.lower()!='.bin','original data carrier excluded'
 b=p.read_bytes();return {'bytes':len(b),'sha256':sha(b)}
def write(name,obj):(HERE/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

helper_seal=read(HELPER.parent/'final-audit.json')
helper_expected=next(x for x in helper_seal['members'] if x['path']=='audit.py')
assert ident(HELPER)=={k:helper_expected[k] for k in ['bytes','sha256']}
spec=importlib.util.spec_from_file_location('sealed_r70_elf_metadata',HELPER)
helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
ELF=helper.ELF

def input_bases(e,known):
 bases={};funcs=e.functions()
 for g in known['groups']:
  for m in g['members']:
   s=e.section(m['input_section'])
   value=funcs[m['name']]['value'] if g['kind']=='code' else 0
   base=m['original_va']-value
   assert s['index'] not in bases or bases[s['index']]==base
   bases[s['index']]=base
 return bases
def output_bases(e,known,memory=None):
 bases={e.section(g['output_section'])['index']:g['original_va'] for g in known['groups']}
 if memory:
  for key in ['ram','initializer']:
   q=memory[key];bases[e.section(q['output_section'])['index']]=q['origin']
 return bases
def norm(e,bases):
 out=[]
 for r in e.relocs:
  s=r['symbol'];a=r['addend'];site=bases[r['section']]+r['offset']
  target=('U',s['name'],a) if s['index']==0 else ('A',s['value']+a) if s['index']==0xFFF1 else ('D',bases[s['index']]+s['value']+a)
  out.append((site,r['type'],target))
 return sorted(out)
def delta(old,new):
 a=Counter(old)-Counter(new);b=Counter(new)-Counter(old)
 assert list(a.elements())==[(0xAF44,23,('U',NAME,0))],list(a.elements())
 assert list(b.elements())==[(0xAF44,23,('D',0xAEEC))],list(b.elements())

def callback(e,expected):
 s=e.symbol(NAME);sec=e.sections[s['index']]
 assert (s['size'],s['binding'],s['type'],s['visibility'])==(44,1,2,0)
 b=e.payload(sec)[s['value']:s['value']+44];assert b==expected
 assert not [r for r in e.relocs if r['section']==s['index'] and s['value']<=r['offset']<s['value']+44]
 return sha(b)
def preserve_functions(old,new,ob,nb):
 oldf=old.functions();newf=new.functions();assert set(newf)==set(oldf)|{NAME}
 for name,s in oldf.items():
  t=newf[name];assert all(s[k]==t[k] for k in ['size','binding','type','visibility'])
  assert ob[s['index']]+s['value']==nb[t['index']]+t['value']
  os=old.sections[s['index']];ns=new.sections[t['index']]
  assert old.payload(os)[s['value']:s['value']+s['size']]==new.payload(ns)[t['value']:t['value']+t['size']]
 return len(oldf)
def preserve_raw_groups(old,new,known,output=False):
 for g in known['groups']:
  if output:
   a=old.section(g['output_section']);b=new.section(g['output_section'])
   assert (a['size'],a['type'],a['flags'])==(b['size'],b['type'],b['flags'])
   assert old.payload(a)==new.payload(b)
  else:
   for m in g['members']:
    a=old.section(m['input_section']);b=new.section(m['input_section'])
    assert (a['size'],a['type'],a['flags'])==(b['size'],b['type'],b['flags'])
    assert old.payload(a)==new.payload(b)

def frozen_sources(binding,witness):
 native={x['file']:x for x in binding['native_snapshot']};assert len(native)==89
 for f,x in native.items():assert ident(P/f)['sha256']==x['sha256']
 appended={x['file']:x for x in binding['appended_native_sources']};assert len(appended)==8
 whole=prefix=0
 for x in witness['native_snapshot']:
  f=x['file']
  if f=='verify-image-platform-native.ps1':continue
  b=(P/f).read_bytes()
  if f in appended:
   a=appended[f];n=a['frozen_prefix_bytes']
   assert sha(b[:n])==x['sha256']==a['legacy_sha256']
   assert len(b)-n==a['appended_bytes'] and sha(b[n:])==a['appended_sha256'] and sha(b)==a['current_sha256']
   prefix+=1
  else:assert sha(b)==x['sha256'];whole+=1
 assert (whole,prefix)==(45,8)
 transitions=0
 for a in appended.values():
  if a['file'] not in ['src/target_config_storage.c','src/target_ble_platform.c','src/target_feature_init.c']:continue
  t=a['current_transition'];b=(P/a['file']).read_bytes();n=t['prefix_bytes']
  assert sha(b[:n])==t['prefix_sha256'] and len(b)-n==t['appended_bytes'] and sha(b[n:])==t['appended_sha256']
  transitions+=1
 assert transitions==3
 return {'native_files':89,'unchanged_frozen_whole':45,'preserved_frozen_prefix':8,'complete_previous_container_prefixes':3}

def collect():
 cap=read(R/'callback-aeec-code.json');body=bytes.fromhex(''.join(row['bytes'] for row in cap['rows']))
 assert len(body)==44 and sha(body)==cap['raw_scope_sha256'] and cap['instructions']==14
 oldc=(P70/'src/target_feature_init.c').read_bytes();newc=(P/'src/target_feature_init.c').read_bytes()
 assert len(oldc)==27069 and sha(oldc)=='1ec8976673abe9d7c85e23bc0f3955b180f3cc5d9f47db81f950f54f544d05b1'
 assert newc[:27069]==oldc and len(newc)==28548 and len(newc)-len(oldc)==1479
 assert (P/'src/target_feature_init.h').read_bytes()==(P70/'src/target_feature_init.h').read_bytes()
 known=read(P/'layout/known-runtime-layout.json');oldknown=read(P70/'layout/known-runtime-layout.json')
 memory=read(P/'layout/runtime-memory.json');oldmemory=read(P70/'layout/runtime-memory.json')
 assert known['code_entries']==285 and len(known['groups'])==288
 oldgroups={g['output_section']:g for g in oldknown['groups']};newgroups={g['output_section']:g for g in known['groups']}
 assert all(newgroups[k]==v for k,v in oldgroups.items()) and len(newgroups)-len(oldgroups)==1
 assert memory['aliases']==oldmemory['aliases'] and memory['initializer']==oldmemory['initializer'] and memory['ram']==oldmemory['ram'] and len(memory['aliases'])==37
 assert memory['baseline_undefined']==217 and memory['remaining_undefined']==180
 B=P.parent.parent/'evidence';binding=read(B/'round71-memory-native-binding.json');witness=read(B/'round57-memory-witness.json')
 assert ident(B/'round57-memory-witness.json')['sha256']==binding['frozen_witness_sha256']
 provenance=frozen_sources(binding,witness)
 manifests=[]
 for path,expected in [(R/'prior-product/export-manifest.json',BASE),(D/'export-manifest.json',CUR)]:
  i=ident(path);assert i['sha256']==expected;x=read(path)
  manifests.append({'path':path.as_posix(),**i,'round':x['round'],'files':len(x['files']),'inputs':x['source_model_inputs']})
 assert manifests[0]['round']==70 and manifests[0]['files']==397 and manifests[1]['round']==71 and manifests[1]['files']==400
 guards={};skipped={};objects=[];checks=[];receipts=[]
 def sourceguards(x):
  for f,digest in x['source_sha256'].items():
   f=Path(f)
   if f.suffix.lower()=='.bin':skipped[f.as_posix()]=digest;continue
   i=ident(f);assert i['sha256']==digest,f
   if f.as_posix() in guards:assert guards[f.as_posix()]['sha256']==digest
   guards[f.as_posix()]={'path':f.as_posix(),**i}
 def artifact(e,x,memory_payload=False):
  q=e.guard(x['object_sha256'])
  if not memory_payload:
   i=ident(e.path);assert i['sha256']==x['object_sha256'];q['whole_object_digest_independently_checked']=True
  else:q['whole_object_digest_independently_checked']=False
  q['claimed_whole_object_sha256_from_parent']=x['object_sha256'];objects.append(q)
 for lang in ['c','cpp']:
  u=read(R/f'unit-{lang}.json');p=read(R/f'platform-{lang}.json');l=read(R/f'layout-{lang}.json');m=read(R/f'memory-{lang}.json');h=read(R/f'host-{lang}.json')
  oldp=read(R70/f'destination-image-platform-native-{lang}.json');oldl=read(R70/f'destination-image-layout-relocatable-{lang}.json');oldm=read(R70/f'memory-stage-{lang}.json')
  for kind,x in [('unit',u),('platform',p),('layout',l),('memory',m),('host',h)]:
   assert x['passed'];sourceguards(x);receipts.append({'path':(R/f'{kind}-{lang}.json').as_posix(),**ident(R/f'{kind}-{lang}.json')})
  ue=ELF(u['object']);pe=ELF(p['object']);le=ELF(l['object']);me=ELF(m['object']);op=ELF(oldp['object']);ol=ELF(oldl['object']);om=ELF(oldm['object'])
  for e in [ue,pe,le,me]:assert callback(e,body)==cap['raw_scope_sha256']
  assert len(ue.functions())==31 and len(ue.und())==16 and len(ue.relocs)==59
  assert len(pe.functions())==len(le.functions())==len(me.functions())==329
  assert len(pe.und())==len(le.und())==217 and len(me.und())==180
  for old,new in [(op,pe),(ol,le),(om,me)]:assert old.und()-{NAME}==new.und()
  assert all(len(e.relocs)==1830 for e in [pe,le,me])
  ip=input_bases(pe,known);oi=input_bases(op,oldknown);lp=output_bases(le,known);lo=output_bases(ol,oldknown);mp=output_bases(me,known,memory);mo=output_bases(om,oldknown,oldmemory)
  for old,new,a,b,isoutput in [(op,pe,oi,ip,False),(ol,le,lo,lp,True),(om,me,mo,mp,True)]:
   assert preserve_functions(old,new,a,b)==328
   preserve_raw_groups(old,new,oldknown,isoutput)
   delta(norm(old,a),norm(new,b))
  ram=me.section(memory['ram']['output_section']);init=me.section(memory['initializer']['output_section'])
  assert (ram['type'],ram['flags'],ram['size'],ram['alignment'])==(8,3,35152,4)
  assert (init['type'],init['flags'],init['size'],init['alignment'])==(1,2,136,4)
  assert [s for s in me.sections if s['size'] and s['flags']&3==3]==[ram]
  assert sum(s['size'] for s in pe.sections if s['flags']==2)==1441 and sum(s['size'] for s in me.sections if s['flags']==2)==1577
  for a in memory['aliases']:
   s=me.symbol(a['name']);sec=ram if a['section']=='ram' else init
   assert (s['index'],s['value'],s['size'],s['type'],s['binding'],s['visibility'])==(sec['index'],a['offset'],a['bytes'],a['type'],1,0)
  assert {'__tsl9_stack_top','__tsl9_rom_entry'}<=me.und()
  assert m['initializer_sha256']==oldm['initializer_sha256'] and m['opaque_initializer_preserved']
  diag=Path(m['strict_diagnostic']);missing=set(re.findall(r'undefined symbol: ([^\r\n]+)',diag.read_text(encoding='utf-8-sig')))
  assert missing==me.und() and len(missing)==180 and m['strict_final_link_exit']!=0
  assert not (diag.parent/'would-be-firmware.elf').exists()
  assert (h['native_source_guards_checked'],h['unchanged_frozen_native_source_guards'],h['appended_frozen_source_guards'],len(h['source_sha256']))==(89,45,8,98)
  assert h['result']['checks']==2540 and h['result']['failures']==0
  assert not any(m[k] for k in ['stack_top_bound','opaque_pointers_classified','types_or_object_extents_proved','final_VMA_or_LMA_proved','physical_RAM_proved','provider_callability_verified','linked_image','native_bin','device_abi_verified','ota_verified','network','hardware','original_executed','reconstructed_target_executed','emulation'])
  for e,x,mem in [(ue,u,False),(pe,p,False),(le,l,False),(me,m,True)]:artifact(e,x,mem)
  checks.append({'language':lang,'callback_bytes':44,'old_FUNC_names_preserved':328,'physical_bodies':l['code_physical'],'new_FUNC_names':329,'public':l['public_exports'],'hidden':l['hidden_aliases'],'platform_UND':217,'memory_UND':180,'relocations':1830,'relocation_delta':'Only AF44 HI23 U:AEEC to D:0xAEEC; AF48 LO anchor unchanged','old_groups_preserved':287,'new_groups':288,'storage_bindings':37,'ram_NOBITS':35152,'opaque_initializer_bytes_metadata':136,'opaque_initializer_content_independently_read':False,'strict_fatal_UND':180,'host_result_from_parent_only':{'checks':2540,'failures':0},'source_guards':{'native':89,'host':98}})
  receipts.append({'path':diag.as_posix(),**ident(diag)})
 fixed=[R/'callback-aeec-code.json',R/'SCOPE.md',P/'src/target_feature_init.c',P/'src/target_feature_init.h',P/'verify-target-feature-init-native.ps1',P/'verify-image-platform-native.ps1',P/'verify-image-layout-relocatable.ps1',P/'verify-image-memory-relocatable.ps1',P/'verify-runtime-memory-layout.ps1',P/'layout/known-runtime-layout.json',P/'layout/known-runtime-layout.ld',P/'layout/runtime-memory.json',P/'layout/runtime-memory.ld',B/'round71-memory-native-binding.json',B/'round57-memory-witness.json',HELPER,HELPER.parent/'final-audit.json']
 for f in fixed:guards[f.as_posix()]={'path':f.as_posix(),**ident(f)}
 return {'schema':'r71-independent-actual-implementation-v1','phase':'Staged receipts/ELFs audited; actual current R71 product-copy observed after R70 baseline. Destination jobs/analysis publication are not verified by this package.','manifests_metadata_only':manifests,'input_guards':list(guards.values()),'receipt_guards':receipts,'original_carrier_expected_guards_not_opened':[{'path':k,'sha256_from_retained_guard':v} for k,v in skipped.items()],'compiled_object_readset_guards':objects,'source_prefix':{'bytes':27069,'sha256':sha(oldc),'appended_bytes':1479,'appended_sha256':sha(newc[27069:]),'header_unchanged':True},'frozen_provenance':provenance,'checks':checks,'findings':[],'limits':['No original BIN/canonical/initializer/ROM contents were opened. Only the admitted callback capture and retained compiled code/RO were compared.','Opaque initializer preservation is attributed to retained parent digest/equality receipts; its payload was deliberately excluded from independent ELF reads.','Memory-layer whole-object digest is a retained parent identity, not an independent content hash; table/read-set guards exclude initializer bytes.','Host2540 results are parent receipts, not a repeated execution. No target compiler/linker, target execution/emulation, network or hardware was invoked.','No event meaning, callback ROM invocation/ABI, heap/physical memory, final VMA/LMA, bootability or OTA completion is inferred.'],'observed_preview_limit':'A filename-only attempt at model-directory evidence folder returned not found; verifier explicitly places it at model-root/evidence. Corrected metadata path used, no external or target operation.'}

def main(mode):
 assert not (HERE/'final-audit.json').exists(),'sealed: stop'
 data=collect()
 data['checker_schema_note']='Initial capture stopped at KeyError because alias-transition metadata also uses current_transition without full-container prefix fields. Corrected to the same three explicitly admitted complete-container records; all eight frozen-prefix checks remain required. No target producer was rerun.'
 if mode=='capture':
  write('evidence.json',data)
  print(json.dumps({'passed':True,'languages':2,'callback_bytes':44,'old_functions':328,'new_functions':329,'relocations':1830,'storage_bindings':37,'memory_UND':180,'frozen':data['frozen_provenance'],'findings':0}))
 else:
  assert data==read(HERE/'evidence.json'),'source/receipt/ELF metadata drift'
  assert set(p.name for p in HERE.iterdir())=={'README.md','audit.py','evidence.json'}
  write('final-audit.json',{'schema':'r71-independent-actual-implementation-final-v1','sealed':True,'phase':data['phase'],'manifests_metadata_only':data['manifests_metadata_only'],'input_guards':data['input_guards'],'receipt_guards':data['receipt_guards'],'ELF_readset_guards':data['compiled_object_readset_guards'],'members':[{'path':n,**ident(HERE/n)} for n in ['README.md','audit.py','evidence.json']],'non_build_files':4,'findings':[],'checks':data['checks'],'frozen_provenance':data['frozen_provenance'],'target_ready':False,'stop_rule':'Stop all package writes after receipt readback.'})
  f=read(HERE/'final-audit.json')
  for m in f['members']:assert ident(HERE/m['path'])=={k:m[k] for k in ['bytes','sha256']}
  assert len(list(HERE.iterdir()))==4
  print(json.dumps({'sealed':True,'receipt':(HERE/'final-audit.json').as_posix(),**ident(HERE/'final-audit.json'),'non_build_files':4}))

if __name__=='__main__':
 assert len(sys.argv)==2 and sys.argv[1] in ['capture','seal']
 main(sys.argv[1])
