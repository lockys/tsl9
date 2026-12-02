"""Read-only source/ELF/set audit; never executes or emulates firmware."""
import argparse,hashlib,json,runpy,subprocess,sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;W=HERE.parents[2]
STAGE=W/'exports/v4160-callback-address-stage.json'
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
READER=W/'apk-analysis/tsl9-v4160-reachable-data-2026-10-21/integration-review/check-integration.py'
PRIOR=W/'apk-analysis/tsl9-v4160-contract-audit-2026-10-21/index-domains/report.json'
LOCAL=W/'apk-analysis/tsl9-v4160-data-contracts-2026-10-20/read-domains/local-read-proof.json'
LITERAL=W/'apk-analysis/tsl9-v4160-conditional-runtime-2026-10-21/literal-consumers/review.json'
R2='C:/Users/locky/Tools/radare2/bin/r2.exe';START=0x8000;END=0x1ac00
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(j):return (json.dumps(j,ensure_ascii=False,indent=2)+'\n').encode()
def load(p):return json.loads(p.read_bytes())
def need(v,m):
 if not v:raise AssertionError(m)
def meta(p):
 b=p.read_bytes();return dict(path=p.resolve().relative_to(W).as_posix(),bytes=len(b),sha256=sha(b))
def pin(p,h):need(sha(p.read_bytes())==h,'Pinned input '+p.name);return load(p)
def intervals(values):
 rows=[]
 for x in sorted(values):
  if rows and rows[-1][1]==x:rows[-1][1]=x+1
  else:rows.append([x,x+1])
 return rows
def row(b,x,y):return dict(originalVA=x,end_exclusive=y,bytes=y-x,file_offset=x-START,sha256=sha(b[x-START:y-START]))
def setrows(b,values):return [row(b,x,y) for x,y in intervals(values)]
def sx(x,n):return x-(1<<n) if x&(1<<(n-1)) else x
def word(b,p,n=4):return int.from_bytes(b[p-START:p-START+n],'little')
def pair(b,p):
 hi=word(b,p);lo=word(b,p+4)
 need(hi&127==23 and lo&127 in(3,19) and (hi>>7)&31==(lo>>15)&31,'Original own-HI pair')
 return (p+sx(hi&0xfffff000,32)+sx(lo>>20,12))&0xffffffff
CRITICAL={0xcedc:'97f7ff1f',0xcee0:'83c7c705',0xcee4:'c5cb',0xcee6:'17f7ff1f',0xceea:'03474705',0xceee:'9306f00f',0xcef6:'6318d706',
 0xcefa:'97f6ff1f',0xcefe:'9386e603',0xcf02:'83c63600',0xcf06:'17f7ff1f',0xcf0a:'03473703',0xcf0e:'fd16',0xcf10:'93f6f60f',0xcf1c:'bdc6',0xcf1e:'9546',0xcf20:'631ed704',
 0xcf24:'83465500',0xcf28:'93f7f7f8',0xcf2c:'f19a',0xcf2e:'93e61600',0xcf32:'a302d500',0xcf36:'2302f500',0xcf3a:'83474500',0xcf3e:'1207',0xcf40:'93861700',0xcf44:'bd8a',
 0xcf46:'c19b',0xcf48:'d58f',0xcf4a:'2302f500',0xcf4e:'97d70000',0xcf52:'9387a712',0xcf56:'3e97',0xcf58:'3697',0xcf5a:'83470700',0xcf7a:'0147',0xcf7c:'93767700',0xcf80:'9206',0xcf82:'93f7f7f8',0xcf86:'d58f',0xcf88:'7db7',
 0x17832:'83c72117',0x17836:'13962700',0x1783a:'97360000',0x1783e:'9386e62a',0x17842:'b296',0x17844:'9442',
 0xa146:'83c7010b',0xa14a:'13971700',0xa14e:'97170100',0xa152:'9387a79f',0xa156:'ba97',0xa158:'83d70700',
 0x12036:'178c0000',0x1203a:'130c2c60',0x12046:'83c70a00',0x1204a:'93151a00',0x1204e:'1946',0x12050:'be95',0x12052:'b3859503',0x12056:'8327cd03',0x1205c:'e295',0x1205e:'8297'}
def rawgate(b):
 for p,h in CRITICAL.items():need(b[p-START:p-START+len(bytes.fromhex(h))]==bytes.fromhex(h),f'Original critical operand {p:X}')
 need(pair(b,0xcf4e)==0x1a078 and pair(b,0x1783a)==0x1aae8 and pair(b,0xa14e)==0x1ab48 and pair(b,0x12036)==0x1a638,'Exact read/pointer bases')
def context(b,p,z):
 out=subprocess.run([R2,'-n','-q','-a','riscv','-b32','-m0x8000','-c',f'pDj {z} @ {p:#x}','-c','q',str(FW)],capture_output=True,text=True,check=True,timeout=40)
 rows=json.loads(out.stdout);cursor=p;result=[]
 for r in rows:
  n=4 if b[cursor-START]&3==3 else 2
  need(r['addr']==cursor and r['size']==n and bytes.fromhex(r['bytes'])==b[cursor-START:cursor-START+n] and r['opcode']!='invalid',f'r2 source boundary context={p:X} instruction={cursor:X}')
  result.append({k:r[k] for k in('addr','size','bytes','opcode','jump','fail') if k in r});cursor+=n
 need(cursor==p+z,'Full r2 context end');return dict(**row(b,p,p+z),instructions=result)
def fragment_gate(proposed,expected,code,source):
 seen=set()
 for x,y in proposed:
  need(x<y and set(range(x,y))<=source,'Fragment stays inside original source')
  cur=set(range(x,y));need(not(cur&code),'No code reclassified as RO');need(not(cur&seen),'No duplicate physical byte');seen|=cur
 need(seen==expected,'Exact available-read-domain storage difference')
def derive():
 s=load(STAGE);need(s['passed'] and s['receipt_sha256']=='4902657856615eb9ce94db4c88e93c8d462441067505c1256e7035dce44f77be','Fixed current stage')
 rp=Path(s['receipt']);need(sha(rp.read_bytes())==s['receipt_sha256'],'Actual receipt hash');j=load(rp);alloc=j['allocations'];need(len(alloc)==660,'Actual660')
 b=FW.read_bytes();need(len(b)==76800 and sha(b)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667','Original image')
 prior=pin(PRIOR,'5090485c84cc81adc978eb3ad1cb60ddcba955c039668ba81688090da3c2ecad')
 local=pin(LOCAL,'02cfe1168354229678c1ed0b46eb0b7687719eb07429a307bc70153591d5fc7d')
 literal=pin(LITERAL,'df41679c12e84c6877c34cc166ccb80642bc96a75eea3922c48e8c45ef298d2b')
 need(sha(READER.read_bytes())=='7bbbdfdb71d29b7db0b70e1cfb9e780a8f1f66223bd071be9338dc79f43e6d50','Frozen ELF parser');md=runpy.run_path(str(READER),run_name='sealed_ELF_parser_only')
 rawgate(b);source=set(range(START,END));code=set();ro=set();owner={};boundaries={};mode_rows={}
 for name,a in alloc.items():
  if a['kind']=='RAM':continue
  x=a['originalVA'];y=x+a['bytes'];cur=set(range(x,y));need(not(cur&set(owner)),'Unique current physical allocation')
  need(cur<=source,'All current FLASH inside original carrier')
  (code if a['kind']=='code' else ro).update(cur)
  for q in cur:owner[q]=(name,a['kind'])
  if a['kind']=='code':
   p=x
   while p<y:
    n=4 if b[p-START]&3==3 else 2;need(p+n<=y,'Actual code boundary');boundaries[p]=(n,name);p+=n
 for mode,m in j['modes'].items():
  op=Path(m['integrated_object']);wp=op.parent/'ADDRESS-WITNESS-ONLY.elf';e=md['elf'](op.read_bytes());we=md['elf'](wp.read_bytes())
  need(sha(e['raw'])==m['integrated_sha256'] and sha(we['raw'])==m['numeric_witness_sha256'],'Current mode hashes')
  need(len(e['relas'])==8280 and len(md['und'](e))==13,'Actual current RELA/UND')
  for n,a in alloc.items():
   if a['kind']=='RAM':continue
   z=we['byname'][n];x=a['originalVA'];need(z['address']==x and z['data']==b[x-START:x-START+a['bytes']] and z['size']==a['bytes'] and z['flags']==a['flags'],'Actual source/section flags/VA')
  for n in ('__tsl9v4160_address_1a078','__tsl9v4160_address_1aae8','__tsl9v4160_address_1ab48','__tsl9v4160_conditional_address_1a638'):need(md['named'](e,n)['index']==0,'Retained original data canonical UND')
  mode_rows[mode]=dict(object=meta(op),witness=meta(wp),RELA=8280,UND=13,all_current_FLASH_bytes_exact=True)
 need(mode_rows['c']['object']['sha256']==mode_rows['cpp']['object']['sha256'],'C/CPP actual identity')
 for p,h in CRITICAL.items():need(p in boundaries and boundaries[p][0]==len(bytes.fromhex(h)),'Critical reader is actual admitted instruction')
 # Source-bound scalar formula enumeration, not an interpreter or target execution.
 # A local input witness exists for each row/column: enable=1, selector=255,
 # countdown=2, row=r, packet4.low4=(column-1)&15, packet5=0, nonaliasing inputs.
 # CF20 row==5 path changes packet high bits only; other rows use CF7C packet rewrite.
 offsets=set();witness_rows=[]
 for r in range(256):
  for col in range(16):
   packet4=(col-1)&15
   rewritten=(packet4&0x8f) if r==5 else ((packet4&0x8f)|((r&7)<<4))
   newcol=(rewritten+1)&15;off=16*r+newcol;offsets.add(off)
   witness_rows.append([r,col,packet4,off])
 need(offsets==set(range(4096)),'Exact dense local formula range; no span approximation')
 d370={4*i+k for i in range(256) for k in range(4)};d176={2*i+k for i in range(256) for k in range(2)}
 need(d370==set(range(1024)) and d176==set(range(512)),'All read bytes include actual widths')
 roots=[(0x1a078,0xcf5a,1,offsets),(0x1aae8,0x17844,4,d370),(0x1ab48,0xa158,2,d176)]
 domains=[];allread=set()
 for base,pc,width,offs in roots:
  addresses={base+x for x in offs};inside=addresses&source;missing=addresses-source;new=inside-(code|ro);allread|=addresses
  overlaps=[]
  for name,a in alloc.items():
   if a['kind']=='RAM':continue
   hit=inside&set(range(a['originalVA'],a['originalVA']+a['bytes']))
   for x,y in intervals(hit):overlaps.append(dict(**row(b,x,y),section=name,kind=a['kind'],section_originalVA=a['originalVA'],section_offset=x-a['originalVA']))
  domains.append(dict(base=base,canonical=f'__tsl9v4160_address_{base:x}',read_PC=pc,read_width=width,local_read_byte_offsets_count=len(offs),local_read_byte_offsets_sha256=sha(enc(sorted(offs))),exact_dense_offsets_inclusive=[min(offs),max(offs)],
   source_intersection=setrows(b,inside),source_intersection_bytes=len(inside),existing_RO_bytes=len(inside&ro),existing_code_bytes=len(inside&code),existing_storage_intersections=overlaps,unexpressed_source_intervals=setrows(b,new),unexpressed_source_bytes=len(new),
   source_external_intervals=[dict(originalVA=x,end_exclusive=y,bytes=y-x,source_bytes_available=False) for x,y in intervals(missing)],source_external_bytes=len(missing),
   original_C_object_extent_proved=False,full_runtime_read_domain_closed=False,physical_read_reachability_or_index_lifetime_proved=False))
 insideall=allread&source;newall=insideall-(code|ro);proposed=intervals(newall);fragment_gate(proposed,newall,code,source)
 need(len(proposed)==17 and len(newall)==261 and not(insideall&code),'Actual exact delta and no code-as-data overlap')
 fragments=[]
 for x,y in proposed:
  support=[]
  for base,pc,width,offs in roots:
   hit=set(range(x,y))&{base+q for q in offs}
   if hit:support.append(dict(reader_base=base,read_PC=pc,coverage_intervals=intervals(hit),read_width=width))
  fragments.append(dict(**row(b,x,y),proposed_role='finite_original_source_read_window_fragment_not_whole_original_C_object',executable=False,reader_support=support))
 mutations=[]
 for label,p,mask in [('row_shift_changed',0xcf3e,4),('AND7_wrong_destination_a4',0xcf7c,0x80),('byte_read_width_changed',0xcf5a,0x1000),('table_base_changed',0xcf52,0x100000),('word_index_scale_changed',0x17836,0x100000),('halfword_width_changed',0xa158,0x7000)]:
  mb=bytearray(b);mb[p-START]^=mask&255
  if mask>255:
   n=len(bytes.fromhex(CRITICAL[p]));mb[p-START:p-START+n]=(word(b,p,n)^mask).to_bytes(n,'little')
  try:rawgate(mb)
  except AssertionError as ex:mutations.append(dict(case=label,PC=p,rejected=True,reason=str(ex)))
  else:raise AssertionError('Raw operand mutation accepted')
 for label,pp in [('omit_one_available_byte',[(proposed[0][0]+1,proposed[0][1])]+proposed[1:]),('outside_source_tail',proposed+[(END,END+1)]),('code_as_data',proposed+[(0xcf5a,0xcf5e)]),('duplicate_physical_storage',proposed+[proposed[0]])]:
  try:fragment_gate(pp,newall,code,source)
  except AssertionError as ex:mutations.append(dict(case=label,rejected=True,reason=str(ex)))
  else:raise AssertionError('Incorrect fragment set accepted')
 allgaps=source-(code|ro);remaining=allgaps-newall
 derived=literal['derived_pointer_1a638'];need(derived['base']==0x1a638 and not derived['callee_read_width_proved'],'No local source read width at1A638')
 return dict(schema='ID2966-retained-source-read-domain-review-v1',passed=True,blocking_findings=[],sources={n:meta(p) for n,p in [('stage_index',STAGE),('receipt',rp),('firmware',FW),('ELF_reader',READER),('known_writer_review',PRIOR),('prior_local_read_proof',LOCAL),('prior_literal_consumer',LITERAL)]},actual_modes=mode_rows,
  current=dict(allocations=660,semantic_RELA=8280,ELF_UND=13,source_bytes=76800,source_start=START,source_end_exclusive=END,code_bytes=len(code),RO_bytes=len(ro),represented_source_bytes=len(code|ro),all_unexpressed_source_bytes=len(allgaps),all_unexpressed_source_intervals=setrows(b,allgaps)),
  exact_local_offset_formation_1a078=dict(row_sample_PC=0xcf0a,row_width=1,row_RAM_address=pair(b,0xcf06),enable_RAM_address=pair(b,0xcedc),selector_RAM_address=pair(b,0xcee6),countdown_RAM_address=pair(b,0xcefa)+3,row_domain=list(range(256)),row_scale_PC=0xcf3e,row_scale=16,column_sample_PC=0xcf3a,column_formula='(fresh_packet4+1)&15',column_domain=list(range(16)),AND7_PC=0xcf7c,AND7_destination='a3; rewrites packet bits, not indexed row a4',
   normal_entry_local_input_witness=dict(enable=1,selector=255,countdown=2,row='0..255',packet4_low4='(desired_column-1)&15',packet5=0,branch_path='CEDC -> CEE4 fall -> CEF6 fall -> CF02/CF0A -> CF1C fall -> row5:CF24..CF36, other:CF7C..CF88 -> CF36..CF5A',
    assumptions=['Entry/control and address computations follow the displayed original instructions.','Input packet storage does not alias the sampled RAM globals during this straight local witness path.','Inputs are an architectural/local operand model, not proof that all values occur on a physical device.']),
   all_4096_offsets_enumerated=True,enumerated_witness_count=len(witness_rows),scalar_witness_rows_sha256=sha(enc(witness_rows)),postread_or_other_path_index_bounds_assumed=False),
  reader_domains=domains,available_read_source_union=dict(**row(b,min(insideall),max(insideall)+1),bytes_in_set=len(insideall),existing_RO_bytes=len(insideall&ro),existing_code_bytes=len(insideall&code)),
  proposed_source_fragments=fragments,proposed_source_fragment_bytes=len(newall),proposed_source_fragment_count=len(proposed),remaining_source_outside_this_proposal=dict(bytes=len(remaining),intervals=setrows(b,remaining)),
  excluded_independent_reader_1a638=dict(base=0x1a638,materialization_PC=0x12036,parameter_pointer_add_PC=0x1205c,indirect_call_PC=0x1205e,nominal_slot=0x4003c,caller_a2=6,derived_pointer_formula=derived['derived_pointer_formula'],local_dereference_of_source_pointer_proved=False,callee_read_width_proved=False,independent_read_domain_admitted=False,
   incidental_coverage_by_1a078_domain=True,reason='Only address passed to opaque callee; a2=6 is not a local read width. Its bytes may be admitted solely through the independently proved1A078 byte-read window.'),
  decision=dict(source_backed_finite_RO_fragment_admission_supported=True,admission_scope='All and only the17 unrepresented source intersections (261B) of the three actual local read-byte sets; originalVA fixed, once per physical byte.',
   no_code_reclassified=True,existing_RO_and_code_storage_must_be_reused_unchanged=True,not_padding_inference=True,whole_original_C_object_proved=False,source_external_bytes_synthesized=False,source_external_union_bytes=len(allread-source),
   original_runtime_bounds_alias_resident_IRQ_and_physical_read_safety_closed=False,automatic_canonical_definition_or_UND_reduction_proposed=False,native_BIN_or_OTA_claim=False),
  source_contexts=[context(b,p,z) for p,z in[(0xcedc,186),(0x17832,20),(0xa146,22),(0x1202e,56)]],critical_raw_fields=[dict(PC=p,raw_hex=h) for p,h in sorted(CRITICAL.items())],negative_fixtures=mutations,
  target_execution=False,emulation=False,network=False,hardware=False,native_generated=False,ROOT_modified=False,D_modified=False)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--check',action='store_true');a=ap.parse_args();j=derive();bb=enc(j);p=HERE/'report.json'
 if a.check:
  need(p.read_bytes()==bb,'Exact readonly report replay');s=load(HERE/'seal.json');need(s['passed'],'Own seal passed')
  for r in s['members']:
   b=(HERE/r['path']).read_bytes();need(len(b)==r['bytes'] and sha(b)==r['sha256'],'Own byte-exact seal member')
 else:need(not(HERE/'seal.json').exists(),'No sealed overwrite');p.write_bytes(bb)
 print(json.dumps(dict(passed=True,readonly=a.check,actual_allocations=660,RELA=8280,UND=13,source_fragment_bytes=j['proposed_source_fragment_bytes'],source_fragment_count=j['proposed_source_fragment_count'],remaining_source_bytes=j['remaining_source_outside_this_proposal']['bytes'],negative_count=len(j['negative_fixtures']))))
if __name__=='__main__':main()
