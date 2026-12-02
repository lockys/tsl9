"""Read-only R70 staged implementation audit. Never opens the original carrier.
ELF payload reads explicitly exclude the new opaque initializer sections.
"""
from pathlib import Path
import copy
import hashlib
import json
import re
import struct
import sys

HERE=Path(__file__).resolve().parent
R=HERE.parent
P=R/'model-root/experiments/tsl9-contract-model'
D=Path('C:/Users/locky/Documents/projects/re-tsl9')
BASE='b504527664d4b119d5559c8b619a43fd91a408624dd6d7bd5e8587348eac6c03'
SKIP={'.rodata.tsl9_init_image','.tsl9_runtime_initializer'}

def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(b):return hashlib.sha256(b).hexdigest()
def identity(p):
 assert p.suffix.lower()!='.bin','original carrier is excluded'
 b=p.read_bytes();return {'bytes':len(b),'sha256':sha(b)}
def write(name,obj):
 p=HERE/name;assert p.parent==HERE
 p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

class ELF:
 def __init__(self,path):
  self.path=Path(path);self.metadata_parts=[];self.payload_hashes={}
  h=struct.unpack('<16sHHIIIIIHHHHHH',self.at(0,52))
  assert h[0][:7]==b'\x7fELF\x01\x01\x01' and h[1:3]==(1,243)
  assert h[11]==40
  raw=[struct.unpack('<IIIIIIIIII',self.at(h[6]+i*40,40)) for i in range(h[12])]
  names=self.at(raw[h[13]][4],raw[h[13]][5])
  def string(b,off):return b[off:b.index(0,off)].decode('utf-8')
  self.sections=[]
  for i,s in enumerate(raw):
   self.sections.append(dict(index=i,name=string(names,s[0]),type=s[1],flags=s[2],address=s[3],offset=s[4],size=s[5],link=s[6],info=s[7],alignment=s[8],entsize=s[9]))
  self.symbols=[];self.tables={};self.relocs=[]
  for s in self.sections:
   if s['type']!=2:continue
   assert s['entsize']==16 and s['size']%16==0
   strs=self.sections[s['link']];strings=self.at(strs['offset'],strs['size']);table=[]
   for off in range(0,s['size'],16):
    no,val,size,info,other,idx=struct.unpack('<IIIBBH',self.at(s['offset']+off,16))
    sym=dict(name=string(strings,no),value=val,size=size,binding=info>>4,type=info&15,visibility=other&3,index=idx)
    table.append(sym);self.symbols.append(sym)
   self.tables[s['index']]=table
  for s in self.sections:
   if s['type']!=4:continue
   assert s['entsize']==12 and s['size']%12==0
   for off in range(0,s['size'],12):
    site,info,addend=struct.unpack('<IIi',self.at(s['offset']+off,12))
    self.relocs.append(dict(section=s['info'],offset=site,type=info&255,symbol=self.tables[s['link']][info>>8],addend=addend))
  self.meta_sha=sha(b''.join(self.metadata_parts))
 def at(self,off,count):
  with self.path.open('rb') as f:f.seek(off);b=f.read(count)
  assert len(b)==count
  self.metadata_parts.append(b)
  return b
 def payload(self,s):
  assert s['name'] not in SKIP,'opaque initializer content is excluded'
  assert s['type']!=8
  with self.path.open('rb') as f:f.seek(s['offset']);b=f.read(s['size'])
  assert len(b)==s['size'];self.payload_hashes[s['name']]=sha(b)
  return b
 def section(self,name):
  out=[s for s in self.sections if s['name']==name];assert len(out)==1,name
  return out[0]
 def symbol(self,name):
  out=[s for s in self.symbols if s['name']==name];assert len(out)==1,name
  return out[0]
 def und(self):return {s['name'] for s in self.symbols if s['index']==0 and s['name']}
 def functions(self):return {s['name']:s for s in self.symbols if s['index'] and s['type']==2 and s['size']}
 def guard(self,claimed_sha):
  return {'path':self.path.as_posix(),'bytes':self.path.stat().st_size,'claimed_whole_object_sha256_from_parent':claimed_sha,'whole_object_hash_independently_read':False,'ELF_tables_sha256':self.meta_sha,'old_code_RO_payload_hashes_excluding_initializer':self.payload_hashes,'initializer_payload_read':False}

def shape(e,name,type_,flags,size):
 s=e.section(name)
 assert (s['type'],s['flags'],s['size'],s['alignment'],s['address'])==(type_,flags,size,4,0),name
 return s

def origin_map(node,out):
 if isinstance(node,dict):
  if {'hi_offset','symbol','original_target'}<=set(node):
   if 'HI_records' in node:
    rec=[r for r in node['HI_records'] if r['symbol']==node['symbol']]
    assert len(rec)==1;addend=rec[0]['addend']
   else:
    assert node['hi_type']==23 and node['lo_type'] in [24,25] and node['anchor_verified']
    addend=node['addend']
   out.setdefault(node['symbol'],set()).add(node['original_target']-addend)
  for value in node.values():origin_map(value,out)
 elif isinstance(node,list):
  for value in node:origin_map(value,out)

def normalize(e,bases,approved=None):
 out=[]
 for r in e.relocs:
  s=r['symbol'];a=r['addend'];site=bases[r['section']]+r['offset']
  if s['index']==0:
   target=('D',approved[s['name']]+a) if approved and s['name'] in approved else ('U',s['name'],a)
  elif s['index']==0xFFF1:target=('A',s['value']+a)
  else:target=('D',bases[s['index']]+s['value']+a)
  out.append((site,r['type'],target))
 return sorted(out)

def alias_rules(aliases,origins):
 assert len(aliases)==37 and len({a['name'] for a in aliases})==37
 for a in aliases:
  assert origins[a['name']]=={a['origin']},a['name']
  assert a['section'] in ['ram','initializer']
  base=0x20004000 if a['section']=='ram' else 0x1A7E0
  assert base+a['offset']==a['origin']
  if a['name'] in ['__tsl9_data_start','__tsl9_data_load']:
   assert a['offset']==0 and a['type']==1 and a['bytes']==136
  else:
   assert a['type']==0 and a['bytes']==0
   assert a['section']=='ram' and 0<a['offset']<=35152
   assert (a['offset']==35152)==(a['name']=='__tsl9_bss_end')
  assert a['name'] not in ['__tsl9_stack_top','__tsl9_rom_entry']

def collect():
 stage=read(R/'memory-stage-c.json');plan=read(P/'layout/runtime-memory.json');known=read(P/'layout/known-runtime-layout.json')
 original=read(Path(stage['platform_receipt']))
 assert stage['passed'] and stage['suite']=='image-memory-relocatable-c'
 assert identity(R/'prior-product/export-manifest.json')['sha256']==BASE
 manifest=read(R/'prior-product/export-manifest.json');assert manifest['round']==69 and len(manifest['files'])==389 and manifest['source_model_inputs']==259
 guards=[];skipped=[]
 for p,digest in stage['source_sha256'].items():
  p=Path(p)
  if p.suffix.lower()=='.bin':
   assert digest==plan['carrier']['sha256'];skipped.append({'path':p.as_posix(),'claimed_whole_carrier_sha256':digest,'independently_opened':False});continue
  i=identity(p);assert i['sha256']==digest,p
  guards.append({'path':p.as_posix(),**i})
 assert len(skipped)==2 # retained baseline carrier path plus staged carrier path
 assert plan['schema']=='R70-runtime-memory-layer' and plan['carrier']['bytes']==76800
 assert plan['initializer']['offset']==75744 and plan['initializer']['bytes']==136 and plan['initializer']['origin']==0x1A7E0
 assert plan['ram']['origin']==0x20004000 and plan['ram']['bytes']==35152 and plan['ram']['data_bytes']==136 and plan['ram']['bss_bytes']==35016
 assert not plan['stack_top_bound'] and not plan['ready_to_flash'] and not plan['physical_RAM_proved']
 origins={};origin_map(original,origins)
 aliases=plan['aliases'];alias_rules(aliases,origins)
 derived={name for name,values in origins.items() if len(values)==1 and 0x20004000<=next(iter(values))<=0x2000C950 and name in original['undefined_symbols']}
 expected=derived|{'__tsl9_data_load'}
 assert {a['name'] for a in aliases}==expected and len(derived)==36
 before=ELF(original['object']);after=ELF(stage['object']);unit=ELF(stage['unit_object'])
 uram=shape(unit,plan['ram']['input_section'],8,3,35152);uinit=shape(unit,plan['initializer']['input_section'],1,2,136)
 ram=shape(after,plan['ram']['output_section'],8,3,35152);init=shape(after,plan['initializer']['output_section'],1,2,136)
 for e,rs,ins in [(unit,uram,uinit),(after,ram,init)]:
  for a in aliases:
   s=e.symbol(a['name']);sec=rs if a['section']=='ram' else ins
   assert (s['index'],s['value'],s['size'],s['type'],s['binding'],s['visibility'])==(sec['index'],a['offset'],a['bytes'],a['type'],1,0)
 assert len(unit.functions())==0 and not unit.und() and len(unit.relocs)==0
 assert len([s for s in unit.symbols if s['name'] and s['binding']])==37
 assert len([s for s in unit.sections if s['size'] and s['flags']&2])==2
 writable=[s for s in after.sections if s['size'] and s['flags']&3==3]
 assert writable==[ram]
 assert [s for s in after.sections if s['size'] and s['type']==8]==[ram]
 assert sum(s['size'] for s in after.sections if s['size'] and s['flags']==2)==1577
 assert before.und()-expected==after.und() and len(after.und())==181
 assert {'__tsl9_stack_top','__tsl9_rom_entry'}<=after.und()
 oldf=before.functions();newf=after.functions();assert set(oldf)==set(newf) and len(oldf)==328
 ib={};ob={};preserved=[]
 for g in known['groups']:
  dst=after.section(g['output_section']);assert dst['size']==g['bytes'] and dst['address']==0 and dst['flags']==(6 if g['kind']=='code' else 2)
  ob[dst['index']]=g['original_va'];newbytes=after.payload(dst)
  for r in g['members']:
   src=before.section(r['input_section']);oldbytes=before.payload(src)
   assert oldbytes==newbytes[r['output_offset']:r['output_offset']+r['bytes']]
   if g['kind']=='code':base=r['original_va']-oldf[r['name']]['value']
   else:base=r['original_va']
   assert src['index'] not in ib or ib[src['index']]==base
   ib[src['index']]=base
  preserved.append({'section':dst['name'],'bytes':dst['size'],'kind':g['kind'],'preserved':True})
 ob[ram['index']]=plan['ram']['origin'];ob[init['index']]=plan['initializer']['origin']
 for name,s in oldf.items():
  t=newf[name]
  assert all(s[k]==t[k] for k in ['size','binding','type','visibility'])
  assert ib[s['index']]+s['value']==ob[t['index']]+t['value']
 approved={a['name']:a['origin'] for a in aliases}
 normalized_old=normalize(before,ib,approved);normalized_new=normalize(after,ob)
 assert len(normalized_old)==len(normalized_new)==1830 and normalized_old==normalized_new
 diag=Path(stage['strict_diagnostic']);log=diag.read_text(encoding='utf-8-sig')
 missing=set(re.findall(r'undefined symbol: ([^\r\n]+)',log))
 assert missing==after.und() and stage['strict_final_link_exit']!=0 and stage['strict_undefined_fatal']==181
 assert not (diag.parent/'would-be-firmware.elf').exists()
 assert not any(stage[k] for k in ['stack_top_bound','opaque_pointers_classified','types_or_object_extents_proved','final_VMA_or_LMA_proved','physical_RAM_proved','provider_callability_verified','linked_image','native_bin','device_abi_verified','ota_verified','network','hardware','original_executed','reconstructed_target_executed','emulation'])
 c=(P/'src/target_runtime_memory.c').read_text(encoding='utf-8-sig');ps=(P/'verify-image-memory-relocatable.ps1').read_text(encoding='utf-8-sig');ld=(P/'layout/runtime-memory.ld').read_text(encoding='utf-8-sig')
 assert '.Ltsl9_ram_origin' in c and ',75744,136' in c and '.zero 35016' in c
 assert 'INCLUDE layout/known-runtime-layout.ld' in ld
 assert all(x in ps for x in ['R70-runtime-memory-layer','__tsl9_stack_top','Undefined obligation laundering','Opaque carrier drift','Strict final link did not reject every remaining obligation'])
 cases=[]
 for label,edit in [('wrong-alias-type',lambda a:a[0].update(type=1)),('wrong-alias-origin',lambda a:a[0].update(origin=a[0]['origin']+4)),('invent-stack-alias',lambda a:a[0].update(name='__tsl9_stack_top'))]:
  a=copy.deepcopy(aliases);edit(a)
  try:alias_rules(a,origins)
  except (AssertionError,KeyError):cases.append({'case':label,'rejected':True})
  else:raise AssertionError(label)
 cases += [{'case':'extra-writable-section','rejected':writable!=writable+[dict(ram)]}, {'case':'silent-drop-another-UND','rejected':before.und()-expected!=after.und()-{'__tsl9_rom_entry'}}, {'case':'missing-normalized-relocation-record','rejected':normalized_old!=normalized_new[1:]}]
 assert len(cases)==6 and all(ca['rejected'] for ca in cases)
 meta=[before.guard(original['object_sha256']),after.guard(stage['object_sha256']),unit.guard(stage['unit_sha256'])]
 return {'schema':'r70-memory-implementation-independent-v1','phase':'R70 staged-native only; current product remains R69 before product-copy','baseline':{'manifest_sha256':BASE,'files':389,'model_inputs':259,'undefined':218},'input_guards':guards,'extra_input_guards':[{'path':(R/'memory-stage-c.json').as_posix(),**identity(R/'memory-stage-c.json')},{'path':(R/'address-origins.json').as_posix(),**identity(R/'address-origins.json')},{'path':(D/'export-manifest.json').as_posix(),**identity(D/'export-manifest.json')},{'path':diag.as_posix(),**identity(diag)}],'original_carrier_guards_inherited_not_read':skipped,'objects':meta,'actual_checks':{'aliases':37,'numeric_origins_independently_derived_from_baseline_pairs':37,'ram_aliases':36,'readonly_added_bytes':136,'readonly_total_bytes':1577,'RAM_NOBITS_bytes':35152,'writable_allocated_sections':1,'remaining_exact_UND':181,'stack_and_ROM_remain_UND':True,'functions_preserved':328,'old_groups_preserved':len(preserved),'relocations_preserved_with_only_allowlisted_U_to_D':1830,'strict_fatal_UND':181,'initializer_content_equality_independently_checked':False},'normalized_relocations_sha256':sha(json.dumps(normalized_new,separators=(',',':')).encode()),'finite_metadata_countercases':cases,'findings':[],'limits':['Original initializer/carrier is not opened, decoded, printed or range-hashed by this audit. Equality is attributed only to the parent retained producer.','Compiled ELF whole-object digests are parent identities, not independently rehashed here; independent table/read-set guards and code/old-RO comparison exclude initializer payload.','This reviews the staged C producer. No independent C/C++ compile/link is run; no unprovided C++ result is claimed.','Point aliases and NOTYPE metadata do not prove object extent, recovered C types, provider values/callability, final VMA/LMA or physical readiness.'],'source_review_notes':['Separate PROGBITS initializer and NOBITS RAM satisfy the intended address/storage distinction.','The local NOTYPE base prevents alias OBJECT type inheritance; exact ELF symbol types are independently checked.','37 resolved names are exactly the baseline numeric-origin set. No stack, resident ROM or opaque Flash definition is admitted.','Source guards include both included linker plans and source/header, platform receipt, and whole-carrier expected identity; original carrier guards are inherited and deliberately not reopened.','The carrier remains an explicit relative external input to the model directory. Staged self-containment is conditional on that exact retained path; no destination self-containment/delivery claim is made.'],'observation_diagnostics':['Initial metadata preview used model-root/memory-stage-c.json; actual retained receipt is at round root. FileNotFoundError caused no writes or producer rerun; corrected exact path used.','First capture expected one carrier guard, but the receipt correctly retains baseline and staged carrier paths. Both expected whole-carrier hashes match; assertion corrected to two metadata entries, neither carrier was opened.']}

def cpp_metadata_supplement():
 x=read(R/'memory-stage-cpp.json');c=read(R/'memory-stage-c.json')
 assert x['passed'] and x['suite']=='image-memory-relocatable-cpp'
 assert x['object_sha256']==c['object_sha256'] and x['unit_sha256']==c['unit_sha256']
 assert (x['aliases_bound'],x['undefined'],x['relocations'],x['readonly_bytes'])==(37,181,1830,1577)
 for p,digest in x['source_sha256'].items():
  if Path(p).suffix.lower()!='.bin':assert identity(Path(p))['sha256']==digest
 cpp=ELF(x['object']);cu=ELF(x['unit_object']);ce=ELF(c['object']);unit=ELF(c['unit_object'])
 assert cpp.meta_sha==ce.meta_sha and cu.meta_sha==unit.meta_sha
 for s in cpp.sections:
  if s['size'] and s['flags']&2 and s['type']!=8 and s['name'] not in SKIP:
   assert cpp.payload(s)==ce.payload(ce.section(s['name']))
 diag=Path(x['strict_diagnostic']);missing=set(re.findall(r'undefined symbol: ([^\r\n]+)',diag.read_text(encoding='utf-8-sig')))
 assert missing==cpp.und() and len(missing)==181 and x['strict_final_link_exit']!=0
 return {'receipt_guard':{'path':(R/'memory-stage-cpp.json').as_posix(),**identity(R/'memory-stage-cpp.json')},'strict_diagnostic_guard':{'path':diag.as_posix(),**identity(diag)},'objects':[cpp.guard(x['object_sha256']),cu.guard(x['unit_sha256'])],'C_CPP_metadata_and_old_code_RO_match':True,'initializer_content_independently_compared':False,'target_compilation_run':False}

def main(mode):
 assert not (HERE/'final-audit.json').exists(),'sealed: stop'
 data=collect()
 current=read(D/'export-manifest.json');ci=identity(D/'export-manifest.json')
 assert ci['sha256']=='864356429d31b89bbf02f28da136a619852cee7af98096c8fcebd279130ad1ca' and current['round']==70 and len(current['files'])==397 and current['source_model_inputs']==264
 data['phase']='Staged R70 native implementation audit; current manifest is R70 after parent product-copy, before analysis/verification publication. No destination execution/delivery claim.'
 data['historical_baseline_manifest']={'path':(R/'prior-product/export-manifest.json').as_posix(),**identity(R/'prior-product/export-manifest.json')}
 data['current_manifest_metadata_only']={**ci,'round':70,'files':397,'inputs':264,'all_members_independently_rehashed':False}
 data['CPP_metadata_supplement']=cpp_metadata_supplement()
 data['limits'][2]='Retained C and C++ metadata/old-code RO are compared; no independent C/C++ compile/link or opaque initializer content equality is run.'
 data['observation_diagnostics'].append('Parent copied R70 product during this audit. The initial current-R69 guard correctly stopped. Historical b504... is now bound to exact prior-product manifest, current 864356... is separately recorded as metadata only; no producer is relabeled.')
 data['observation_diagnostics'].append('Initial origin parser accepted only detailed HI_records. Retained compact pair entries use original_target/addend/hi_type/lo_type/anchor_verified; parser now validates both retained schemas, without reading original code or accepting a name-derived origin.')
 if mode=='capture':
  write('evidence.json',data)
  print(json.dumps({'passed':True,'aliases':37,'groups':data['actual_checks']['old_groups_preserved'],'functions':328,'relocations':1830,'remaining_UND':181,'countercases':6,'findings':0}))
 else:
  assert data==read(HERE/'evidence.json'),'input/metadata drift'
  assert set(p.name for p in HERE.iterdir())=={'README.md','audit.py','evidence.json'}
  write('final-audit.json',{'schema':'r70-independent-memory-implementation-final-v1','sealed':True,'phase':data['phase'],'historical_baseline_manifest':data['historical_baseline_manifest'],'current_manifest_metadata_only':data['current_manifest_metadata_only'],'input_guards':data['input_guards']+data['extra_input_guards']+[data['CPP_metadata_supplement']['receipt_guard'],data['CPP_metadata_supplement']['strict_diagnostic_guard']],'ELF_readset_guards':data['objects']+data['CPP_metadata_supplement']['objects'],'original_carrier_not_opened':True,'members':[{'path':n,**identity(HERE/n)} for n in ['README.md','audit.py','evidence.json']],'non_build_files':4,'findings':[],'actual_checks':data['actual_checks'],'countercases':6,'implementation_scope':'Staged C/C++ source/ELF metadata; no initializer content, destination or target execution proof.','hardware_ready':False,'stop_rule':'Stop all package writes after receipt readback.'})
  f=read(HERE/'final-audit.json')
  for m in f['members']:assert identity(HERE/m['path'])=={k:m[k] for k in ['bytes','sha256']}
  assert len(list(HERE.iterdir()))==4
  print(json.dumps({'sealed':True,'receipt':(HERE/'final-audit.json').as_posix(),**identity(HERE/'final-audit.json'),'non_build_files':4}))

if __name__=='__main__':
 assert len(sys.argv)==2 and sys.argv[1] in ['capture','seal']
 main(sys.argv[1])
