"""R70 offline retained metadata guard. No target execution, compile or content decoding."""
from pathlib import Path
import copy
import hashlib
import json
import struct
import sys

HERE=Path(__file__).resolve().parent
D=Path('C:/Users/locky/Documents/projects/re-tsl9')
BASE='b504527664d4b119d5559c8b619a43fd91a408624dd6d7bd5e8587348eac6c03'
SRC=D/'experiments/tsl9-contract-model/src'
R=D/'analysis/round69'
FILES=[
 ('manifest',D/'export-manifest.json'),
 ('status',R/'native-target-status.md'),
 ('reset_fidelity_c',SRC/'target_reset_fidelity.c'),
 ('reset_fidelity_h',SRC/'target_reset_fidelity.h'),
 ('legacy_reset_c',SRC/'target_reset.c'),
 ('legacy_reset_h',SRC/'target_reset.h'),
 ('initialization_report',D/'analysis/round64/independent-initialization-contract/README.md'),
 ('gates_report',R/'independent-hardware-gates/README.md'),
 ('platform_c',R/'destination-image-platform-native-c.json'),
 ('platform_cpp',R/'destination-image-platform-native-cpp.json'),
 ('layout_c',R/'destination-image-layout-relocatable-c.json'),
 ('layout_cpp',R/'destination-image-layout-relocatable-cpp.json'),
 ('strict_gate',R/'strict-final-link-gate.json')]
MEMBERS=['README.md','design.json','audit.py','evidence.json','validation.json']

def ident(p):
 b=p.read_bytes();return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def write(name,obj):
 p=HERE/name;assert p.parent==HERE
 p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def guard():
 out=[{'id':i,'path':p.as_posix(),**ident(p)} for i,p in FILES]
 m=out[0];x=read(FILES[0][1])
 assert m['sha256']==BASE and m['bytes']==75222
 assert x['round']==69 and len(x['files'])==389 and x['source_model_inputs']==259
 return out

def elf_metadata(p,expected):
 b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==expected
 assert b[:7]==b'\x7fELF\x01\x01\x01'
 h=struct.unpack_from('<16sHHIIIIIHHHHHH',b)
 assert h[1]==1 and h[2]==243 # ET_REL / EM_RISCV
 raw=[struct.unpack_from('<IIIIIIIIII',b,h[6]+i*h[11]) for i in range(h[12])]
 names=b[raw[h[13]][4]:raw[h[13]][4]+raw[h[13]][5]]
 def name(blob,off):return blob[off:blob.index(0,off)].decode('utf-8')
 sections=[{'index':i,'name':name(names,s[0]),'type':s[1],'flags':s[2],'address':s[3],'size':s[5],'alignment':s[8]} for i,s in enumerate(raw)]
 symbols=[]
 for si,s in enumerate(raw):
  if s[1]!=2:continue
  t=raw[s[6]];strings=b[t[4]:t[4]+t[5]]
  for at in range(s[4],s[4]+s[5],s[9]):
   no,val,size,info,other,ndx=struct.unpack_from('<IIIBBH',b,at)
   symbols.append({'name':name(strings,no),'value':val,'size':size,'binding':info>>4,'type':info&15,'visibility':other&3,'section':ndx})
 und=sorted(s['name'] for s in symbols if s['section']==0 and s['name'])
 writable=[s for s in sections if s['flags']&3==3]
 reset=[s for s in symbols if s['name'] in ['tsl9_reset_entry','tsl9_reset_mret_18488','__tsl9_data_start','__tsl9_stack_top','__tsl9_data_load','__tsl9_bss_end','__tsl9_rom_entry','__tsl9_vector_table','__tsl9_runtime_entry','sc_native_init']]
 return {'path':p.as_posix(),**ident(p),'elf_type':'ET_REL','machine':'RISCV','undefined_count':len(und),'undefined_symbols':und,'allocated_writable_sections':writable,'reset_contract_symbols':reset,'allocated_nobits':[s for s in sections if s['type']==8 and s['flags']&2]}

def collect():
 sources=guard();objects=[];summary=[]
 for lang in ['c','cpp']:
  x=read(R/f'destination-image-platform-native-{lang}.json')
  assert x['passed'] and x['legacy_reset_in_platform'] is False
  assert len(x['undefined_symbols'])==218 and not x['writable_allocated_sections']
  e=elf_metadata(Path(x['object']),x['object_sha256'])
  assert e['undefined_count']==218 and not e['allocated_writable_sections']
  expected_names=set(x['undefined_symbols']);assert set(e['undefined_symbols'])==expected_names
  reset=x['reset_fidelity_bodies'][0]
  assert reset['name']=='tsl9_reset_entry' and reset['actual_bytes']==138 and reset['nonrelocated_bytes_identical']
  assert [(p['hi_offset'],p['symbol']) for p in reset['pc_relative_pairs']]==[(0,'__tsl9_data_start'),(8,'__tsl9_stack_top'),(16,'__tsl9_data_load'),(56,'__tsl9_bss_end'),(102,'__tsl9_vector_table'),(122,'__tsl9_runtime_entry')]
  objects.append(e)
  y=read(R/f'destination-image-layout-relocatable-{lang}.json')
  assert y['passed'] and not y['final_VMA_or_LMA_proved'] and not y['absolute_placement_serialized']
  ly=elf_metadata(Path(y['object']),y['object_sha256']);assert ly['undefined_count']==218
  objects.append(ly)
  summary.append({'language':lang,'platform_bytes':x['object_bytes'],'platform_sha':x['object_sha256'],'layout_bytes':y['object_bytes'],'layout_sha':y['object_sha256'],'legacy_reset_in_platform':x['legacy_reset_in_platform'],'reset_pairs':[{k:p[k] for k in ['hi_offset','lo_offset','symbol','original_target','verified']} for p in reset['pc_relative_pairs']],'reset_direct_edges':[{k:j[k] for k in ['offset','bytes','rd','symbol','original_target','verified']} for j in reset['symbolic_jumps']],'layout_has_final_vma_lma_proof':y['final_VMA_or_LMA_proved']})
 strict=read(R/'strict-final-link-gate.json')
 assert strict['expected_rejection'] and strict['all_undefined_remain_fatal'] and not strict['executable_emitted']
 return {'sources':sources,'objects':objects,'platform_reset_summary':summary}

def candidate_valid(c):
 init=c['initializer'];ram=c['ram']
 if (init['type'],init['bytes'],init['flags'])!=('PROGBITS',136,2):return False
 if (ram['type'],ram['bytes'],ram['flags'])!=('NOBITS',35152,3):return False
 if min(init['alignment'],ram['alignment'])<4:return False
 if init['alignment']&(init['alignment']-1) or ram['alignment']&(ram['alignment']-1):return False
 if c['data_load']!=('initializer',0) or c['data_start']!=('ram',0) or c['bss_end']!=('ram',35152):return False
 if c['extra_writable'] or c['fake_content'] or not c['opaque_provenance']:return False
 if c['stack_defined'] or c['rom_defined'] or c['low_ram_defined'] or c['opaque_flash_defined']:return False
 if not c['old_bytes_preserved'] or not c['old_relocs_preserved'] or not c['fatal_remaining_und']:return False
 for origin,offset,width,boundary in c['aliases']:
  if origin!=0x20004000+offset:return False
  if boundary:
   if offset!=35152 or width!=0:return False
  elif offset<0 or width<0 or offset>=35152 or offset+width>35152:return False
 if set(c['remaining_und'])!=set(c['baseline_und'])-set(c['admitted_resolved']):return False
 return True

def cases():
 base={'initializer':{'type':'PROGBITS','bytes':136,'flags':2,'alignment':4},'ram':{'type':'NOBITS','bytes':35152,'flags':3,'alignment':4},'data_load':('initializer',0),'data_start':('ram',0),'bss_end':('ram',35152),'extra_writable':False,'fake_content':False,'opaque_provenance':True,'stack_defined':False,'rom_defined':False,'low_ram_defined':False,'opaque_flash_defined':False,'old_bytes_preserved':True,'old_relocs_preserved':True,'fatal_remaining_und':True,'aliases':[(0x20004180,384,4,False),(0x2000C950,35152,0,True)],'baseline_und':['data_start','data_load','bss_end','stack','rom','opaque'],'admitted_resolved':['data_start','data_load','bss_end'],'remaining_und':['stack','rom','opaque']}
 out=[]
 def run(label,change,expected):
  c=copy.deepcopy(base);change(c);result=candidate_valid(c);assert result==expected,label
  out.append({'case':label,'accepted':result,'expected':expected,'pass':True})
 run('proposed metadata shape, not implementation proof',lambda c:None,True)
 for label,group,key,value in [('initializer-short','initializer','bytes',135),('initializer-long','initializer','bytes',137),('initializer-writable','initializer','flags',3),('ram-materialized-as-progbits','ram','type','PROGBITS'),('ram-short-word','ram','bytes',35148),('ram-executable','ram','flags',7),('ram-unaligned','ram','alignment',2)]:
  run(label,lambda c,g=group,k=key,v=value:c[g].update({k:v}),False)
 for label,key,value in [('load-equals-destination','data_load',('ram',0)),('one-past-error','bss_end',('ram',35148)),('extra-RAM-object','extra_writable',True),('fake-zero-initializer','fake_content',True),('no-carrier-guard','opaque_provenance',False),('absolute-stack-provider','stack_defined',True),('absolute-ROM-provider','rom_defined',True),('low-RAM-provider-invented','low_ram_defined',True),('opaque-flash-invented','opaque_flash_defined',True),('old-code-drift','old_bytes_preserved',False),('old-reloc-drift','old_relocs_preserved',False),('ignore-remaining-UND','fatal_remaining_und',False),('alias-origin-mismatch','aliases',[(0x20004184,384,4,False)]),('alias-point-contained-access-crosses','aliases',[(0x2000C94C,35148,8,False)]),('one-past-not-storage','aliases',[(0x2000C950,35152,4,False)]),('unadmitted-UND-vanished','remaining_und',['stack','rom'])]:
  run(label,lambda c,k=key,v=value:c.update({k:v}),False)
 return out

def capture():
 assert not (HERE/'final-audit.json').exists(),'sealed: stop'
 data=collect();d=read(HERE/'design.json')
 assert 0x1A7E0-0x8000==0x127E0 and 0x1A868-0x1A7E0==136
 assert 0x2000C950-0x20004000==35152 and 35152-136==35016
 anchors={}
 text=(SRC/'target_reset_fidelity.c').read_text(encoding='utf-8-sig').splitlines()
 for needle in ['auipc gp,','auipc sp,','auipc a0,','addi a2, gp, 136','addi a0, gp, 136','auipc a1,','jal ra, sc_native_init','jal zero, __tsl9_rom_entry']:
  anchors[needle]=[i for i,line in enumerate(text,1) if needle in line]
 assert all(anchors.values())
 data.update({'schema':'r70-retained-memory-evidence-v1','phase':'R70 staged design review, current R69 product before R70 copy','baseline':{'round':69,'files':389,'model_inputs':259,'manifest_sha256':BASE,'undefined':218},'reset_source_line_anchors':anchors,'scope':'Existing reports/native reset source and ELF header/section/symbol metadata only; no original bytes, initialized contents, new native producer or target operation.','physical_readiness_proved':False,'toy_compilation_performed':False})
 write('evidence.json',data)
 tests=cases()
 write('validation.json',{'schema':'r70-synthetic-metadata-conditions-v1','cases':tests,'count':len(tests),'failures':0,'original_initializer_read':False,'target_executed':False,'new_parent_implementation_tested':False,'limit':'Synthetic section/symbol-set classification only; these cases do not implement a linker, inspect initializer contents, or prove the actual future memory layer.','observation_diagnostic':'Initial read-only receipt preview used len(undefined) although this layout receipt field is an integer. It stopped with TypeError after platform metadata output; corrected collection compares parsed ELF UND set and never repeats a target producer.'})
 print(json.dumps({'sources':len(data['sources']),'ELF_metadata_objects':len(data['objects']),'cases':len(tests),'failures':0,'baseline':BASE}))

def seal():
 assert not (HERE/'final-audit.json').exists(),'sealed: stop'
 e=read(HERE/'evidence.json');assert collect()=={k:e[k] for k in ['sources','objects','platform_reset_summary']}
 v=read(HERE/'validation.json');assert v['count']==len(cases()) and v['failures']==0
 assert set(p.name for p in HERE.iterdir())==set(MEMBERS)
 write('final-audit.json',{'schema':'r70-independent-memory-sections-final-v1','sealed':True,'phase':e['phase'],'baseline':e['baseline'],'input_guards':e['sources'],'compiled_object_guards':[{'path':o['path'],'bytes':o['bytes'],'sha256':o['sha256']} for o in e['objects']],'members':[{'path':n,**ident(HERE/n)} for n in MEMBERS],'non_build_files':6,'authored_files':3,'generated_receipts':3,'build_artifacts':0,'synthetic_metadata_cases':v['count'],'failures':0,'implementation_verified':False,'hardware_ready':False,'verdict':'Candidate memory representation is feasible under the explicit conditions; opaque retention and storage placement do not prove types, relocations, providers or physical readiness.','stop_rule':'No further package writes after receipt readback.','self_identity':'External size/SHA is returned after readback; no recursive self hash.'})
 f=read(HERE/'final-audit.json')
 for m in f['members']:assert ident(HERE/m['path'])=={k:m[k] for k in ['bytes','sha256']}
 assert guard()==f['input_guards'] and len(list(HERE.iterdir()))==6
 print(json.dumps({'sealed':True,'path':(HERE/'final-audit.json').as_posix(),**ident(HERE/'final-audit.json'),'non_build_files':6,'no_further_writes':True}))

if __name__=='__main__':
 assert len(sys.argv)==2 and sys.argv[1] in ['capture','seal']
 {'capture':capture,'seal':seal}[sys.argv[1]]()
