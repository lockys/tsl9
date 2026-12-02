"""R80 read-only ELF/source migration check; never invokes a producer/toolchain.

Hashes retained compiled RO after symbolic data relocations at original VAs.
No original BIN/canonical/ROM/BOOT/identity payload is opened or printed.
"""
import collections,hashlib,importlib.util,json,pathlib,re,sys
OWN=pathlib.Path(__file__).resolve().parent;R=OWN.parent;W=R.parent
ROOT=R/'model-root/experiments/tsl9-lookup-domain-closure';PRIOR=R/'prior-product'
D=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9');GUARDS={}
C=ROOT/'build/c/5e4ae377be174bd38185b6a1e2ee8e7c/producer.json'
CPP=ROOT/'build/cpp/0264db728b584c65b5f4aab09ef69e2b/producer.json'
DROP={0x1A300,0x1A30C,0x1A318,0x1A334,0x1A33C,0x1A358,0x1A378,0x1A76C}
def digest(b):return hashlib.sha256(b).hexdigest()
def path(p):return pathlib.Path(str(p).replace('\\\\','\\')).resolve()
def pin(p,h=None):
 p=path(p);b=p.read_bytes();a=digest(b)
 if h is not None:assert a==h,(str(p),a,h)
 GUARDS[str(p)]=dict(bytes=len(b),sha256=a);return b
def read(p,h=None):return json.loads(pin(p,h).decode('utf-8-sig'))
def module(p,name):
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def parser():
 f=W/'seventy-ninth-round/independent-native-migration-review';s=read(f/'final-audit.json')
 x=next(x for x in s['members']if x['path']=='audit.py');pin(f/'audit.py',x['sha256'])
 assert x['sha256']=='801c213452c94dad35a34996fd60a0346bf3a2fa0b847cbe59cdc3b6fec2ee72'
 p=module(f/'audit.py','retained_r79_metadata');h,E=p.helpers()
 for n,g in p.GUARDS.items():pin(n,g['sha256'])
 return p,h,E
def obj(E,x):
 assert len(pin(x['path'],x['sha256']))==x['bytes'];return E(x['path'],x['bytes'],x['sha256'])
def mmap(e,c):
 out={}
 for g in c['output_groups']:
  s=e.bysection[g['output_section']];assert(s['type'],s['flags'],s['size'],s['addr'])==(1,6 if g['kind']=='code'else 2,g['bytes'],0)
  out[s['index']]=g['original_va']
 s=e.bysection['.tsl9_runtime_ram'];assert(s['type'],s['flags'],s['size'],s['align'])==(8,3,35152,4)
 out[s['index']]=0x20004000
 assert set(out)=={s['index']for s in e.sections if s['flags']&2 and s['size']}
 spans=sorted((out[s['index']],out[s['index']]+s['size'])for s in e.sections if s['flags']&2 and s['size'])
 assert all(a[1]<=b[0]for a,b in zip(spans,spans[1:]))
 return out,spans
def smeta(s,m):
 i=s['section_index'];v=('U',0)if i==0 else('ABS',s['value'])if i==65521 else('D',m[i]+s['value'])if i in m else('N',s['section'],s['value'])
 return(s['name'],s['type'],s['bind'],s['visibility'],s['size'],v)
def sources(mapping,historical=False):
 records=[]
 for n,h in mapping.items():
  p=path(n)
  if p.suffix.lower()in('.bin','.hex'):
   records.append(dict(producer_path=str(p),original_payload_opened=False,producer_hash=h));continue
  if historical:
   try:rel=p.relative_to(D)
   except ValueError:resolved=p;binding='immutable original source/tool path'
   else:resolved=PRIOR/rel;binding='exact R79 prior-product preimage'
  else:resolved=p;binding='current R80 stage input'
  pin(resolved,h);records.append(dict(producer_path=str(p),resolved_path=str(path(resolved)),sha256=h,binding=binding))
 return records
def check_symbols(old,now,om,nm,compare,cm):
 A=collections.Counter(smeta(s,om)for s in old.symbols);B=collections.Counter(smeta(s,nm)for s in now.symbols)
 allowed=collections.Counter(('',3,0,0,0,('D',v))for v in DROP)
 oldund=('__tsl9_ble_event_ro_1a2d0',0,1,0,0,('U',0));newview=('__tsl9_ble_event_ro_1a2d0',1,1,0,1572,('D',0x1A2D0))
 assert all(A[x]>=n for x,n in allowed.items())and A[oldund]==1
 extras=collections.Counter()
 for s in compare.symbols:
  if s['type']==3 or(not s['name']and s['section_index']==0)or s['name']=='__tsl9_ble_event_ro_1a2d0':continue
  value=smeta(s,cm)
  if s['name']=='$d.3':
   assert value==('$d.3',0,0,0,0,('N','.riscv.attributes',0))
   value=('$d.3',0,0,0,0,('ABS',0))
  extras[value]+=1
 expected=A-allowed;expected[oldund]-=1;expected+=extras;expected[newview]+=1;expected[('',3,0,0,0,('D',0x1A2D0))]+=1
 assert +expected==B
 return dict(all_old_named_mapping_FUNC_OBJECT_metadata_preserved=True,
   old_anonymous_STT_SECTION_containers_replaced=sorted(DROP),new_anonymous_STT_SECTION_container=0x1A2D0,
   exact_STT_SECTION_multiset_unchanged=False,only_additional_symbols_from_compare_unit=list(extras.elements()),
   new_compare_mapping_symbol_only_normalization='$d.3 nonallocated .riscv.attributes+0 ->ABS0; no original symbol changed',
   old_undefined_to_defined_OBJECT=[oldund,newview])
def run():
 GUARDS.clear();pin(__file__);pin(sys.executable);p,h,E=parser()
 cap=read(R/'finite-view-capture.json');pin(R/'SCOPE.md',cap['scope_sha256'])
 assert cap['passed']and cap['new_payload_bytes']==52 and not cap['physical_provider_extent_proved']and not cap['raw_values_printed']
 for folder,expected in(('independent-ble-index-contract','8407743eba751f4d9214c710aaee57c0e31f55c0749c35e64d68ece1777f1562'),
   ('independent-ble-overlap-contract','e942dd3e61e2392bedb3cccd08deba0523f7263d60b78c99f465b913167cae26')):
  s=read(R/folder/'final-audit.json',expected);assert s['passed']
  if folder=='independent-ble-index-contract':assert s['sealed']and not s['target_ready']
  else:assert s['conditional']and not s['physical_read_extent_proved']and s['verified_metadata']['passed']
 verification=read(PRIOR/'verification-r79.json');assert verification['passed']and not verification['target_ready']
 oldcfg=read(PRIOR/'experiments/tsl9-lookup-domain-closure/layout/closure.json')
 cfg=read(ROOT/'layout/closure.json');view=cfg['r80_compare_view']
 assert(view['start'],view['end_exclusive'],view['bytes'],view['union_start'],view['union_end_exclusive'],view['union_bytes'])==(0x1A2D0,0x1A8F4,1572,0x1A2D0,0x1AB6C,2204)
 assert view['already_allocated_bytes']==2152 and view['new_physical_bytes']==52 and not view['physical_provider_extent_proved']
 assert view['premises']==cap['premises']
 g=next(x for x in cfg['coalesced_groups']if x['start']==0x1A2D0);parts=g['parts']
 assert len(parts)==15 and sum(x['bytes']for x in parts)==2204
 assert parts[0]['start']==0x1A2D0 and parts[-1]['start']+parts[-1]['bytes']==0x1AB6C
 assert all(a['start']+a['bytes']==b['start']for a,b in zip(parts,parts[1:]))
 ld=pin(ROOT/'layout/coalesce-ro.ld').decode();names=re.findall(r'\*\(\s*([^()\s]+)\s*\)',ld)
 assert all(names.count(x['input_section'])==1 for x in parts)
 records=[]
 for lang,receipt in(('c',C),('cpp',CPP)):
  current=read(receipt);assert current['schema']=='R80-native-closure-producer'and current['mode']==lang
  assert len(current['sources'])==17 and not any(current[k]for k in('network','target_executed','emulation','hardware','native_bin'))
  src=sources(current['sources']);pin(current['objcopy'],current['objcopy_sha256'])
  baseline=read(current['baseline_receipt'],current['baseline_receipt_sha256']);oldbase=sources(baseline['source_sha256'],True)
  for t in('compiler','linker'):pin(baseline[t],baseline[t+'_sha256'])
  actual=next(x for x in verification['actual_destination_languages']if x['mode']==lang)
  oldprod=read(actual['producer'],actual['producer_sha256']);oldsrc=sources(oldprod['sources'],True)
  assert oldprod['objects']['memory']['sha256']==actual['memory_sha256']=='1a4da597a1314e35b185e807729a19a4960269e07b4386fdee64db0115cce1cc'
  old=obj(E,oldprod['objects']['memory']);now=obj(E,current['objects']['memory']);platform=obj(E,current['objects']['platform'])
  objects={k:obj(E,x)for k,x in current['objects'].items()if k not in('memory','platform')}
  om,osp=mmap(old,oldcfg);nm,nsp=mmap(now,cfg)
  pm={}
  output_to_input={x['output_section']:x['input_section']for x in cfg['coalesced_groups']}
  for z in cfg['output_groups']:
   if z['kind']=='code':
    for member in z['members']:
     s=h.symbol(platform,member['name']);base_va=member['original_va']-s['value']
     assert s['section_index']not in pm or pm[s['section_index']]==base_va
     pm[s['section_index']]=base_va
   else:
    name=output_to_input.get(z['output_section'],z['members'][0]['input_section'])
    s=platform.bysection[name];pm[s['index']]=z['original_va']
  assert set(pm)=={s['index']for s in h.allocated(platform)}
  compare=objects['compare'];cas=h.allocated(compare)
  assert len(cas)==2 and not compare.relocs and not compare.functions()and sum(s['size']for s in cas)==52
  cm={};newfragments=[]
  for v in cap['new_fragments']:
   name='.rodata.tsl9_r80_fragment_'+f"{v['start']:x}";s=compare.bysection[name]
   assert(s['type'],s['flags'],s['size'])==(1,2,v['bytes']);cm[s['index']]=v['start']
   b=compare.section_bytes(name);assert digest(b)==v['sha256']
   assert h.mapped(now,nm,v['start'],v['bytes'])==b
   newfragments.append(dict(start=v['start'],bytes=len(b),sha256=digest(b)))
  assert{(x['start'],x['bytes'])for x in newfragments}=={(0x1A2D0,48),(0x1A338,4)}
  symbol_contract=check_symbols(old,now,om,nm,compare,cm)
  of,nf=old.functions(),now.functions();assert len(of)==len(nf)==771
  def fs(s,m):return(s['name'],s['type'],s['bind'],s['visibility'],s['size'],m[s['section_index']]+s['value'])
  assert collections.Counter(fs(s,om)for s in of.values())==collections.Counter(fs(s,nm)for s in nf.values())
  code=[]
  for s in of.values():
   t=h.symbol(now,s['name']);a=om[s['section_index']]+s['value']
   b=h.mapped(old,om,a,s['size']);assert b==h.mapped(now,nm,a,t['size'])==h.mapped(platform,pm,a,t['size'])
   code.append(dict(name=s['name'],original_va=a,bytes=s['size'],sha256=digest(b),bind=s['bind'],visibility=s['visibility']))
  ro=[]
  for z in oldcfg['output_groups']:
   if z['kind']=='code':continue
   a,zsize=z['original_va'],z['bytes'];before=p.logical(h,old,om,a,zsize);after=p.logical(h,now,nm,a,zsize)
   assert before==after;ro.append(dict(start=a,bytes=zsize,logical_sha256=digest(before)))
  assert sum(x['bytes']for x in ro)==4633
  # The old raw semantic SECTION symbol may become a new container+addend.
  oldrows=h.relocation_rows(old,om);newrows=h.relocation_rows(now,nm)
  converted=h.relocation_rows(old,om,{'__tsl9_ble_event_ro_1a2d0':0x1A2D0})
  ram_bindings={a['name']:a['origin']for a in cfg['memory']['aliases']};assert len(ram_bindings)==38
  late=set(platform.undefined())-set(now.undefined())
  assert late==set(ram_bindings)-{'__tsl9_data_load'}and len(late)==37
  dl=h.symbol(platform,'__tsl9_data_load');assert(dl['type'],dl['bind'],dl['visibility'],dl['size'])==(1,1,0,136)
  assert pm[dl['section_index']]+dl['value']==ram_bindings['__tsl9_data_load']==0x1A7E0
  ram_bindings={k:v for k,v in ram_bindings.items()if k in late}
  assert converted==newrows==h.relocation_rows(platform,pm,ram_bindings)and len(newrows)==5654
  change=[(a,b)for a,b in zip(oldrows,newrows)if a!=b]
  assert change==[((0x11EB8,23,('U','__tsl9_ble_event_ro_1a2d0',0)),(0x11EB8,23,('D',0x1A2D0)))]
  def rrmap(e,m):
   out={}
   for r in e.relocs:
    sec=e.bysection[r['section']];pc=m[sec['index']]+r['offset'];s=r['symbol'];i=s['section_index']
    target=('U',s['name'],r['addend'])if i==0 else('A',s['value']+r['addend'])if i==65521 else('D',m[i]+s['value']+r['addend'])
    k=(pc,r['type']);assert k not in out;out[k]=(r,target)
   return out
  aa,bb=rrmap(old,om),rrmap(now,nm);assert set(aa)==set(bb);section_rebases=[]
  for k,(ra,ta)in aa.items():
   rb,tb=bb[k];sa,sb=ra['symbol'],rb['symbol']
   if k==(0x11EB8,23):continue
   assert ta==tb and all(sa[x]==sb[x]for x in('name','type','bind','visibility','size'))
   sva=om[sa['section_index']]+sa['value']if sa['section_index']in om else None
   svb=nm[sb['section_index']]+sb['value']if sb['section_index']in nm else None
   if sva!=svb:
    assert sa['type']==3 and sva in DROP and svb==0x1A2D0
    section_rebases.append(dict(place=k[0],type=k[1],old_S=sva,new_S=svb,old_A=ra['addend'],new_A=rb['addend'],same_target=ta))
  carrier=platform.section_bytes(g['input_section']);assert len(carrier)==2204
  leaves=[]
  input_units=[objects[k]for k in('baseline_aliases','callbacks','lookup','tables','compare')]
  for z in parts:
   choices=[(x,x.bysection[z['input_section']])for x in input_units if z['input_section']in x.bysection]
   assert len(choices)==1;ue,s=choices[0];assert(s['type'],s['flags'],s['size'])==(1,2,z['bytes'])
   b=ue.section_bytes(z['input_section']);leaves.append(b)
  assert b''.join(leaves)==carrier==now.section_bytes(g['output_section'])
  assert digest(p.logical(h,now,nm,0x1A2D0,1572))==view['source_view_sha256']
  assert digest(p.logical(h,now,nm,0x1A2D0,2204))==view['union_sha256']
  init=cfg['memory']['initializer'];assert init==oldcfg['memory']['initializer']and init['bytes']==136
  assert sum(a<=init['origin']and init['origin']+136<=b for a,b in nsp)==1
  assert digest(p.logical(h,now,nm,init['origin'],136))==init['sha256']
  assert sum(s['size']for s in h.allocated(now)if s['flags']==2)==4685 and len(h.allocated(now))==668
  assert now.undefined()==['__tsl9_opaque_address_19d10','__tsl9_rom_entry','__tsl9_stack_top']
  diag=pin(current['strict_log'],current['strict_log_sha256']);assert current['strict_exit']!=0
  assert sorted(set(re.findall(r'undefined symbol: ([^\r\n]+)',diag.decode('utf-8-sig'))))==now.undefined()
  for k in('callbacks','baseline_aliases','ram','lookup','tables'):
   assert current['objects'][k]['sha256']==oldprod['objects'][k]['sha256']
  oldcode={g['output_section']:g for g in oldcfg['output_groups']if g['kind']=='code'}
  newcode={g['output_section']:g for g in cfg['output_groups']if g['kind']=='code'};assert oldcode==newcode
  full_code=[]
  for name,z in oldcode.items():
   a,b=old.bysection[name],now.bysection[name]
   assert all(a[k]==b[k]for k in('type','flags','size','align','addr'))
   raw=old.section_bytes(name);assert raw==now.section_bytes(name)
   full_code.append(dict(section=name,original_va=z['original_va'],bytes=a['size'],sha256=digest(raw)))
  records.append(dict(language=lang,artifacts=current['objects'],current17_inputs=src,historical_inputs=oldsrc,historical_baseline_inputs=oldbase,
    source_preimage_binding_explicit=True,symbol_contract=symbol_contract,FUNC_names_preserved=771,
    code_and_metadata_contract_sha256=digest(json.dumps(sorted(code,key=lambda x:x['name']),sort_keys=True).encode()),
    executable_output_sections_preserved=len(full_code),complete_executable_section_contract_sha256=digest(json.dumps(full_code,sort_keys=True).encode()),
    all_old_RO_logical_bytes=4633,old_RO_logical_hashes=ro,readonly_bytes=4685,allocated=668,
    normalized_RELA=5654,only_U_to_D=change,relocated_symbol_metadata_preserved=True,generated_section_rebases=section_rebases,
    new_fragments=newfragments,compare_unit_functions=0,compare_unit_RELA=0,compare_unit_allocated=52,
    direct_single_step_input_leaves=15,old_input_leaves=13,union_bytes=2204,old_allocated_union_bytes=2152,
    initializer_single_allocation=136,data_load_prebound=dict(type='GLOBAL OBJECT',bytes=136,original_va=0x1A7E0),late_RAM_bindings=37,
    strict_fatal=3,strict_undefined=now.undefined(),
    old_code_and_data_unit_SHA_preserved=['callbacks','baseline_aliases','ram','lookup','tables']))
 assert all(records[0]['artifacts'][k]['sha256']==records[1]['artifacts'][k]['sha256']for k in records[0]['artifacts'])
 return dict(schema='r80-independent-native-migration/v1',passed=True,target_ready=False,findings=[],
   phase='frozen R80 stage vs actual R79 destination artifacts; no R80 destination claim',languages=records,
   contract='Exact8 anonymous generated SECTION containers become1; all original named/mapping/FUNC/OBJECT metadata and P/type/S+A/target meanings are preserved.',
   conditional_view_premises=view['premises'],physical_provider_extent_proved=False,
   reviewer_diagnostics=json.loads((OWN/'evidence.json').read_text()).get('reviewer_diagnostics',[]),
   limitations=['Only retained compiled RO hashed; no new original BIN/canonical/ROM/BOOT/identity selected.',
    'No compiler/linker/r2, native producer, parent auditor, target/emulator, network or hardware was run.',
    'Physical ROM identity, byte units/no-overread, normal return/callee-save, pointer/stack, RAM/IRQ, final placement and OTA remain unproved.',
    'STT_SECTION multiset is explicitly not unchanged; only the exact admitted8-to1 generated container replacement is allowed.',
    'Strict link remains fatal for3 real providers. No final image/BIN or original-hardware readiness is claimed.'],input_guards=GUARDS.copy())
def save():
 assert not(OWN/'final-audit.json').exists();j=run();p=OWN/'evidence.json';p.write_text(json.dumps(j,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 print(json.dumps(dict(passed=True,bytes=p.stat().st_size,sha256=digest(p.read_bytes()),FUNC=771,RELA=5654,strict_fatal=3)))
def seal():
 j=json.loads((OWN/'evidence.json').read_text());assert j==json.loads(json.dumps(run()))
 members=[]
 for n in('checker.py','evidence.json','README.md'):
  p=OWN/n;members.append(dict(file=n,path=str(p),bytes=p.stat().st_size,sha256=digest(p.read_bytes())))
 result=dict(schema='r80-independent-native-migration-seal/v1',passed=True,sealed=True,findings=[],target_ready=False,
   phase=j['phase'],members=members,non_generated_files=4,no_self_hash=True,actual_checker_exit=0,input_guards=j['input_guards'])
 p=OWN/'final-audit.json';assert not p.exists();p.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 print(json.dumps(dict(sealed=True,files=4,bytes=p.stat().st_size,sha256=digest(p.read_bytes()))))
if __name__=='__main__':seal()if'--seal'in sys.argv else save()
