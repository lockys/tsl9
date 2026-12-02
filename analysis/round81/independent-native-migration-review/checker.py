"""R81 read-only address-expectation migration review; no producer/toolchain.

Only retained source, ELF/RELA metadata, compiled-byte equality and the two
already admitted original instructions are inspected. No target emulation.
"""
import collections,hashlib,importlib.util,json,pathlib,re,sys
OWN=pathlib.Path(__file__).resolve().parent;R=OWN.parent;W=R.parent
ROOT=R/'model-root/experiments/tsl9-lookup-domain-closure';PRIOR=R/'prior-product'
D=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9');GUARDS={}
PRODUCERS=[ROOT/'build/c/e8ad3ae69bf64aeaaa5a5dfb7a41730f/producer.json',ROOT/'build/cpp/3a066e5b75ba4ac0bac05918a494fa95/producer.json']
def sha(b):return hashlib.sha256(b).hexdigest()
def path(p):return pathlib.Path(str(p).replace('\\\\','\\')).resolve()
def pin(p,h=None):
 p=path(p);b=p.read_bytes();s=sha(b)
 if h is not None:assert s==h,(str(p),s,h)
 GUARDS[str(p)]=dict(bytes=len(b),sha256=s);return b
def read(p,h=None):return json.loads(pin(p,h).decode('utf-8-sig'))
def module(p,name):
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def helpers():
 f=W/'eightieth-round/independent-native-migration-review';s=read(f/'final-audit.json','d7bc2dea581a5a18796d2ccb49a62d38f8b8c7a08c8791d4dcc8e894ea6cb71d')
 x=next(x for x in s['members']if x['file']=='checker.py');pin(f/'checker.py',x['sha256'])
 k=module(f/'checker.py','retained_r80_metadata');p,h,E=k.parser()
 for n,g in k.GUARDS.items():pin(n,g['sha256'])
 return k,p,h,E
def obj(E,x):assert len(pin(x['path'],x['sha256']))==x['bytes'];return E(x['path'],x['bytes'],x['sha256'])
def sources(values,historical=False):
 out=[]
 for n,h in values.items():
  p=path(n)
  if p.suffix.lower()in('.bin','.hex'):
   out.append(dict(producer_path=str(p),recorded_sha256=h,original_payload_opened=False));continue
  if historical:
   try:rel=p.relative_to(D)
   except ValueError:q=p;binding='immutable prior source/tool path'
   else:q=PRIOR/rel;binding='exact R80 prior-product preimage'
  else:q=p;binding='current frozen R81 stage'
  pin(q,h);out.append(dict(producer_path=str(p),resolved_path=str(path(q)),sha256=h,binding=binding))
 return out
def pair_bits():
 f=R/'independent-reset-address-contract'
 seal=read(f/'final-audit.json','b8566ccb3a53e9bb3a7f225c7b17701bc3c38b88da89ac0f41f0ab36e656aa99')
 assert seal['passed']and seal['sealed']and not seal['target_ready']
 member=next(x for x in seal['members']if x['path']=='evidence.json');ev=read(f/'evidence.json',member['sha256'])
 rows=[x for x in ev['canonical_reset_instructions']if x['addr']in(0x18406,0x1840A)]
 assert len(rows)==2 and all(x['size']==4 for x in rows)
 u,v=(int.from_bytes(bytes.fromhex(x['bytes']),'little')for x in rows)
 assert u&127==0x17 and(u>>7)&31==2
 assert v&127==0x13 and(v>>12)&7==0 and(v>>7)&31==2 and(v>>15)&31==2
 upper=u&0xFFFFF000;upper=upper-(1<<32)if upper&(1<<31)else upper
 imm=(v>>20)&4095;imm=imm-4096 if imm&2048 else imm
 result=(0x18406+upper+imm)&0xFFFFFFFF
 raw=b''.join(bytes.fromhex(x['bytes'])for x in rows)
 assert result==0x20010000 and imm==-1030 and sha(raw)=='1ecb4c7f798777dedf69f8e52cc4dfb255ab8d1bfc282267b4daed710b55d860'
 return dict(source='two retained admitted rows only; no original BIN/canonical file opened',PCs=[0x18406,0x1840A],bytes=8,
    sha256=sha(raw),AUIPC_upper=upper,ADDI_signed_immediate=imm,rd_rs=2,result=result,physical_stack_or_storage_proved=False)
def run():
 GUARDS.clear();pin(__file__);pin(sys.executable);k,p,h,E=helpers();bits=pair_bits()
 literal=read(R/'literal-evidence.json');pin(R/'SCOPE.md',literal['scope_sha256'])
 assert literal['passed']and literal['recovered_value']==bits['result']and literal['new_allocated_bytes']==0
 assert literal['source_sha256']=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc'
 assert literal['source_pair']['sha256']==bits['sha256']
 assert not literal['physical_stack_validity_proved']and not literal['ROM_provider_supplied']
 verification=read(PRIOR/'verification-r80.json');assert verification['passed']and not verification['target_ready']
 oldcfg=read(PRIOR/'experiments/tsl9-lookup-domain-closure/layout/closure.json');cfg=read(ROOT/'layout/closure.json')
 assert cfg['output_groups']==oldcfg['output_groups']and cfg['coalesced_groups']==oldcfg['coalesced_groups']
 for n in('ram','initializer','aliases'):assert cfg['memory'][n]==oldcfg['memory'][n]
 expectation=cfg['stack_address_expectation'];assert expectation['value']==0x20010000 and expectation['bytes']==0
 assert expectation['address_only']and not expectation['storage_allocated']and not expectation['physical_stack_validity_proved']
 records=[]
 for lang,receipt in zip(('c','cpp'),PRODUCERS):
  q=read(receipt);assert q['schema']=='R81-native-closure-producer'and q['mode']==lang and len(q['sources'])==19
  assert not any(q[n]for n in('network','hardware','target_executed','emulation','native_bin'))
  sg=sources(q['sources']);pin(q['objcopy'],q['objcopy_sha256'])
  base=read(q['baseline_receipt'],q['baseline_receipt_sha256']);bsg=sources(base['source_sha256'],True)
  for n in('compiler','linker'):pin(base[n],base[n+'_sha256'])
  actual=next(x for x in verification['actual_destination_languages']if x['mode']==lang)
  oq=read(actual['producer'],actual['producer_sha256']);osg=sources(oq['sources'],True)
  assert oq['objects']['memory']['sha256']==actual['memory_sha256']=='32f5a12ed33ecae7068b816d3363dd3ff92e26f908df13b0ab326ccd40e4e96e'
  old=obj(E,oq['objects']['memory']);now=obj(E,q['objects']['memory']);plat=obj(E,q['objects']['platform']);unit=obj(E,q['objects']['stack_literal'])
  om,osp=k.mmap(old,oldcfg);nm,nsp=k.mmap(now,cfg);assert osp==nsp
  pm={};unions={g['output_section']:g['input_section']for g in cfg['coalesced_groups']}
  for g in cfg['output_groups']:
   if g['kind']=='code':
    for z in g['members']:
     s=h.symbol(plat,z['name']);v=z['original_va']-s['value'];assert s['section_index']not in pm or pm[s['section_index']]==v;pm[s['section_index']]=v
   else:pm[plat.bysection[unions.get(g['output_section'],g['members'][0]['input_section'])]['index']]=g['original_va']
  assert set(pm)=={s['index']for s in h.allocated(plat)}and len(h.allocated(plat))==670
  assert len(h.allocated(now))==668
  assert not h.allocated(unit)and not unit.relocs and not unit.functions()
  assert sum(s['size']for s in unit.sections if s['flags']&2)==0
  us=h.symbol(unit,'__tsl9_stack_top')
  assert(us['bind'],us['type'],us['visibility'],us['size'],us['section_index'],us['value'])==(1,0,0,0,65521,0x20010000)
  # Precisely account for only the new unit's four non-null symbol records.
  expected_unit=collections.Counter([
    ('target_stack_address_r81.c',4,0,0,0,('ABS',0)),('$d.0',0,0,0,0,('N','.comment',0)),
    ('$d.1',0,0,0,0,('N','.riscv.attributes',0)),('__tsl9_stack_top',0,1,0,0,('ABS',0x20010000))])
  got=collections.Counter(k.smeta(s,{})for s in unit.symbols if s['name']or s['section_index'])
  assert got==expected_unit
  A=collections.Counter(k.smeta(s,om)for s in old.symbols);B=collections.Counter(k.smeta(s,nm)for s in now.symbols)
  oldstack=('__tsl9_stack_top',0,1,0,0,('U',0));assert A[oldstack]==1
  expected=A.copy();expected[oldstack]-=1
  expected+=collections.Counter([
    ('target_stack_address_r81.c',4,0,0,0,('ABS',0)),('$d.0',0,0,0,0,('N','.comment',0)),
    ('$d.1',0,0,0,0,('ABS',0)),('__tsl9_stack_top',0,1,0,0,('ABS',0x20010000))])
  assert +expected==B
  # Original SECTION and mapping symbols are included above, without broad filters.
  assert len(old.functions())==len(now.functions())==771
  funcs=[]
  for name,s in old.functions().items():
   t=h.symbol(now,name);assert all(s[n]==t[n]for n in('name','type','bind','visibility','size'))
   va=om[s['section_index']]+s['value'];assert va==nm[t['section_index']]+t['value']
   b=h.mapped(old,om,va,s['size']);assert b==h.mapped(now,nm,va,s['size'])==h.mapped(plat,pm,va,s['size'])
   funcs.append(dict(name=name,VA=va,bytes=s['size'],sha256=sha(b)))
  whole=[];ro=[]
  for g in oldcfg['output_groups']:
   a,b=old.bysection[g['output_section']],now.bysection[g['output_section']]
   assert all(a[n]==b[n]for n in('type','flags','size','align','addr'))
   before=old.section_bytes(a['name']);assert before==now.section_bytes(b['name'])
   whole.append(dict(section=a['name'],VA=g['original_va'],bytes=a['size'],sha256=sha(before)))
   if g['kind']!='code':
    x=p.logical(h,old,om,g['original_va'],g['bytes']);y=p.logical(h,now,nm,g['original_va'],g['bytes']);assert x==y
    ro.append(dict(VA=g['original_va'],bytes=g['bytes'],sha256=sha(x)))
  assert sum(x['bytes']for x in ro)==4685
  nr=h.relocation_rows(now,nm);orr=h.relocation_rows(old,om);assert len(nr)==len(orr)==5654
  change=[(a,b)for a,b in zip(orr,nr)if a!=b]
  assert change==[((0x18406,23,('U','__tsl9_stack_top',0)),(0x18406,23,('A',0x20010000)))]
  assert(0x1840A,24,('D',0x18406))in nr
  assert(0x18484,17,('U','__tsl9_rom_entry',0))in nr
  def by_place(e,m):
   out={}
   for r in e.relocs:
    key=(m[e.bysection[r['section']]['index']]+r['offset'],r['type']);assert key not in out;out[key]=r
   return out
  ar,br=by_place(old,om),by_place(now,nm);assert set(ar)==set(br)and len(ar)==5654
  for site,ra in ar.items():
   rb=br[site];sa,sb=ra['symbol'],rb['symbol']
   if site==(0x18406,23):
    assert k.smeta(sa,om)==('__tsl9_stack_top',0,1,0,0,('U',0))
    assert k.smeta(sb,nm)==('__tsl9_stack_top',0,1,0,0,('ABS',0x20010000))
   else:
    assert k.smeta(sa,om)==k.smeta(sb,nm)and ra['addend']==rb['addend']
  aliases={a['name']:a['origin']for a in cfg['memory']['aliases']};assert len(aliases)==38
  late=set(plat.undefined())-set(now.undefined());assert late==set(aliases)-{'__tsl9_data_load'}and len(late)==37
  assert nr==h.relocation_rows(plat,pm,{n:v for n,v in aliases.items()if n in late})
  init=cfg['memory']['initializer'];assert init['bytes']==136
  assert sum(a<=init['origin']and init['origin']+136<=b for a,b in nsp)==1
  assert sha(p.logical(h,now,nm,init['origin'],136))==init['sha256']
  dl=h.symbol(now,'__tsl9_data_load');assert(dl['type'],dl['bind'],dl['visibility'],dl['size'])==(1,1,0,136)
  assert nm[dl['section_index']]+dl['value']==0x1A7E0
  ram=now.bysection['.tsl9_runtime_ram'];oldram=old.bysection['.tsl9_runtime_ram']
  assert all(ram[n]==oldram[n]for n in('type','flags','size','align','addr'))
  for n in('baseline_aliases','callbacks','lookup','ram','tables','compare'):
   assert q['objects'][n]['sha256']==oq['objects'][n]['sha256']
   obj(E,q['objects'][n])
  reset=PRIOR/'experiments/tsl9-contract-model/src/target_reset_fidelity.c'
  current=R/'model-root/experiments/tsl9-contract-model/src/target_reset_fidelity.c'
  assert pin(reset)==pin(current)
  assert now.undefined()==['__tsl9_opaque_address_19d10','__tsl9_rom_entry']
  diag=pin(q['strict_log'],q['strict_log_sha256']);assert q['strict_exit']!=0
  assert sorted(set(re.findall(r'undefined symbol: ([^\r\n]+)',diag.decode('utf-8-sig'))))==now.undefined()
  records.append(dict(language=lang,objects=q['objects'],current19_inputs=sg,actual_R80_prior_inputs=osg,historical_baseline_inputs=bsg,
    prior_source_preimage_binding=True,FUNC_preserved=771,whole_allocated_sections_preserved=whole,logical_RO_hashes=ro,logical_RO_bytes=4685,
    FUNC_code_metadata_contract_sha256=sha(json.dumps(sorted(funcs,key=lambda x:x['name']),sort_keys=True).encode()),
    all_original_named_mapping_SECTION_metadata_preserved=True,exact_new_unit_symbols=list(expected_unit.elements()),
    only_new_mapping_projection='$d.1 nonallocated attributes+0 becomesABS0; not a provider; all old mapping symbols unchanged',
    stack_unit_ALLOC_bytes=0,stack_unit_RELA=0,stack_unit_FUNC=0,stack_NOTYPE_ABS_size0=0x20010000,
    RELA=5654,per_reference_symbol_metadata_and_addends_preserved_except_one=True,
    only_U_to_A=change,LO_own_anchor_preserved=True,ROM_JAL_remains_true_UND=True,
    allocated_memory=668,allocated_platform=670,initializer_single_allocation=136,late_RAM=37,prebound_data_load_OBJECT136=True,
    strict_fatal=2,remaining_UND=now.undefined(),no_stack_storage_allocated=True,physical_stack_proved=False))
 assert all(records[0]['objects'][n]['sha256']==records[1]['objects'][n]['sha256']for n in records[0]['objects'])
 return dict(schema='r81-independent-native-migration/v1',passed=True,findings=[],target_ready=False,
   phase='frozen R81 stage against actual R80 destination artifacts; no R81 destination claim',source_pair_independent_bits=bits,languages=records,
   limitations=['20010000 is an admitted original literal address expectation, not physical RAM/stack allocation, lifetime, IRQ or storage proof.',
    'ROM40000 remains an executable-provider UND; numeric target is not replaced with a raw-PC stand-in.',
    'No original BIN/canonical file/new body/data/ROM/BOOT/identity read, compiler/linker/r2/native producer, target/emulation, network or hardware.',
    'Old original byte guards not newly opened; changed historical source paths resolve to exact prior-product preimages.',
    'Actual final placement, physical ROM/RAM/IRQ/stack and OTA remain false; strict link still fatal for2 obligations.'],input_guards=GUARDS.copy())
def save():
 assert not(OWN/'final-audit.json').exists();j=run();p=OWN/'evidence.json';p.write_text(json.dumps(j,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 print(json.dumps(dict(passed=True,bytes=p.stat().st_size,sha256=sha(p.read_bytes()),FUNC=771,RELA=5654,strict_fatal=2)))
def seal():
 j=json.loads((OWN/'evidence.json').read_text());assert j==json.loads(json.dumps(run()))
 members=[]
 for n in('checker.py','evidence.json','README.md'):
  p=OWN/n;members.append(dict(file=n,path=str(p),bytes=p.stat().st_size,sha256=sha(p.read_bytes())))
 result=dict(schema='r81-independent-native-migration-seal/v1',passed=True,sealed=True,findings=[],target_ready=False,
   phase=j['phase'],members=members,non_generated_files=4,no_self_hash=True,actual_checker_exit=0,input_guards=j['input_guards'])
 p=OWN/'final-audit.json';assert not p.exists();p.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 print(json.dumps(dict(sealed=True,files=4,bytes=p.stat().st_size,sha256=sha(p.read_bytes()))))
if __name__=='__main__':seal()if'--seal'in sys.argv else save()
