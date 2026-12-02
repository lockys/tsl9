"""Static original operand/CFG/ELF audit. No instruction execution/emulation."""
import argparse, collections, hashlib, json, runpy, struct, subprocess, sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;W=HERE.parents[2]
STAGE=W/'exports/v4160-residual-entry-stage.json'
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
READER=W/'apk-analysis/tsl9-v4160-reachable-data-2026-10-21/integration-review/check-integration.py'
R2='C:/Users/locky/Tools/radare2/bin/r2.exe';GP=0x20004000
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_bytes())
def enc(j):return (json.dumps(j,ensure_ascii=False,indent=2)+'\n').encode()
def need(v,m):
 if not v:raise AssertionError(m)
def meta(p):
 b=p.read_bytes();return dict(path=p.resolve().relative_to(W).as_posix(),bytes=len(b),sha256=sha(b))
def sx(v,n):return v-(1<<n) if v&(1<<(n-1)) else v
def u(b,p,n=4):return int.from_bytes(b[p-0x8000:p-0x8000+n],'little')
def imm(w):return sx(w>>20,12)
def store(w):return dict(opcode=w&127,width={0:1,1:2,2:4}.get((w>>12)&7),rs1=(w>>15)&31,rs2=(w>>20)&31,offset=sx(((w>>25)<<5)|((w>>7)&31),12))
def cli(h):
 need(h&0xe003==0x4001,'C.LI');return dict(rd=(h>>7)&31,value=sx(((h>>12)&1)*32+((h>>2)&31),6))
def pair(b,p):
 h=u(b,p);lo=u(b,p+4);need(h&127==23 and lo&127 in(3,19) and (h>>7)&31==(lo>>15)&31,'Actual HI/LOW')
 return (p+sx(h&0xfffff000,32)+imm(lo))&0xffffffff
def rawgate(b):
 need(pair(b,0x186aa)==GP and pair(b,0x186e2)==0x2000c958,'Reset GP/end')
 x=u(b,0x186de);need(x&127==19 and (x>>7)&31==10 and (x>>15)&31==3 and imm(x)==128,'BSS startGP128')
 need(store(u(b,0x186ee))==dict(opcode=35,width=4,rs1=10,rs2=0,offset=0),'Actual BSS SWzero')
 need(u(b,0x186ea)==0x00b57763 and u(b,0x186f2,2)==0x0511 and u(b,0x186f4)==0xfeb56de3,'Actual BSS unsigned guard/word step/backedge')
 for p,off in ((0x17832,370),(0xa0f2,176),(0xa33a,176),(0xa146,176)):
  x=u(b,p);need((x&127,(x>>12)&7,(x>>15)&31,imm(x))==(3,4,3,off),'Fresh U8 counter load')
 for p,off in ((0x17868,370),(0xa0fa,176),(0xa344,176)):
  need(store(u(b,p))==dict(opcode=35,width=1,rs1=3,rs2=15,offset=off),'Exact direct counter SB')
 need(u(b,0x17856,2)==0x0785 and cli(u(b,0x17858,2))==dict(rd=14,value=7) and u(b,0x1785a)==0x02e7e7b3,'Post-read signed REM7 on nonnegativei+1')
 for p in (0xa0f6,0xa33e):need(u(b,p,2)==0x0785 and u(b,p+2,2)==0x8b8d,'Increment and mask3 writer')
 need(u(b,0x17836)==0x00279613 and pair(b,0x1783a)==0x1aae8 and u(b,0x17844,2)==0x4294,'u8*4 then LW')
 need(u(b,0xa14a)==0x00179713 and pair(b,0xa14e)==0x1ab48 and (u(b,0xa158)&0x707f)==0x5003,'u8*2 then LHU')
 need(cli(u(b,0xa384,2))==dict(rd=12,value=5) and cli(u(b,0xa386,2))==dict(rd=11,value=0),'Requested five-byte zero')
 x=u(b,0xa388);need((x&127,(x>>7)&31,(x>>15)&31,imm(x))==(19,10,3,172),'GP172 dest crossescounter176')

def read_context(b,pc,z):
 out=subprocess.run([R2,'-n','-q','-a','riscv','-b32','-m0x8000','-c',f'pDj {z} @ {pc:#x}','-c','q',str(FW)],capture_output=True,text=True,check=True,timeout=40)
 rows=json.loads(out.stdout);cursor=pc;kept=[]
 for r in rows:
  n=4 if b[cursor-0x8000]&3==3 else 2
  need(r['addr']==cursor and r['size']==n and len(bytes.fromhex(r['bytes']))==n and bytes.fromhex(r['bytes'])==b[cursor-0x8000:cursor-0x8000+n],'r2 actual source/boundary')
  need(r['opcode'] not in ('invalid','illegal'),'Unsupported original instruction')
  kept.append({k:r[k] for k in('addr','size','bytes','opcode','jump','fail') if k in r});cursor+=n
 need(cursor==pc+z,'Context boundary');return dict(originalVA=pc,bytes=z,sha256=sha(b[pc-0x8000:pc-0x8000+z]),instructions=kept)

def cfg_for(ins,start,end,direct):
 nodes={p:r for p,r in ins.items() if start<=p<end};edges={};calls=[]
 for p,r in nodes.items():
  n=r['width'];x=r['word'];nxt=p+n;d=direct(p,n,x);success=[]
  if d:
   typ,target=d
   conditional=typ in(16,44);call=(n==4 and x&127==0x6f and (x>>7)&31!=0) or (n==2 and x&3==1 and x>>13==1)
   if conditional:success=[target,nxt]
   elif call:success=[nxt];calls.append(dict(PC=p,target=target,kind='direct_call_normal_return_edge'))
   else:success=[target]
  elif n==4 and x&127==0x67:
   if (x>>7)&31:success=[nxt];calls.append(dict(PC=p,target=None,kind='indirect_call_normal_return_edge'))
  elif n==2 and x&3==2 and x>>12 in(8,9) and (x>>2)&31==0 and (x>>7)&31:
   if x>>12==9:success=[nxt];calls.append(dict(PC=p,target=None,kind='indirect_call_normal_return_edge'))
  else:success=[nxt]
  edges[p]=[q for q in success if q in nodes]
 reachable={start};q=collections.deque([start])
 while q:
  for t in edges[q.popleft()]:
   if t not in reachable:reachable.add(t);q.append(t)
 pred={p:set() for p in reachable}
 for p in reachable:
  for t in edges[p]:pred[t].add(p)
 dom={p:({start} if p==start else set(reachable)) for p in reachable};changed=True
 while changed:
  changed=False
  for p in sorted(reachable-{start}):
   v={p}|set.intersection(*(dom[t] for t in pred[p]))
   if v!=dom[p]:dom[p]=v;changed=True
 return nodes,edges,dom,calls
def path_without(edges,start,end,blocked):
 q=collections.deque([start]);prev={start:None}
 while q:
  p=q.popleft()
  if p==end:
   result=[]
   while p is not None:result.append(p);p=prev[p]
   return result[::-1]
  for t in edges[p]:
   if t not in prev and t not in blocked:prev[t]=p;q.append(t)
 return None

def derive():
 stage=load(STAGE);rp=Path(stage['receipt']);need(sha(rp.read_bytes())==stage['receipt_sha256']=='69f33a420171620676b9beb9e01bcb68800a998764d820767330f11e2f64f074','Latest fixed stage receipt')
 j=load(rp);need(j['passed'] and len(j['allocations'])==660,'Actual660 stage');alloc=j['allocations']
 b=FW.read_bytes();need(len(b)==76800 and sha(b)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667','Original source')
 readerhash=sha(READER.read_bytes());need(readerhash=='7bbbdfdb71d29b7db0b70e1cfb9e780a8f1f66223bd071be9338dc79f43e6d50','Frozen independent ELF/integer parser');md=runpy.run_path(str(READER),run_name='sealed_ELF_and_integer_decoder_only');modes={};partial=None;witness=None
 for name,m in j['modes'].items():
  op=Path(m['integrated_object']);wp=op.parent/'ADDRESS-WITNESS-ONLY.elf';e=md['elf'](op.read_bytes());we=md['elf'](wp.read_bytes())
  need(sha(e['raw'])==m['integrated_sha256'] and sha(we['raw'])==m['numeric_witness_sha256'] and len(e['relas'])==8280 and len(md['und'](e))==23,'Actual objects/RELA/UND')
  for n,a in alloc.items():
   if a['kind']=='RAM':continue
   s=we['byname'][n];v=a['originalVA'];need(s['address']==v and s['size']==a['bytes'] and s['data']==b[v-0x8000:v-0x8000+a['bytes']],'Actual admitted source byte exact')
  for n in ('__tsl9v4160_address_1aae8','__tsl9v4160_address_1ab48'):need(md['named'](e,n)['index']==0,'Original canonical remains UND')
  modes[name]=dict(object=meta(op),witness=meta(wp),allocations=660,semantic_RELA=8280,named_UND=23)
  if name=='c':partial,witness=e,we
 need(modes['c']['object']['sha256']==modes['cpp']['object']['sha256'],'C/C++ object identity')
 ins={};directmem=[];gpseeds=[];stores=[];unknownforms=collections.Counter()
 for name,a in alloc.items():
  if a['kind']!='code':continue
  p=a['originalVA'];end=p+a['bytes']
  while p<end:
   h=u(b,p,2);n=4 if h&3==3 else 2;need(p+n<=end,'Captured code boundary');x=u(b,p,n);ins[p]=dict(PC=p,width=n,word=x,section=name,raw_hex=b[p-0x8000:p-0x8000+n].hex())
   if n==4:
    op=x&127;rs=(x>>15)&31;f=(x>>12)&7
    if op in(3,35):
     z={0:1,1:2,2:4,4:1,5:2}.get(f,0);off=store(x)['offset'] if op==35 else imm(x)
     if op==35:stores.append(dict(PC=p,section=name,width=z,base_register=rs,offset=off,rs2=(x>>20)&31,raw_hex=ins[p]['raw_hex']));unknownforms['standard32_stores']+=1
     if rs==3 and z and any(off<=q<off+z for q in(176,370)):directmem.append(dict(PC=p,section=name,operation='store' if op==35 else'load',width=z,offset=off,register=(x>>20)&31 if op==35 else(x>>7)&31,raw_hex=ins[p]['raw_hex']))
    elif op==19 and f==0 and rs==3:gpseeds.append(dict(PC=p,rd=(x>>7)&31,GP_offset=imm(x),section=name))
    elif op in(0x27,0x2f):unknownforms['other32_memory_write_encoding']+=1
   elif h&0xe003 in(0xc000,0xc002):unknownforms['compressed_SW_or_SWSP']+=1
   p+=n
 rawgate(b)
 writers=[r for r in directmem if r['operation']=='store'];need({r['PC'] for r in writers}=={0xa0fa,0xa344,0x17868},'Exactly three directly GP-addressed writers, including overlapping widths')
 need({r['PC'] for r in directmem if r['operation']=='load'}=={0x17832,0xa0f2,0xa33a,0xa146},'Actual all direct counter reads')
 # Resolve actual HI record addresses, including section-relative providers/addends.
 unresolved={n:md['named'](witness,n)['value'] for n in md['und'](partial)};hi_hits=[];context_refs=[]
 for r in partial['relas']:
  if r['type'] not in(1,23,35):continue
  s=partial['symbols'][r['symbol_index']];target=(md['address'](partial,s,alloc,unresolved)+r['addend'])&0xffffffff
  row=dict(PC=alloc[r['section']]['originalVA']+r['offset'],type=r['type'],target=target,symbol=s['name'],addend=r['addend'])
  if r['type']==23 and (abs(target-(GP+176))<16 or abs(target-(GP+370))<16):hi_hits.append(row)
  if any(lo<=target<hi for lo,hi in[(0xa054,0xa204),(0xa2ee,0xa38e),(0x176f8,0x1787c)]):context_refs.append(row)
 # A syntactic constant base suffix is evidence only; unresolved parameter/index aliases remain open.
 aliases=[]
 for seed in gpseeds:
  reg=seed['rd'];off=seed['GP_offset'];p=seed['PC']+4
  for _ in range(10):
   if p not in ins:break
   r=ins[p];n=r['width'];x=r['word'];d=md['direct'](p,n,x)
   if d or (n==4 and x&127==0x67) or (n==2 and x&3==2 and x>>12 in(8,9) and (x>>2)&31==0):break
   if n==4:
    op=x&127
    if op==35 and (x>>15)&31==reg:
     ss=store(x);at=off+ss['offset']
     if ss['width'] and any(at<=q<at+ss['width'] for q in(176,370)):aliases.append(dict(seed_PC=seed['PC'],store_PC=p,GP_effective_offset=at,width=ss['width']))
    if op not in(35,0x63) and (x>>7)&31==reg:break
   p+=n
 nodes,edges,dom,calls=cfg_for(ins,0xa054,0xa204,md['direct']);bypass=path_without(edges,0xa054,0xa146,{0xa0fa})
 need(bypass is not None and 0xa1f6 in bypass and 0xa0fa not in dom[0xa146],'A054 fresh read has a local path bypassing mask writer')
 nn,ee,dd,cc=cfg_for(ins,0x176f8,0x1787c,md['direct']);need(0x17868 not in dd[0x17844] and 0x17832 in dd[0x17844],'REM writer is after first read, not an index guard')
 incoming={hex(v):[] for v in(0xa054,0xa2ee,0xa37c,0x176f8)};external_ingress=[]
 for p,r in ins.items():
  d=md['direct'](p,r['width'],r['word'])
  if d and hex(d[1]) in incoming:incoming[hex(d[1])].append(dict(sourcePC=p,type=d[0],target=d[1],source_section=r['section']))
  if d:
   for lo,hi in[(0xa054,0xa204),(0xa2ee,0xa38e),(0x176f8,0x1787c)]:
    if lo<=d[1]<hi and not lo<=p<hi:external_ingress.append(dict(sourcePC=p,type=d[0],target=d[1],source_section=r['section'],context_start=lo,interior=d[1]!=lo))
 contexts=[read_context(b,p,z) for p,z in[(0xa054,432),(0xa2ee,142),(0xa37c,18),(0x176f8,388),(0x186aa,138),(0x81ee,30),(0x17040,48),(0x173a2,40),(0x17bf6,40)]]
 mutations=[]
 for name,p,n,val in [('mask7_not3',0xa0f8,2,u(b,0xa0f8,2)^0x10),('REM8_not7',0x17858,2,u(b,0x17858,2)^0x3c),
  ('writer_wrong_byte',0xa344,4,u(b,0xa344)^0x80),('index_scale8',0x17836,4,u(b,0x17836)^0x100000),
  ('read_word_not_halfword',0xa158,4,u(b,0xa158)^0x7000),('clear4_excludes_counter',0xa384,2,u(b,0xa384,2)^4),
  ('reset_SB_not_SW',0x186ee,4,u(b,0x186ee)^0x2000),('reset_end_changed',0x186e6,4,u(b,0x186e6)^0x100000)]:
  mb=bytearray(b);mb[p-0x8000:p-0x8000+n]=val.to_bytes(n,'little')
  try:rawgate(mb)
  except AssertionError as ex:mutations.append(dict(case=name,PC=p,rejected=True,reason=str(ex)))
  else:raise AssertionError('Accepted raw counterdomain mutation '+name)
 post7=sorted({(x+1)%7 for x in range(256)});post4=sorted({(x+1)&3 for x in range(256)});need(post7==list(range(7)) and post4==list(range(4)),'Exhaustive U8 writer postconditions')
 domains=[]
 for base,index,readpc,width,k in[(0x1aae8,370,0x17844,4,7),(0x1ab48,176,0xa158,2,4)]:
  total=256*width;available=0x1ac00-base
  domains.append(dict(canonical=f'__tsl9v4160_address_{base:x}',base=base,index_RAM_address=GP+index,index_GP_offset=index,
   load_PC=readpc,read_width=width,fresh_index_domain=list(range(256)),unconditional_required_bytes=total,source_bytes_available=available,source_bytes_missing=total-available,required_end_exclusive=base+total,
   largest_index_wholly_inside_source=available//width-1,source_bounded_full_domain_closed=False,
   conditional_known_writer_domain=list(range(k)),conditional_required_bytes=k*width,conditional_source_sha256=sha(b[base-0x8000:base-0x8000+k*width]),
   induction_conditions=['Original reset zero loop completed before use.','All writes to the byte are exactly the admitted bounded direct writers, or additional writers satisfying the same bound.','Unknown argument/indexed RAM stores, resident/callback/IRQ/DMA aliases cannot change this byte outside the bound.','Concurrent re-entry and normal-return ABI do not introduce other writes.'],
   induction_conditions_proved_complete=False,canonical_kept_UND=True,native_object_proposed=False))
 return dict(schema='ID2966-fresh-index-known-writer-contract-review-v1',passed=True,sources=dict(stage_index=meta(STAGE),receipt=meta(rp),firmware=meta(FW),sealed_reader=meta(READER)),actual_modes=modes,
  scan=dict(admitted_code_instructions=len(ins),instruction_partition_sha256=sha(enc([ins[p] for p in sorted(ins)])),direct_GP_overlapping_memory_operands=directmem,all_direct_GP_address_seeds=gpseeds,nearby_actual_HI_RAM_materializations=hi_hits,
   GP_alias_constant_suffix_overlapping_stores=aliases,store_encoding_counts=dict(unknownforms),standard32_stores_with_nonGP_base=sum(r['base_register']!=3 for r in stores),nonGP_standard32_store_base_register_counts=dict(sorted(collections.Counter(r['base_register'] for r in stores if r['base_register']!=3).items())),
   method='All admitted original instruction boundaries; direct GP load/store including overlapping SH/SW; actual HI RELA target resolution; bounded syntactic GP-ADDI constant suffixes. Parameter/indexed aliases and writes through unknown calls are not excluded.'),
  reset_initialization=dict(GP=GP,zero_start=GP+128,zero_end_exclusive=0x2000c958,word_store_PC=0x186ee,loop_branch_PC=0x186f4,
   target_words=[dict(counter_GP_offset=k,word_GP_offset=k//4*4,zero_iteration=(k//4*4-128)//4,width=4,initial_byte=0) for k in(176,370)],
   initializer128_does_not_itself_cover_counters=True,reset_executed_proved=False),
  known_writer_postconditions=[dict(store_PC=0x17868,load_PC=0x17832,formula='(zero_extend_U8(old)+1) signed_REM7; dividend1..256',postvalues=post7,first_read_before_store=True),
   dict(store_PC=0xa0fa,load_PC=0xa0f2,formula='(zero_extend_U8(old)+1)&3',postvalues=post4),dict(store_PC=0xa344,load_PC=0xa33a,formula='(zero_extend_U8(old)+1)&3',postvalues=post4)],
  conditional_clear_request=dict(entry=0xa37c,tail_PC=0xa38c,nominal_slot=0x40048,a0='GP+172',a1=0,a2=5,requested_halfopen_GP_range=[172,177],includes_counter176=True,original_resident_memset_semantics_proved=False),
  normal_entry_CFG=dict(root_a054=dict(start=0xa054,end_exclusive=0xa204,fresh_load=0xa146,table_read=0xa158,mask_writer_a0fa_dominates=False,bypass_path=bypass,
    branch_bypass='A0EA compares GP+170 with return of81F8; equal takesA1F6, nonzero then takesA114 without A0FA. These are mode/data conditions, not a GP+176 bound.',
    dominators_at_fresh_load=sorted(dom[0xa146]),normal_return_calls=calls,graph_reachability_is_not_path_SAT_or_runtime_evidence=True),
   root_176f8=dict(start=0x176f8,end_exclusive=0x1787c,fresh_load=0x17832,table_read=0x17844,post_REM_writer=0x17868,writer_dominates_read=False,dominators_at_read=sorted(dd[0x17844]),normal_return_calls=cc),known_direct_incoming=incoming,known_external_direct_context_ingress=external_ingress,actual_HI_absolute_and_relative_target_context_references=context_refs,normal_entry_dominance_does_not_claim_unknown_indirect_ingress_excluded=True),
  direct_callee_relevance=dict(getter_81ee=dict(raw_range=[0x81ee,0x81f8],read_address=pair(b,0x81ee),effect='Fresh U8 getter; A13C/A142 tests output==1/2, not counter index.'),
   getter_81f8=dict(raw_range=[0x81f8,0x8202],read_address=pair(b,0x81f8),effect='Fresh mode byte getter used by bypass comparison; distinct RAM address from either index.'),
   registry_9124='Direct calls preserve concrete body/storage but source register arguments and callbacks remain separate contracts; not an intrinsic index-entry guard.',
   nearby_nominal_40048_clear_requests=[dict(call_PC=0x17058,a0_GP_offset=360,a1=0,a2=3,requested_halfopen_GP_range=[360,363],overlaps_index370=False),dict(call_PC=0x173b6,a0_GP_offset=364,a1=0,a2=1,requested_halfopen_GP_range=[364,365],overlaps_index370=False),dict(call_PC=0x17c0a,a0_GP_offset=376,a1=0,a2=3,requested_halfopen_GP_range=[376,379],overlaps_index370=False)],
   unknown_call_effects='A054 passes stack copy to nominal4004C; 176F8 uses nominal40058 and other original calls. Exact pointer alias/noninterference ABI is not supplied by numerical slots.'),
  index_domains=domains,source_contexts=contexts,raw_operand_negatives=mutations,
  decision=dict(unconditional_new_canonical_closure=False,known_writer_inductive_hypotheses_found=True,full_alias_or_resident_noninterference_proved=False,
   shortest_remaining_obligation='Establish that every writer/alias to200040B0 and20004172 between reset and each read satisfies bound0..3/0..6, including resident/callback/IRQ effects, or add a source-proved pre-read guard. Later masks alone are not that proof.',
   original23_UND_retained=True,source_outside_carrier_not_synthesized=True),
  target_execution=False,emulation=False,network=False,hardware=False,ROOT_modified=False,D_modified=False,native_generated=False)

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--check',action='store_true');a=ap.parse_args();j=derive();p=HERE/'report.json';bb=enc(j)
 if a.check:
  need(p.read_bytes()==bb,'Byte-exact report');s=load(HERE/'seal.json');need(s['passed'],'Passed seal')
  for r in s['members']:
   b=(HERE/r['path']).read_bytes();need(len(b)==r['bytes'] and sha(b)==r['sha256'],'Actual own seal member')
 else:
  need(not(HERE/'seal.json').exists(),'No sealed overwrite');p.write_bytes(bb)
 print(json.dumps(dict(passed=True,readonly=a.check,actual_allocations=660,direct_writers=3,known_writer_hypotheses=['index176:0..3','index370:0..6'],unconditional_closure=False,negative_count=len(j['raw_operand_negatives']))))
if __name__=='__main__':main()
