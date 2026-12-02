"""Bounded source/API/ELF reuse audit. Static disassembly only; no target execution."""
import argparse,copy,hashlib,json,re,struct,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent;DEFAULT=HERE.parents[2]
FW='exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
STAGE='exports/v4160-image-fidelity-stage.json'
SPANS=[(0x9008,18),(0x9250,64),(0x8180,42),(0x901a,96)]
SRC='experiments/tsl9-contract-model/src/'
RI='experiments/tsl9-resident-entry-reference/src/'
NATIVE='experiments/tsl9-v4160-startup/src/'
FILES=[SRC+'feature.c',SRC+'feature.h',SRC+'rom_kernel.c',SRC+'rom_kernel.h',SRC+'rom_candidate.c',SRC+'rom_candidate.h',RI+'resident_entry.c',RI+'resident_entry.h',RI+'reset_entry_bridge.c',RI+'reset_entry_bridge.h','experiments/tsl9-v4160-reset-contract/src/reset_contract.c','experiments/tsl9-v4160-reset-contract/src/reset_contract.h','experiments/tsl9-v4160-irq-frame-contract/src/irq_frames.c','experiments/tsl9-v4160-irq-frame-contract/src/irq_frames.h',NATIVE+'main_native.c',NATIVE+'main_native.h',NATIVE+'core_flow_native.c',NATIVE+'core_flow_native.h',NATIVE+'conditional_dispatcher_native.c',NATIVE+'conditional_dispatcher_native.h']
FUNCS={SRC+'feature.c':['tf_init','tf_dispatch','deliver'],SRC+'rom_kernel.c':['begin','rk_attach','rk_system_process'],RI+'resident_entry.c':['ri_enter'],RI+'reset_entry_bridge.c':['ri_reset_handoff'],'experiments/tsl9-v4160-reset-contract/src/reset_contract.c':['rc_reset','invoke']}
sha=lambda b:hashlib.sha256(b).hexdigest()
load=lambda p:json.loads(p.read_bytes())
enc=lambda j:(json.dumps(j,ensure_ascii=False,indent=2)+'\n').encode()
sx=lambda x,n:x-(1<<n) if x&(1<<(n-1)) else x
def need(v,m):
 if not v:raise AssertionError(m)
def u(b,p,n=4):return int.from_bytes(b[p-0x8000:p-0x8000+n],'little')
def direct(b,p):
 x=u(b,p,2)
 if x&3!=3:
  need(x&0xe003 in (0x2001,0xa001),'C.J/C.JAL')
  imm=((x>>12)&1)*2048+((x>>11)&1)*16+((x>>9)&3)*256+((x>>8)&1)*1024+((x>>7)&1)*64+((x>>6)&1)*128+((x>>3)&7)*2+((x>>2)&1)*32
  return (1 if x&0xe000==0x2000 else 0,p+sx(imm,12))
 x=u(b,p);need(x&127==0x6f,'JAL')
 imm=((x>>31)&1)*0x100000+((x>>21)&1023)*2+((x>>20)&1)*0x800+((x>>12)&255)*0x1000
 return((x>>7)&31,p+sx(imm,21))
def csp(b,p,store):
 x=u(b,p,2);need(x&0xe003==(0xc002 if store else 0x4002),'C stackword')
 return (((x>>2)&31,((x>>9)&15)*4+((x>>7)&3)*64) if store else ((x>>7)&31,((x>>12)&1)*32+((x>>4)&7)*4+((x>>2)&3)*64))
def pair(b,p):
 x=u(b,p);y=u(b,p+4);need(x&127==0x17 and y&0x707f==0x13,'AUIPC/ADDI ownLOW')
 need((x>>7)&31==(y>>7)&31==(y>>15)&31,'own register')
 return((p+(x&0xfffff000)+sx(y>>20,12))&0xffffffff)
INIT_CALLS=[(0x9254,0x18834),(0x9258,0x9a42),(0x925c,0x1973c),(0x9260,0x9f4c),(0x9264,0x131c2),(0x9268,0x8e88),(0x926a,0x9b4e),(0x926e,0x9958),(0x9270,0x9f12),(0x9274,0x12d92),(0x9278,0x14c8a),(0x927c,0x154a6),(0x9280,0x17040),(0x9284,0x173a2)]
def raw_gate(b):
 need(u(b,0x9008,2)==0x1141 and csp(b,0x900a,True)==(1,12),'main frame16/saveRA12')
 need(direct(b,0x900c)==(1,0x9250) and direct(b,0x900e)==(1,0x8180),'main exact source calls')
 need(csp(b,0x9012,False)==(1,12) and u(b,0x9014,2)==0x4501 and u(b,0x9016,2)==0x141 and u(b,0x9018,2)==0x8082,'conditional main epilogue')
 need(u(b,0x9250,2)==0x1141 and csp(b,0x9252,True)==(1,12),'init frame')
 for pc,target in INIT_CALLS:need(direct(b,pc)==(1,target),'ordered initializer direct callee')
 need(csp(b,0x9288,False)==(1,12) and u(b,0x928a,2)==0x141 and direct(b,0x928c)==(0,0x17bf6),'init restores frame then tail delegates, no syntheticRET')
 need(u(b,0x8180,2)==0x1141 and [csp(b,p,True) for p in [0x8182,0x8186,0x8188,0x818a]]==[(8,8),(9,4),(18,0),(1,12)],'loop frame')
 need(u(b,0x8184,2)==0x642d and u(b,0x818c)==0x20000937 and u(b,0x8190)==0x400034b7 and u(b,0x8194)==0xaaa40413,'loop live constants')
 need(u(b,0x8198)==0x00092783 and u(b,0x819c,2)==0x9782,'fresh RAM0 loaded intoa5 thenlinkJALR')
 need(direct(b,0x819e)==(1,0x17002) and direct(b,0x81a2)==(1,0x12c58),'loop ordered directcalls')
 need(u(b,0x81a6,2)==0xc080 and direct(b,0x81a8)==(0,0x8198),'loop storeAAAA and backedge, no return')
 need(u(b,0x901a,2)==0x1141 and [csp(b,p,True) for p in [0x901c,0x901e,0x9020]]==[(8,8),(1,12),(9,4)],'dispatcher frame')
 for pc,raw in [(0x9022,0x4401),(0x9024,0x473d),(0x902a,0x8b85),(0x902e,0x47b1),(0x9040,0x43d4),(0x9048,0x4788),(0x9058,0x9682),(0x906e,0x8082)]:need(u(b,pc,2)==raw,'dispatcher selected compressed operand')
 need(pair(b,0x9034)==0x2000be08,'dispatcher registry base exact')
 for pc,raw in [(0x9026,0x4085d7b3),(0x9030,0x02f40733),(0x9044,0x0007c703),(0x904a,0x0ff77713),(0x9050,0x0007a223),(0x9054,0x0007a423),(0x905c,0x00851533),(0x9072,0xfae41ae3)]:need(u(b,pc)==raw,'dispatcher exact read/store/shift/loop field')
 need(csp(b,0x9066,False)==(1,12) and csp(b,0x9068,False)==(8,8) and csp(b,0x906a,False)==(9,4),'dispatcher fresh epilogue')
 return True
def symbols(path):
 b=path.read_bytes();h=struct.unpack_from('<16sHHIIIIIHHHHHH',b);need(h[0][:7]==b'\x7fELF\x01\x01\x01' and h[2]==243,'actual RV32 ELF')
 ss=[struct.unpack_from('<10I',b,h[6]+i*h[11]) for i in range(h[12])];out=[]
 for s in ss:
  if s[1]!=2:continue
  st=ss[s[6]];strings=b[st[4]:st[4]+st[5]]
  for at in range(s[4],s[4]+s[5],s[9]):
   n,v,z,inf,o,ix=struct.unpack_from('<IIIBBH',b,at);name=strings[n:strings.find(b'\0',n)].decode()
   out.append({'name':name,'value':v,'bytes':z,'type':inf&15,'bind':inf>>4,'visibility':o,'shndx':ix})
 return out,sum(1 for s in ss if s[2]&2 and s[5]),sum(s[5]//s[9] for s in ss if s[1]==4)
def native_gate(rows):
 idx={x['name']:x for x in rows if x['bind']==1 and x['name']}
 need([x['name'] for x in rows if x['bind'] and x['name'] and x['shndx']==0]==['__tsl9v4160_rom_entry'],'true native ROM UND retained')
 for name,size in [('__tsl9v4160_main',18),('__tsl9v4160_call_9250',64),('__tsl9v4160_call_8180',42)]:
  s=idx[name];need(0<s['shndx']<0xff00 and s['type']==2 and s['bytes']==size and s['visibility']==0 and s['value']==0,'actual bounded FUNC storage metadata')
 a=idx['__tsl9v4160_address_901a'];v=idx['__tsl9v4160_conditional_code_901a']
 need(0<a['shndx']<0xff00 and (a['shndx'],a['value'])==(v['shndx'],v['value']) and a['type']==v['type']==0 and a['bytes']==v['bytes']==a['visibility']==v['visibility']==0,'901A is storage address identity, not aFUNC/ABI')
 return True
def end_block(s,p):
 depth=0;q=None;i=p
 while i<len(s):
  c=s[i]
  if q:
   if c=='\\':i+=2;continue
   if c==q:q=None
  elif c in ('"',"'"):q=c
  elif s.startswith('//',i):j=s.find('\n',i+2);i=len(s) if j<0 else j;continue
  elif s.startswith('/*',i):j=s.find('*/',i+2);need(j>=0,'Ccomment');i=j+2;continue
  elif c=='{':depth+=1
  elif c=='}':
   depth-=1
   if depth==0:return i+1
  i+=1
 raise AssertionError('Cblock')
def function(s,name):
 rr=list(re.finditer(r'(?m)^(?:static\s+)?[A-Za-z_]\w*\s+'+name+r'\s*\([^;{}]*\)\s*\{',s));need(len(rr)==1,'exact Cdefinition '+name)
 a=rr[0].start();return a,end_block(s,s.index('{',a,rr[0].end()))
def source_gate(s):
 checks={SRC+'feature.c':['runtime+0x127e0,136','0xc950-0x4088','uint16_t tf_dispatch','m->backend.delivery','else unknown(m,cb,argument)'],SRC+'feature.h':['void (*delivery)','uint16_t tf_dispatch'],SRC+'rom_kernel.c':['a->profile!=RC_WCH_64BE955_V130','RK_TASK_HANDLER','if(++hops>256)'],RI+'resident_entry.c':['if(!initialize(m))return m->flow;','RI_MRET,0x6debe','m->return_target=transfer;m->flow=RI_TRANSFER','m->gp=word(0x20004000);m->sp=word(0x20010000)'],RI+'reset_entry_bridge.c':['q->pc!=0x18730||q->target!=0x40000','if(flow==RI_TRANSFER)','if(flow==RI_LIMIT)return RC_OBSERVATION_LIMIT'],FILES[10]:['if(flow!=RC_RETURNED)return stop(m,RC_PROVIDER_UNKNOWN','RC_CSR_WRITE,0x1872c,0x341,0x9008']}
 for file,tokens in checks.items():
  for token in tokens:need(token in s[file],'bounded source seam '+file+' '+token)
 return True
def relative(root,s):
 t=str(s).replace('\\','/');i=t.find('experiments/');return root/(t[i:] if i>=0 else t)
def derive(root):
 b=(root/FW).read_bytes();need(len(b)==76800 and sha(b)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667','selected ID2966 source');raw_gate(b)
 sm=load(HERE/'source-map.json');s={f:(root/f).read_text(encoding='utf8') for f in FILES};source_gate(s)
 for row in sm['native_spans']:
  raw=b[row['originalVA']-0x8000:row['originalVA']-0x8000+row['bytes']];need(sha(raw)==row['sha256'] and raw.hex()==row['raw_hex'],'exact raw primary span')
  pc=row['originalVA']
  for x in row['instructions']:
   need(x['PC']==pc and b[pc-0x8000:pc-0x8000+x['width']].hex()==x['raw_hex'],'source instruction bytes/boundary');pc+=x['width']
  need(pc==row['originalVA']+row['bytes'],'no firstRET truncation/holes')
 need(sum(x['bytes'] for x in sm['native_spans'])==220,'exact four selected spans')
 for row in sm['functions']:
  a,z=function(s[row['file']],row['name']);need(s[row['file']][a:z]==row['source_utf8'] and sha(s[row['file']][a:z].encode())==row['sha256'],'actual Cfunction bytes')
 need({x['file']:sha((root/x['file']).read_bytes()) for x in sm['source_files']}=={x['file']:x['sha256'] for x in sm['source_files']},'all bounded source pins')
 stage=load(root/STAGE);rp=relative(root,stage['receipt']);need(sha(rp.read_bytes())==stage['receipt_sha256']=='2e6585594c1b02de058e2fbb5838f591a5915efed7bc461b9083e99a2e97b8bd','actual fixed native receipt')
 receipt=load(rp);need(len(receipt['allocations'])==691,'actual allocations');modes={};first=None
 prior=root/'apk-analysis/tsl9-resident-entry-reference-2026-10-21/composition';ps=load(prior/'seal.json')
 need(ps['passed'] and sha((prior/'seal.json').read_bytes())=='29bba7e98367deb369c18f987490ec30a7776976a9498595daf41634bb1bfb4d','prior actual composition seal')
 for row in ps['members']:
  p=prior/row['path'];need(p.stat().st_size==row['bytes'] and sha(p.read_bytes())==row['sha256'],'prior actual composition member')
 previous=load(prior/'review.json');need(previous['facts']['strict_sources']=={'main_only_missing_address':0x6eaa4,'main_tail_missing_address':0x6eb2c,'zero_stores':0,'MRET_calls':0,'missing_bytes':4},'strict actual source prefix')
 for row in previous['inputs']:
  p=root/row['path'];need(p.stat().st_size==row['bytes'] and sha(p.read_bytes())==row['sha256'],'original priorcomposition binary input')
 for mode,m in receipt['modes'].items():
  op=relative(root,m['integrated_object']);wp=relative(root,m['numeric_witness']);need(sha(op.read_bytes())==m['integrated_sha256'] and sha(wp.read_bytes())==m['numeric_witness_sha256'],'actual object/witness hashes')
  sy,n,r=symbols(op);native_gate(sy);need(n==691 and r==8280,'actual allocation/RELA count');idx={x['name']:x for x in sy if x['bind']==1 and x['name']};wy,_,_=symbols(wp);rom=next(x for x in wy if x['name']=='__tsl9v4160_rom_entry');need(rom['shndx']==0xfff1 and rom['value']==0x40000 and rom['type']==0 and rom['bytes']==0,'witness numericaddress only')
  need(m['strict_rejected'] and m['undefined_symbols']==['__tsl9v4160_rom_entry'],'strict real unresolved resident')
  modes[mode]={'object_sha256':m['integrated_sha256'],'selected_symbols':{k:v for k,v in idx.items() if k in ['__tsl9v4160_main','__tsl9v4160_call_9250','__tsl9v4160_call_8180','__tsl9v4160_address_901a','__tsl9v4160_conditional_code_901a','__tsl9v4160_rom_entry']}}
  if first is None:first=sy
 negative=[]
 def reject(label,action):
  try:action()
  except AssertionError as e:negative.append({'case':label,'rejected':True,'reason':str(e),'kind':'in-memory static checker fixture; not target execution'})
  else:raise AssertionError('unrejected negative '+label)
 for label,pc,n,value in [('main saveRA wrongoffset',0x900a,2,0xc406),('main wrong initcallee',0x900c,2,0x2001),('init tail turnedlinkedcall',0x928c,4,u(b,0x928c)|128),('loop RAM4 notRAM0',0x8198,4,u(b,0x8198)+(4<<20)),('loop backedge missing',0x81a8,2,0xa001),('dispatcher16slots',0x9024,2,0x4741),('dispatcher wrongstride8',0x902e,2,0x47a1),('dispatcher wrongregistrybase',0x9038,4,u(b,0x9038)+(4<<20)),('dispatcher clears wrongfield',0x9050,4,u(b,0x9054)),('dispatcher wrongcallbackreg',0x9058,2,0x9702)]:
  z=bytearray(b);z[pc-0x8000:pc-0x8000+n]=value.to_bytes(n,'little');reject(label,lambda z=z:raw_gate(z))
 for label,name,field,value in [('901A promotedFUNC','__tsl9v4160_address_901a','type',2),('private901A fakeABS','__tsl9v4160_conditional_code_901a','shndx',0xfff1),('ROM numericABS falselyprovider','__tsl9v4160_rom_entry','shndx',0xfff1)]:
  z=copy.deepcopy(first);next(x for x in z if x['name']==name)[field]=value;reject(label,lambda z=z:native_gate(z))
 z=dict(s);z[SRC+'rom_kernel.c']=z[SRC+'rom_kernel.c'].replace('a->profile!=RC_WCH_64BE955_V130','0');reject('V130profile silently removed',lambda:source_gate(z))
 return {'schema':'ID2966-runtime-main-init-loop-dispatcher-reuse-review-v1','passed':True,'blocking_findings':[],
  'source_sha256':sha(b),'source_map_sha256':sha((HERE/'source-map.json').read_bytes()),'native_receipt_sha256':sha(rp.read_bytes()),'prior_composition_seal_sha256':sha((prior/'seal.json').read_bytes()),'prior_composition_review_sha256':sha((prior/'review.json').read_bytes()),'modes':modes,'primary_raw_bytes':220,'primary_instruction_count':sum(len(x['instructions']) for x in sm['native_spans']),
  'reuse_findings':[{'source':NATIVE+'main_native.c','role':'exact inline-assembly18B capturedFUNC; not readable high-level implementation'},{'source':NATIVE+'core_flow_native.c','role':'exact inline-assembly42B8180 and64B9250; existing17BF6body separate provider'},{'source':NATIVE+'conditional_dispatcher_native.c','role':'exact96B conditionalNOTYPE storage, not original C signature'},{'source':SRC+'feature.c','role':'old V4.1.00 source-contract implementation; may guide layout but never directly admit as V4.1.60 provider','concrete_differences':['tf_init copies136B from1A7E0 and zeros20004088..C950; actualID2966reset copies128B from1AB60 and zeros20004080..C958','tf_dispatch reads argument beforemode; V4160 mode9044 precedes argument9048, which matters with live providers','tf_dispatch has voiddelivery, no RETURN/HALT/TRANSFER/frame model; unknown callback effects still return consumed event','tf_dispatch diagnostic PCs and source identity are old; shared registry address or similar algorithm is insufficient']},{'source':SRC+'rom_kernel.c','role':'V130 explicit candidate profile only; no implicit conversion into V131resident or runtime loop provider'},{'source':RI+'resident_entry.c','role':'usable typed synthetic MRETboundary + knownmask gp/sp/ra and shared backend; not automatic main invocation'}],
  'main':{'entry':0x9008,'frame_bytes':16,'save_RA_PC':0x900a,'saved_RA_offset':12,'calls':[{'PC':0x900c,'target':0x9250,'returnPC':0x900e},{'PC':0x900e,'target':0x8180,'returnPC':0x9012}],'postloop_epilogue':[0x9012,0x9014,0x9016,0x9018],'ordinary_epilogue_reachable_under_captured_loop':False},
  'initializer':{'entry':0x9250,'frame_bytes':16,'ordered_calls':[{'PC':p,'target':t} for p,t in INIT_CALLS],'restore_RA_PC':0x9288,'restore_SP_PC':0x928a,'tail_PC':0x928c,'tail_target':0x17bf6,'tail_is_required_provider':True,'tail_forced_RETURNED':False},
  'loop':{'entry':0x8180,'frame_bytes':16,'saved_register_offsets':{'s0':8,'s1':4,'s2':0,'ra':12},'live_initial_registers':{'s0':0xaaaa,'s1':0x40003000,'s2':0x20000000},'cycle':[{'PC':0x8198,'kind':'freshLW','address_from':'live s2+0','initial_address':0x20000000,'destination':'a5'},{'PC':0x819c,'kind':'C.JALR','target_from':'livea5','returnPC':0x819e},{'PC':0x819e,'kind':'JAL','target':0x17002,'returnPC':0x81a2},{'PC':0x81a2,'kind':'JAL','target':0x12c58,'returnPC':0x81a6},{'PC':0x81a6,'kind':'SW','data_from':'live s0','address_from':'live s1+0','initial_data':0xaaaa,'initial_address':0x40003000},{'PC':0x81a8,'kind':'J','target':0x8198}],'no_normal_return':True,'host_budget_is_successful_main_return':False},
  'dispatcher':{'entry':0x901a,'frame_bytes':16,'events_register':'a1','task_a0_not_read_before_overwrite':True,'slot_indices':list(range(15)),'registry_base':0x2000be08,'stride':12,'callback_load':{'PC':0x9040,'offset':4,'to':'a3'},'mode_load':{'PC':0x9044,'offset':0,'width':1},'argument_load':{'PC':0x9048,'offset':8,'width':4,'to':'a0'},'mode0_clear_before_call':[{'PC':0x9050,'offset':4,'width':4},{'PC':0x9054,'offset':8,'width':4}],'callback_call':{'PC':0x9058,'target_register':'a3','returnPC':0x905a},'callback_a0_result_overwritten_PC':0x905a,'callback_live_s0_s1_SP_effects_must_be_explicit':True,'return':'low16(entry events XOR (1 << live s0)) for first selected bit;0 if none','fresh_epilogue_PCs':[0x9066,0x9068,0x906a,0x906c,0x906e],'resident_invocation_or_C_ABI_proved':False},
  'minimum_seams':['One shared memory/knownmask and synthetic CSRbank, not tf_init ownRAM replacement. Read actual initializer only through existing reset contract.','RI_MRET is a terminal provider observation: authorize entry9008 only if fresh sharedMEPC known allbits and exactly9008, selectedreference/source binding and explicit synthetic premise. Preserve unknown/different target as transfer boundary.','Carry live SP/GP/RA from RI model; successful selectedreference shows20010000/20004000/6DEBE under declared providers. Do not inventMRET-updatedRA or an ordinary call9008.','Main/init/loop need own typed numeric READ/WRITE/CALL/RETURN/TRANSFER/HALT/budget requests with rawPC, full knownmask GPR/frame state and fresh savedRA loads. Never normalize observation limit to successful main return.','Initializer14 ordinarycalls and tail17BF6 remain actual providers with explicit return/callee register contracts. No dummy return/stub or use of arbitrary stored native address as ABI.','Loop fresh RAM0 indirecttarget is provider-selected and may differ; no directautomatic901A call is established. Preserve live callee mutations of s0/s1/s2/SP or explicitly require preservation.','Dispatcher selectedslot null callback consumesbit without mode/argumentreads; nonnull reads mode thenargument and clears mode0 fields beforecallback. HALT/TRANSFER suppress remaining return/epilogue effects.','Dispatcher callback result a0 is discarded but live s0/s1/SP govern shifts/result/frame; original C/callback/IRQcallee preservation is an explicit assumption.','iq frame model provides interface style but not this16B ordinaryframe or residentcontext. rk/tf oldprofile code is no newV4160proof.'],
  'strict_precondition':'Actual captured V131 main+136Btail halts at missing6EB2C beforezero/MRET. No real source-driven main activation follows. Separate explicit synthetic unknown-word provider may reach freshMRET boundary only.',
  'negative_cases':negative,'bounded_source_search':sm['bounded_source_search'],'existing_readable_V4160_four_entry_implementation_found':False,'native_ROM_UND_closed':False,'physical_ABI_proved':False,'target_execution':False,'emulation':False,'network':False,'hardware':False,'new_engine_or_provider':False,'OTA_ready':False}
def write_sources(root):
 b=(root/FW).read_bytes();spans=[]
 for pc,n in SPANS:
  p=subprocess.run(['C:/Users/locky/Tools/radare2/bin/r2.exe','-q','-a','riscv','-b','32','-m','0x8000','-c',f'pDj {n} @ {pc};q',str(root/FW)],capture_output=True,text=True,check=True,timeout=45)
  rows=[{'PC':x['addr'],'width':x['size'],'raw_hex':x['bytes'],'disassembly':x['opcode']} for x in json.loads(p.stdout)];raw=b[pc-0x8000:pc-0x8000+n]
  spans.append({'originalVA':pc,'bytes':n,'raw_hex':raw.hex(),'sha256':sha(raw),'instructions':rows})
 funcs=[]
 for file,names in FUNCS.items():
  s=(root/file).read_text(encoding='utf8')
  for name in names:
   a,z=function(s,name);text=s[a:z];funcs.append({'file':file,'name':name,'line':s.count('\n',0,a)+1,'start_char':a,'end_char':z,'source_utf8':text,'sha256':sha(text.encode())})
 inventory=[]
 for p in sorted((root/'experiments').glob('*/src/*')):
  if p.is_file() and p.suffix in ('.c','.h') and 'tsl9-v4160-startup' not in p.parts and 'tsl9-v4160-runtime-loop' not in p.parts:
   text=p.read_text(encoding='utf8');hits=[{'line':i,'source':line[:240]} for i,line in enumerate(text.splitlines(),1) if re.search(r'\b(?:tf_dispatch|ri_enter|rc_reset|rk_system_process)\b|0x(?:9008|9250|8180|901a)\b',line,re.I)]
   inventory.append({'file':p.relative_to(root).as_posix(),'sha256':sha(p.read_bytes()),'matching_lines':hits})
 out={'schema':'ID2966-runtime-loop-reuse-source-map-v1','native_spans':spans,'functions':funcs,'source_files':[{'file':f,'sha256':sha((root/f).read_bytes())} for f in FILES],'bounded_source_search':{'method':'snapshot experiments/*/src/* C/H, excluding startup inlineasm and this new runtime-loop module; regex exact selected PC or known API, manual source/API classification','files':inventory,'absence_claim':'no exact four-entry readable implementation found in this bounded snapshot; not a global proof over all files/archives'},'target_execution':False}
 (HERE/'source-map.json').write_bytes(enc(out))
def main():
 p=argparse.ArgumentParser();p.add_argument('--repo-root',type=Path,default=DEFAULT);p.add_argument('--write-sources',action='store_true');p.add_argument('--check',action='store_true');a=p.parse_args();root=a.repo_root.resolve()
 if a.write_sources:write_sources(root)
 r=derive(root)
 if a.check:
  need(load(HERE/'review.json')==r,'exact current bounded review');s=load(HERE/'seal.json');need(s['passed'],'sealpassed')
  need({x['path'] for x in s['members']}=={q.name for q in HERE.iterdir() if q.is_file() and q.name!='seal.json'},'exact scope members')
  for x in s['members']:
   q=HERE/x['path'];need(q.stat().st_size==x['bytes'] and sha(q.read_bytes())==x['sha256'],'sealed source bytes')
 else:(HERE/'review.json').write_bytes(enc(r))
 print(json.dumps({'passed':True,'readonly':a.check,'primary_bytes':220,'instructions':r['primary_instruction_count'],'native_modes':2,'in_memory_negative_cases':len(r['negative_cases']),'target_execution':False,'new_engine':False}))
if __name__=='__main__':main()
