"""Bounded original IRQ entry/return static audit. No CPU execution/emulation."""
import argparse,collections,hashlib,json,runpy,subprocess,sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;W=HERE.parents[2]
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
STAGE=W/'exports/v4160-retained-data-stage.json'
PLAN=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-native-stage/plan.json'
PRIOR=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-review/vector-review.json'
PLATFORM=W/'apk-analysis/tsl9-v4160-platform-contracts-2026-10-21/irq-memory/contract.json'
READER=W/'apk-analysis/tsl9-v4160-reachable-data-2026-10-21/integration-review/check-integration.py'
R2='C:/Users/locky/Tools/radare2/bin/r2.exe'
REG=['zero','ra','sp','gp','tp','t0','t1','t2','s0','s1','a0','a1','a2','a3','a4','a5','a6','a7','s2','s3','s4','s5','s6','s7','s8','s9','s10','s11','t3','t4','t5','t6']
ORDER=[1,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31]
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(j):return (json.dumps(j,indent=2,ensure_ascii=False)+'\n').encode()
def load(p):return json.loads(p.read_bytes())
def need(v,m):
 if not v:raise AssertionError(m)
def meta(p):
 b=p.read_bytes();return dict(path=p.resolve().relative_to(W).as_posix(),bytes=len(b),sha256=sha(b))
def pin(p,h):need(sha(p.read_bytes())==h,'Pinned '+p.name);return load(p)
def span(b,x,y):return dict(originalVA=x,end_exclusive=y,bytes=y-x,file_offset=x-0x8000,sha256=sha(b[x-0x8000:y-0x8000]))
def sx(x,n):return x-(1<<n) if x&(1<<(n-1)) else x
def word(b,p,n=4):return int.from_bytes(b[p-0x8000:p-0x8000+n],'little')
def pair(b,p):
 h=word(b,p);lo=word(b,p+4);need(h&127==23 and lo&127==19 and (h>>7)&31==(lo>>15)&31,'Own HI-ADDI')
 return (p+sx(h&0xfffff000,32)+sx(lo>>20,12))&0xffffffff
def stack_ins(x,n):
 """Raw standard RV32/C integer stack operands, not target interpretation."""
 out=[];delta=0
 if n==4:
  op=x&127;rs=(x>>15)&31;rd=(x>>7)&31;f=(x>>12)&7
  if op==19 and f==0 and rd==rs==2:delta=sx(x>>20,12)
  if rs==2 and op in(3,35):
   width={0:1,1:2,2:4,4:1,5:2}.get(f)
   if width:
    off=sx(x>>20,12) if op==3 else sx(((x>>25)<<5)|((x>>7)&31),12)
    out.append(dict(operation='load' if op==3 else'store',register=rd if op==3 else(x>>20)&31,offset=off,width=width))
 else:
  q=x&3;f=x>>13;rd=(x>>7)&31
  if q==1 and f==0 and rd==2:delta=sx((((x>>12)&1)<<5)|((x>>2)&31),6)
  if q==1 and f==3 and rd==2:delta=sx((((x>>12)&1)<<9)|(((x>>6)&1)<<4)|(((x>>5)&1)<<6)|(((x>>3)&3)<<7)|(((x>>2)&1)<<5),10)
  if q==2 and f==2:out.append(dict(operation='load',register=rd,offset=(((x>>12)&1)<<5)|(((x>>4)&7)<<2)|(((x>>2)&3)<<6),width=4))
  if q==2 and f==6:out.append(dict(operation='store',register=(x>>2)&31,offset=(((x>>9)&15)<<2)|(((x>>7)&3)<<6),width=4))
 return delta,out
def written(x,n):
 if n==4:return {(x>>7)&31}-{0} if x&127 in(3,0x13,0x33,0x37,0x17,0x6f,0x67,0x73) else set()
 q=x&3;f=x>>13;rd=(x>>7)&31
 if q==0 and f in(0,2):return {8+((x>>2)&7)}
 if q==1:
  if f==1:return {1}
  if f in(0,2,3):return {rd}-{0}
  if f==4:return {8+((x>>7)&7)}
 if q==2:
  if f in(0,2):return {rd}-{0}
  if f==4:
   if (x>>2)&31:return {rd}-{0}
   if (x>>12)&1 and rd:return {1}
 return set()
def csr(x):return dict(CSR=x>>20,operation={1:'CSRRW_write',2:'CSRRS_set_bits',3:'CSRRC_clear_bits',5:'CSRRWI_write',6:'CSRRSI_set_bits',7:'CSRRCI_clear_bits'}.get((x>>12)&7,'other'),rd=(x>>7)&31,rs1=(x>>15)&31)
def rows(b,p,z):
 o=subprocess.run([R2,'-n','-q','-a','riscv','-b32','-m0x8000','-c',f'pDj {z} @ {p:#x}','-c','q',str(FW)],capture_output=True,text=True,check=True,timeout=40);rr=json.loads(o.stdout);cur=p;result=[]
 for r in rr:
  n=4 if b[cur-0x8000]&3==3 else 2
  need(r['addr']==cur and r['size']==n and bytes.fromhex(r['bytes'])==b[cur-0x8000:cur-0x8000+n] and r['opcode'] not in('invalid','illegal'),f'Actual r2 boundary {cur:X}')
  result.append(dict(PC=cur,width=n,raw_hex=r['bytes'],disassembly=r['opcode']));cur+=n
 need(cur==p+z,'Exact r2 source end');return result
def facts(b,rr,entry,direct):
 ins={r['PC']:r for r in rr};edges={};calls=[];terms=[];outside=[];stack=[];deltas=[];writes=set();cs=[]
 for p,r in ins.items():
  n=r['width'];x=word(b,p,n);nxt=p+n;d=direct(p,n,x);succ=[];delta,access=stack_ins(x,n);writes|=written(x,n)
  if delta:deltas.append(dict(PC=p,delta=delta,raw_hex=r['raw_hex']))
  for a in access:stack.append(dict(PC=p,**a,register_name=REG[a['register']],raw_hex=r['raw_hex']))
  if n==4 and x&127==0x73 and (x>>12)&7:cs.append(dict(PC=p,raw_hex=r['raw_hex'],**csr(x)))
  if n==4 and x==0x30200073:terms.append(dict(PC=p,kind='MRET',successors=[]))
  elif d:
   typ,t=d;conditional=typ in(16,44);call=(n==4 and (x>>7)&31!=0 and x&127==0x6f) or(n==2 and x&3==1 and x>>13==1)
   if conditional:succ=[t,nxt]
   elif call:succ=[nxt];calls.append(dict(PC=p,kind='direct_call',target=t,link_register=1,return_PC=nxt))
   else:succ=[t]
   for q in succ:
    if q not in ins:outside.append(dict(PC=p,target=q,kind='conditional_or_tail_edge',raw_hex=r['raw_hex']))
  elif n==4 and x&127==0x67:
   rd=(x>>7)&31;rs=(x>>15)&31;off=sx(x>>20,12)
   if rd:succ=[nxt];calls.append(dict(PC=p,kind='indirect_call',base_register=rs,base_register_name=REG[rs],displacement=off,link_register=rd,return_PC=nxt))
   else:terms.append(dict(PC=p,kind='RET' if rs==1 and off==0 else'indirect_tail',base_register=rs,displacement=off))
  elif n==2 and x&3==2 and x>>12 in(8,9) and not((x>>2)&31) and (x>>7)&31:
   rs=(x>>7)&31
   if x>>12==9:succ=[nxt];calls.append(dict(PC=p,kind='indirect_call',base_register=rs,base_register_name=REG[rs],displacement=0,link_register=1,return_PC=nxt))
   else:terms.append(dict(PC=p,kind='RET' if rs==1 else'indirect_tail',base_register=rs,displacement=0))
  else:
   succ=[nxt]
   if nxt not in ins:outside.append(dict(PC=p,target=nxt,kind='linear_fallthrough',raw_hex=r['raw_hex']))
  edges[p]=[q for q in succ if q in ins]
 # Finite CFG/stack arithmetic; opaque calls' normal return/SP preservation is a hypothesis.
 states={entry:{0}};q=collections.deque([entry])
 while q:
  p=q.popleft();delta=stack_ins(word(b,p,ins[p]['width']),ins[p]['width'])[0]
  for target in edges[p]:
   new={v+delta for v in states[p]};need(all(-4096<v<4096 for v in new),'No unbounded stack cycle hidden')
   diff=new-states.get(target,set())
   if diff:states.setdefault(target,set()).update(diff);q.append(target)
 reachable=set(states);need(reachable==set(ins),'All focused source instructions reachable; no first-terminal truncation')
 for t in terms:t['software_SP_deltas_at_terminal']=sorted(states[t['PC']])
 stores=[a for a in stack if a['operation']=='store' and a['width']==4];loads=[a for a in stack if a['operation']=='load' and a['width']==4]
 return dict(entry=entry,span=span(b,min(ins),max(ins)+ins[max(ins)]['width']),instruction_count=len(rr),reachable_instruction_count=len(reachable),reachable_bytes=sum(ins[p]['width']for p in reachable),holes=[],
  local_stack_changes=deltas,stack_accesses=stack,own_word_store_registers=[REG[r]for r in sorted({a['register']for a in stores})],word_stack_load_registers=[REG[r]for r in sorted({a['register']for a in loads})],
  locally_written_GPRs=[REG[r]for r in sorted(writes)],locally_written_GPRs_without_own_word_store=[REG[r]for r in sorted(writes-{a['register']for a in stores}-{2})],calls=calls,terminals=terms,CSR_operations=cs,outside_direct_or_fallthrough_edges=outside,
  first_terminal_PC=min((t['PC']for t in terms),default=None),reachable_bytes_after_first_terminal=sum(r['width']for p,r in ins.items() if terms and p>min(t['PC']for t in terms)),
  CFG_edges=[dict(PC=p,successors=edges[p])for p in sorted(edges)],instructions=rr,normal_return_and_callee_SP_noninterference_assumed_for_call_continuations=True,original_C_ABI_proved=False)
def frame_gate(b):
 need(pair(b,0x186aa)==0x20004000 and pair(b,0x186b2)==0x20010000 and pair(b,0x186ba)==0x1ab60 and pair(b,0x186e2)==0x2000c958,'Reset actual GP/SP/initializer/BSS pointers')
 for e,spdec,firststore,firstload,spinc,mret in[(0x8498,0x8498,0x849a,0x84de,0x8518,0x851a),(0x8448,None,None,0x8456,0x8490,0x8492)]:
  if spdec:need(stack_ins(word(b,spdec,2),2)[0]==-128,'Save frame decrement128')
  if firststore:
   need([stack_ins(word(b,firststore+2*i,2),2)[1]for i in range(29)]==[[dict(operation='store',register=r,offset=4+4*i,width=4)]for i,r in enumerate(ORDER)],'Exact29 register stores/offsets')
  need([stack_ins(word(b,firstload+2*i,2),2)[1]for i in range(29)]==[[dict(operation='load',register=r,offset=4+4*i,width=4)]for i,r in enumerate(ORDER)],'Exact29 live register reloads/offsets')
  need(stack_ins(word(b,spinc,2),2)[0]==128 and word(b,mret)==0x30200073,'Frame increment128/MRET')
 need(stack_ins(word(b,0x8450,2),2)[1]==[dict(operation='load',register=11,offset=0,width=4)],'Inherited MEPC slot0')
 for p,c,op,rs in[(0x844c,0x804,'CSRRS_set_bits',11),(0x8452,0x341,'CSRRW_write',11),(0x186fa,0xbc0,'CSRRW_write',5),(0x18700,0x804,'CSRRW_write',5),(0x1870c,0x300,'CSRRS_set_bits',5),(0x1871c,0x305,'CSRRW_write',5),(0x1872c,0x341,'CSRRW_write',5)]:
  v=csr(word(b,p));need(v==dict(CSR=c,operation=op,rd=0,rs1=rs),f'Exact CSR operation {p:X}')
 need(word(b,0x8448)==0x02000593,'CSR804 OR mask32')
 need(word(b,0x84d4)==0x18018593 and word(b,0x84d8,2)==0x4188 and word(b,0x84da)==0x000500e7,'GP384 callback pointer/RA84DE without guard')
 need(word(b,0x1873e)==0x200007b7 and word(b,0x18742,2)==0x43dc and word(b,0x18744,2)==0x9782 and word(b,0x18746)==0x30200073,'RAM4 wrapper JALR and MRET')
 need(word(b,0x186f8,2)==0x42fd and word(b,0x186fe,2)==0x428d,'BC0=31/804=3 input constants')
 need(word(b,0x18704)==0x000022b7 and word(b,0x18708)==0x88828293,'MSTATUS OR0x1888 input')
 need(pair(b,0x18710)==0x8038 and word(b,0x18718)==0x0032e293 and pair(b,0x18724)==0x9008,'mtvec8038 OR3 and MEPC9008')
 need(word(b,0x18730)==0x0d12706f,'Reset no-link JAL40000; no fallthrough18734')
def derive():
 ss=load(STAGE);rp=W/ss['receipt'];need(ss['passed'] and ss['receipt_sha256']=='cbdd8d63e127be93558b8c6d441e2810ad05bf0b4375ec6b691a4b3e24055805' and sha(rp.read_bytes())==ss['receipt_sha256'],'Current fixed681 receipt')
 j=load(rp);alloc=j['allocations'];need(len(alloc)==681,'Actual681')
 b=FW.read_bytes();need(len(b)==76800 and sha(b)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667','Original firmware')
 plan=pin(PLAN,'9b013607651f7e1da29d0d306ce9a246fbb686d5a441793d30bcd5f97ed22a46');prior=pin(PRIOR,'926e3cc72e1b5e37d6a043199ea77c7bc89f33c4d075542fa05958b036ff48c4');platform=pin(PLATFORM,'1bd3d1a1d5b923bb4f589db16be436d15578accdc6f0d9e0215c0407cfd30d93')
 need(sha(READER.read_bytes())=='7bbbdfdb71d29b7db0b70e1cfb9e780a8f1f66223bd071be9338dc79f43e6d50','Frozen ELF parser');md=runpy.run_path(str(READER),run_name='sealed_ELF_integer_parser_only');modes={}
 for mode,m in j['modes'].items():
  op=Path(m['integrated_object']);wp=op.parent/'ADDRESS-WITNESS-ONLY.elf';e=md['elf'](op.read_bytes());we=md['elf'](wp.read_bytes());need(sha(e['raw'])==m['integrated_sha256'] and sha(we['raw'])==m['numeric_witness_sha256'] and len(e['relas'])==8280 and len(md['und'](e))==1,'Actual current objects/RELA/UND')
  for n,a in alloc.items():
   if a['kind']=='RAM':continue
   v=a['originalVA'];s=we['byname'][n];need(s['address']==v and s['size']==a['bytes'] and s['flags']==a['flags'] and s['data']==b[v-0x8000:v-0x8000+a['bytes']],'Current admitted original bytes/VA/flags')
  modes[mode]=dict(object=meta(op),witness=meta(wp),allocations=681,RELA=8280,UND=1,all_admitted_FLASH_bytes_exact=True)
 need(modes['c']['object']['sha256']==modes['cpp']['object']['sha256'],'Actual C/CPP equality');frame_gate(b)
 captures=[]
 for a in plan['sections']:
  x=a['originalVA'];z=a['bytes'];need(sha(b[x-0x8000:x-0x8000+z])==a['sha256'],'Original vector component span')
  if a['kind']=='code' and (a['name'].split('.')[-1].startswith(('handler_','stub_'))):captures.append(facts(b,rows(b,x,z),x,md['direct']))
 h={r['entry']:r for r in captures};need(len(h)==10,'Six handlers and four local stubs')
 for e in(0x8448,0x8498,0x979e,0x12c24,0x16fb6,0x19bd4):
  old=next(x for x in prior['handlers']if x['entry']==e);need(h[e]['instruction_count']==old['reachable_instruction_count'] and h[e]['reachable_bytes']==old['reachable_bytes'],'Fresh original complete handler CFG agrees with sealed capture')
 need(h[0x979e]['reachable_bytes_after_first_terminal']==338,'979E cold reachable tail after first MRET preserved')
 need({t['PC']for t in h[0x12c24]['terminals']}=={0x12c50,0x12c54},'12C24 two return paths not truncated')
 callee_targets=sorted({c['target']for r in captures for c in r['calls']if c['kind']=='direct_call'});callees=[]
 for target in callee_targets:
  choices=[a for a in alloc.values()if a['kind']=='code' and a['originalVA']==target];need(len(choices)==1,'Exact actual callee allocation')
  a=choices[0];callees.append(facts(b,rows(b,target,a['bytes']),target,md['direct']))
 vector=[]
 for i in range(82):
  p=0x8038+4*i;t=word(b,p);old=prior['table'][i];need(t==old['original_word'],'Original captured pointer word')
  vector.append(dict(captured_word_index=i,word_PC=p,target=t,raw_hex=b[p-0x8000:p-0x8000+4].hex(),classification=old['classification'],logical_IRQ_identity='unproved'))
 # Every pool instruction is checked, but82 captured words are not a hardware table count.
 pool=[dict(PC=p,raw_hex=b[p-0x8000:p-0x8000+2].hex(),target=md['direct'](p,2,word(b,p,2))[1])for p in range(0x18638,0x186aa,2)]
 need(len(pool)==57 and all(r['PC']==r['target']and r['raw_hex']=='01a0'for r in pool),'57 distinct original self loops')
 all_direct_to_18734=[]
 for a in alloc.values():
  if a['kind']!='code':continue
  p=a['originalVA'];end=p+a['bytes']
  while p<end:
   n=4 if b[p-0x8000]&3==3 else 2;need(p+n<=end,'Admitted whole instruction');d=md['direct'](p,n,word(b,p,n))
   if d and d[1]==0x18734:all_direct_to_18734.append(dict(PC=p,type=d[0],target=d[1]))
   p+=n
 fm=load(HERE/'frame-map.json');need(fm['source_sha256']==sha(b) and fm['register_order']==[REG[r]for r in ORDER],'Frame-map source/register order')
 need(fm['restore8448']==dict(SP_decrement=None,CSR804_OR_PC=0x844c,CSR804_OR_mask=32,MEPC_frame_load_PC=0x8450,MEPC_frame_offset=0,MEPC_write_PC=0x8452,SP_plus128_PC=0x8490,MRET_PC=0x8492),'Frame-map inherited-frame sites')
 for k,v in dict(SP_minus128_PC=0x8498,MEPC_saved_or_restored_locally=False,callback_slot_expression='inputGP+384',callback_slot_if_GP20004000=0x20004180,slot_address_a1_PC=0x84d4,pointer_load_a0_PC=0x84d8,call_PC=0x84da,call_width=4,link_RA=0x84de,null_or_validity_branch_present=False,SP_plus128_PC=0x8518,MRET_PC=0x851a,frame_offsets_not_explicitly_accessed=[0,120,124]).items():need(fm['save8498'][k]==v,'Frame-map callback/rawsites '+k)
 for entry in(0x8448,0x8498):
  m=next(r for r in fm['frames']if r['entry']==entry);need(m['sha256']==h[entry]['span']['sha256'],'Frame map source span')
  expected=[dict(PC=r['PC'],operation={'load':'lw','store':'sw'}[r['operation']],register=r['register_name'],frame_offset=r['offset'],width=r['width'],raw_hex=r['raw_hex'])for r in h[entry]['stack_accesses']]
  need(m['stack_accesses']==expected,'Frame map exact raw stack map')
 negatives=[]
 for name,p,n,mask in[('save_frame_wrong_delta',0x8498,2,0x40),('save_RA_wrong_slot',0x849a,2,0x200),('restore_RA_wrong_register',0x8456,2,0x80),('callback_tail_without_RA',0x84da,4,0x80),('MEPC_slot_wrong_offset',0x8450,2,0x10),('MEPC_set_instead_write',0x8452,4,0x3000),('CSR804_write_instead_set',0x844c,4,0x3000),('RAM4_tail_without_RA',0x18744,2,0x1000),('MSTATUS_overwrite_not_OR',0x1870c,4,0x3000),('mtvec_mode_bits_changed',0x18718,4,0x200000),('MRET_changed_to_RET',0x851a,4,0x30208014),('reset_JAL_links_RA',0x18730,4,0x80)]:
  mb=bytearray(b);mb[p-0x8000:p-0x8000+n]=(word(b,p,n)^mask).to_bytes(n,'little')
  try:frame_gate(mb)
  except AssertionError as ex:negatives.append(dict(case=name,PC=p,rejected=True,reason=str(ex)))
  else:raise AssertionError('Accepted frame/CSR operand mutation '+name)
 return dict(schema='ID2966-original-IRQ-frame-static-contract-v1',passed=True,blocking_findings=[],sources={n:meta(p)for n,p in [('stage',STAGE),('receipt',rp),('firmware',FW),('original_vector_plan',PLAN),('original_vector_review',PRIOR),('prior_platform_contract',PLATFORM),('ELF_reader',READER),('frame_map',HERE/'frame-map.json')]},actual_modes=modes,
  vector_capture=dict(**span(b,0x8038,0x8180),captured_words=82,full_logical_or_physical_vector_extent_proved=False,words=vector,nondefault_unique_body_targets=[0x8448,0x8498,0x979e,0x12c24,0x16fb6,0x19bd4,0x1873e],default_pool=pool),
  entry_body_contracts=captures,one_hop_actual_direct_callees=callees,
  reset=dict(span=span(b,0x186aa,0x18734),instructions=rows(b,0x186aa,138),SP_numeric=0x20010000,GP_numeric=0x20004000,initializer_bytes=128,BSS_end=0x2000c958,
   CSR_operations=[dict(PC=p,**csr(word(b,p)),source_value=v,source_value_kind=k)for p,v,k in[(0x186fa,31,'known immediate'),(0x18700,3,'known immediate'),(0x1870c,0x1888,'OR mask; prior mstatus bits retained'),(0x1871c,0x803b,'vector address OR3'),(0x1872c,0x9008,'continuation address')]],
   clock_call_PC=0x18720,clock_entry=0x1874a,tail_JAL_x0_PC=0x18730,tail_target=0x40000,adjacent_MRET_18734_is_not_reset_fallthrough=True,known_admitted_direct_targets_to_18734=all_direct_to_18734,
   original_incoming_mstatus_value_known=False,BC0_804_physical_effects_proved=False,mtvec_mode3_semantics_proved=False,hardware_auto_save_proved=False),
  interpretation=dict(restore8448='Consumes an inherited128B frame: MEPC at0 and29 GPRs at4..116; no local frame producer. CSR804 OR32 occurs before frame reads. GP is not restored; SP advances128.',
   save8498='Locally allocates128, stores29 GPRs, then calls live *(GP+384) using a0 with a1=slot address. No NULL/validity branch. Restores live words andSP; MEPC/mstatus not locally saved/restored.',
   RAM4_1873e='No software stack/save. Loads RAM20000004 intoa5; C.JALR18744 writesRA18746; MRET18746 follows a normal callback return. Pointer provenance, callback ABI and preservation unproved.',
   handler979e='Onlys0/s1/s2 saved in16B own frame. FirstMRET9802 is followed by338 reachable sourcebytes selected by branches; all return to common epilogue. RA/callerGPR preservation needs external hardware/callee conditions.',
   handler12c24='Fast zero-status path MRET12C54 with no frame. Nonzero path uses32B local data, calls18D78 and12BC8, restoresSP andMRET12C50; no softwareGPR/RA saves.',
   handler16fb6='No own stack/register frame; modifiesa4/a5 andGP360 flag bits thenMRET16FFE. Interrupt preservation is external.',
   handler19bd4='No own stack/register frame; writesGP392 andcalls18E86/19296/19272 beforeMRET19BEC. Calls alterRA andcallee register effects are not interrupt preservation.',
   ordinary_callee18d78='A direct callee of12C24, not a vector target. Its complete164B original span andRET paths are reported separately; ordinary RET/link behavior is notMRET/IRQABI.'),
  required_unproved_conditions=['What hardware CSR804=3 andCSRBC0=31 do to automatic GPR/CSR saving, nesting andstack ownership.','Who creates8448 inherited frame includingMEPC0; howGP/SP/frame memory andalignment are supplied.','Indirect pointer values/lifetime andcallee normal-return,SP/GP/CSR preservation, including callback writes to saved words.','MSTATUS initial bits andactual MRET/mtvec mode3 physical semantics.','Interrupt re-entry/nesting andactual vector dispatch mapping/extent.','Physical RAM/stack/MMIO capacity andresident40000 entry/return contract.'],
  negative_operand_fixtures=negatives,frame_model_is_not_hardware_ISR_or_CPU_stepper=True,IRQ_ABI_proved=False,physical_platform_proved=False,target_execution=False,emulation=False,network=False,hardware=False,native_generated=False,ROOT_modified=False,D_modified=False)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--check',action='store_true');a=ap.parse_args();j=derive();bb=enc(j);p=HERE/'report.json'
 if a.check:
  need(p.read_bytes()==bb,'Readonly exact report');seal=load(HERE/'seal.json');need(seal['passed'],'Seal passed')
  for r in seal['members']:
   b=(HERE/r['path']).read_bytes();need(len(b)==r['bytes']and sha(b)==r['sha256'],'Own seal readback')
 else:need(not(HERE/'seal.json').exists(),'No sealed overwrite');p.write_bytes(bb)
 print(json.dumps(dict(passed=True,readonly=a.check,allocations=681,RELA=8280,UND=1,entry_contracts=len(j['entry_body_contracts']),direct_callee_contracts=len(j['one_hop_actual_direct_callees']),negative_count=len(j['negative_operand_fixtures']),IRQ_ABI_proved=False)))
if __name__=='__main__':main()
