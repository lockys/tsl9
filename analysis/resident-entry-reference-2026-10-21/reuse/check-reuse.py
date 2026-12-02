"""Independent bounded existing-API / original handoff audit. No ISA execution."""
import argparse,copy,hashlib,json,re,struct,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent;DEFAULT=HERE.parents[2]
FW='exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
CAND='apk-analysis/tsl9-wch-resident-candidate-2026-10-21'
CAR=CAND+'/carrier-dec2023/REFERENCE-CANDIDATE-ONLY-00040000-0006EA66.bin'
HEX=CAND+'/original-dec2023/wchble_rom.hex'
STAGE='exports/v4160-image-fidelity-stage.json'
FILES=['experiments/tsl9-v4160-reset-contract/src/reset_contract.c','experiments/tsl9-v4160-reset-contract/src/reset_contract.h','experiments/tsl9-v4160-clock-contract/src/clock_contract.c','experiments/tsl9-v4160-clock-contract/src/clock_contract.h','experiments/tsl9-v4160-irq-frame-contract/src/irq_frames.c','experiments/tsl9-v4160-irq-frame-contract/src/irq_frames.h','experiments/tsl9-v4160-startup/src/startup.c','experiments/tsl9-v4160-startup/src/startup.h','experiments/tsl9-contract-model/src/rom_candidate.c','experiments/tsl9-contract-model/src/rom_candidate.h','experiments/tsl9-contract-model/src/rom_kernel.c','experiments/tsl9-contract-model/src/rom_kernel.h','experiments/tsl9-contract-model/src/general_ble.c','experiments/tsl9-contract-model/src/ram_bridge.c','experiments/tsl9-resident-copy-reference/src/reference_copy.c','experiments/tsl9-resident-copy-reference/src/reference_copy.h']
sha=lambda b:hashlib.sha256(b).hexdigest()
enc=lambda j:(json.dumps(j,ensure_ascii=False,indent=2)+'\n').encode()
sx=lambda x,n:x-(1<<n) if x&(1<<(n-1)) else x
load=lambda p:json.loads(p.read_bytes())
def need(v,m):
 if not v:raise AssertionError(m)
def relref(root,p):
 s=str(p).replace('\\','/');i=s.find('experiments/')
 return root/(s[i:] if i>=0 else s)
def val(b,base,p,n=4):return int.from_bytes(b[p-base:p-base+n],'little')
def addi(b,base,p):
 x=val(b,base,p);need(x&0x707f==0x13,'ADDI');return((x>>7)&31,(x>>15)&31,sx(x>>20,12))
def lui(b,base,p):
 x=val(b,base,p);need(x&127==0x37,'LUI');return((x>>7)&31,x&0xfffff000)
def cli(b,base,p):
 x=val(b,base,p,2);need(x&0xe003==0x4001,'C.LI');return((x>>7)&31,sx(((x>>12)&1)*32+((x>>2)&31),6))
def pair(b,base,p):
 x=val(b,base,p);need(x&127==0x17,'AUIPC');rd=(x>>7)&31;d,s,v=addi(b,base,p+4);need(d==s==rd,'own ADDI');return(rd,(p+(x&0xfffff000)+v)&0xffffffff)
def csr(b,base,p):
 x=val(b,base,p);need(x&127==0x73,'CSR');return((x>>12)&7,(x>>7)&31,(x>>15)&31,x>>20)
def jal(b,base,p):
 x=val(b,base,p);need(x&127==0x6f,'JAL');d=((x>>31)&1)*0x100000+((x>>21)&1023)*2+((x>>20)&1)*0x800+((x>>12)&255)*0x1000
 return((x>>7)&31,p+sx(d,21))
def pc_call(b,base,p):
 x=val(b,base,p);y=val(b,base,p+4);need(x&127==0x17 and y&0x707f==0x67 and (x>>7)&31==(y>>15)&31,'own AUIPC/JALR')
 return((y>>7)&31,(p+(x&0xfffff000)+sx(y>>20,12))&0xfffffffe)
def csp(b,base,p,store=False):
 x=val(b,base,p,2);need(x&0xe003==(0xc002 if store else 0x4002),'SP word load/store')
 return (((x>>2)&31,((x>>9)&15)*4+((x>>7)&3)*64) if store else ((x>>7)&31,((x>>12)&1)*32+((x>>4)&7)*4+((x>>2)&3)*64))
def raw_gate(f,c):
 need(pair(f,0x8000,0x186aa)==(3,0x20004000) and pair(f,0x8000,0x186b2)==(2,0x20010000),'original GP/SP')
 need(pair(f,0x8000,0x186ba)==(10,0x1ab60) and addi(f,0x8000,0x186c6)==(12,3,128),'original initializer128')
 need(pair(f,0x8000,0x186e2)==(11,0x2000c958),'original BSS end')
 need(csr(f,0x8000,0x186fa)==(1,0,5,0xbc0) and csr(f,0x8000,0x18700)==(1,0,5,0x804),'vendor CSR WRITE')
 need(cli(f,0x8000,0x186f8)==(5,31) and cli(f,0x8000,0x186fe)==(5,3),'vendor CSR source values')
 need(lui(f,0x8000,0x18704)==(5,0x2000) and addi(f,0x8000,0x18708)==(5,5,-1912),'MSTATUS source1888')
 need(csr(f,0x8000,0x1870c)==(2,0,5,0x300),'MSTATUS CSRRS set, not overwrite')
 need(pair(f,0x8000,0x18710)==(5,0x8038) and val(f,0x8000,0x18718)==0x0032e293 and csr(f,0x8000,0x1871c)==(1,0,5,0x305),'MTVEC8038 OR3')
 need(jal(f,0x8000,0x18720)==(1,0x1874a),'clock call')
 need(pair(f,0x8000,0x18724)==(5,0x9008) and csr(f,0x8000,0x1872c)==(1,0,5,0x341),'MEPC9008 after clock')
 need(jal(f,0x8000,0x18730)==(0,0x40000),'original JALx0 no RA/no fallthrough')
 need(jal(c,0x40000,0x40000)==(0,0x6de7e),'V131 public entry')
 need(pair(c,0x40000,0x6de7e)==(3,0x20004000) and pair(c,0x40000,0x6de86)==(2,0x20010000),'candidate resets GP/SP itself')
 need(jal(c,0x40000,0x6deba)==(1,0x6de0c) and val(c,0x40000,0x6debe)==0x30200073,'init linked then MRET, not RET')
 need(val(c,0x40000,0x6de0c,2)==0x1141 and csp(c,0x40000,0x6de12,True)==(1,12),'init SP-16 then savedRA12')
 need(csp(c,0x40000,0x6de72)==(1,12) and val(c,0x40000,0x6de74,2)==0x0141,'fresh restoreRA12 / SP+16')
 need(pc_call(c,0x40000,0x6de4a)==(1,0x20000010) and pc_call(c,0x40000,0x6de6a)==(1,0x20000010) and pc_call(c,0x40000,0x6de76)==(0,0x20000022),'copy calls / zero tail')
 need(lui(c,0x40000,0x6de5a)==(10,0x6f000) and addi(c,0x40000,0x6de66)==(10,10,-1372),'second source6EAA4')
 need(lui(c,0x40000,0x6de56)==(11,0x20003000) and addi(c,0x40000,0x6de62)==(11,11,-400),'second destination2E70')
 need(lui(c,0x40000,0x6de52)==(12,0x20003000) and addi(c,0x40000,0x6de5e)==(12,12,-264),'second inclusive lastword2EF8')
 need(val(c,0x40000,0x40280)==0x00b67363 and val(c,0x40000,0x402a2)==0x00f77363,'inclusive copy/zero guards')
 # The bounded candidate entry/init/seed contains MRET but no CSR write/set.
 for start,n in [(0x6de7e,68),(0x6de0c,114),(0x40280,48)]:
  pc=start
  while pc<start+n:
   h=val(c,0x40000,pc,2);width=4 if h&3==3 else 2;x=val(c,0x40000,pc,width)
   if width==4 and x&127==0x73:need(x==0x30200073,'candidate no hidden CSR state writer')
   pc+=width
  need(pc==start+n,'whole source instruction boundary')
 return True
def symbols(path):
 b=path.read_bytes();h=struct.unpack_from('<16sHHIIIIIHHHHHH',b);need(h[0][:7]==b'\x7fELF\x01\x01\x01' and h[2]==243,'RV32 ELF')
 ss=[struct.unpack_from('<IIIIIIIIII',b,h[6]+i*h[11]) for i in range(h[12])];out=[]
 for s in ss:
  if s[1]!=2:continue
  st=ss[s[6]];strings=b[st[4]:st[4]+st[5]]
  for at in range(s[4],s[4]+s[5],s[9]):
   n,v,z,inf,o,ix=struct.unpack_from('<IIIBBH',b,at);name=strings[n:strings.find(b'\0',n)].decode()
   out.append({'name':name,'value':v,'bytes':z,'type':inf&15,'bind':inf>>4,'visibility':o,'shndx':ix})
 return out,sum(1 for s in ss if s[2]&2 and s[5]),sum(s[5]//s[9] for s in ss if s[1]==4)
def native_gate(rows):
 und=[r['name'] for r in rows if r['bind']!=0 and r['name'] and r['shndx']==0]
 need(und==['__tsl9v4160_rom_entry'],'actual native strict UND remains')
 r=next(x for x in rows if x['name']=='__tsl9v4160_rom_entry');need(r['type']==0 and r['bytes']==0 and r['value']==0 and r['visibility']==0,'unimplemented resident role')
def source_gate(s):
 expected={FILES[0]:['m->initial_gp=UINT32_C(0x20004000);m->initial_sp=UINT32_C(0x20010000)','RC_CSR_SET,0x1870c,0x300,0x1888','q=request(RC_CLOCK,0x18720)','RC_CSR_WRITE,0x1872c,0x341,0x9008','q=request(RC_HANDOFF,0x18730);q.target=0x40000','m->flow=RC_TRANSFER;m->boundary=RC_ROM_BOUNDARY'],FILES[1]:['initial_gp,initial_sp','RC_READ32, RC_WRITE32','RC_HANDOFF'],FILES[4]:['q=request(IQ_MRET,pc);q.target=m->mepc','stop(m,IQ_TRANSFER,IQ_MRET_BOUNDARY,pc)','IQ_CSR_SET,0x844c,0x804','plus(m->gpr[2],128)'],FILES[8]:['profile!=RC_WCH_64BE955_V130'],FILES[10]:['a->profile!=RC_WCH_64BE955_V130'],FILES[14]:['RP_DEC2023_133D3705','RP_FENCE_I','RP_RETURN']}
 for name,tokens in expected.items():
  for t in tokens:need(t in s[name],'source seam '+name)
 return True
def block_end(s,p):
 depth=0;q=None;i=p
 while i<len(s):
  c=s[i]
  if q:
   if c=='\\':i+=2;continue
   if c==q:q=None
  elif c in ('"',"'"):q=c
  elif s.startswith('//',i):j=s.find('\n',i+2);i=len(s) if j<0 else j;continue
  elif s.startswith('/*',i):j=s.find('*/',i+2);need(j>=0,'C comment');i=j+2;continue
  elif c=='{':depth+=1
  elif c=='}':
   depth-=1
   if depth==0:return i+1
  i+=1
 raise AssertionError('C source extent')
def fun(s,n):
 rr=list(re.finditer(r'(?m)^(?:static\s+)?[A-Za-z_]\w*\s+'+n+r'\s*\([^;{}]*\)\s*\{',s));need(len(rr)==1,'C body '+n);a=rr[0].start();return a,block_end(s,s.index('{',a,rr[0].end()))
FUNCTIONS={FILES[0]:['rc_init','rc_reset','invoke'],FILES[4]:['mret_boundary','iq_restore_8448','iq_irq_8498'],FILES[8]:['rc_attach'],FILES[10]:['rk_attach'],FILES[14]:['rp_copy']}
def derive(root):
 f=(root/FW).read_bytes();c=(root/CAR).read_bytes();need(len(f)==76800 and sha(f)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667','selected original ID2966');need(len(c)==191078 and sha(c)=='133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22','selected V131 reference');raw_gate(f,c)
 source={n:(root/n).read_text(encoding='utf8') for n in FILES};source_gate(source);sm=load(HERE/'source-map.json')
 for row in sm['native_spans']:
  b,base=(f,0x8000) if row['source']=='ID2966' else (c,0x40000);raw=b[row['originalVA']-base:row['originalVA']-base+row['bytes']];need(sha(raw)==row['sha256'],'raw span identity')
  for r in row['instructions']:need(b[r['PC']-base:r['PC']-base+r['width']].hex()==r['raw_hex'],'raw row')
 for row in sm['functions']:
  s=source[row['file']];a,b=fun(s,row['name']);need(s[a:b]==row['source_utf8'] and sha(s[a:b].encode())==row['sha256'],'C function source')
 stage=load(root/STAGE);receipt_path=relref(root,stage['receipt']);need(sha(receipt_path.read_bytes())==stage['receipt_sha256']=='2e6585594c1b02de058e2fbb5838f591a5915efed7bc461b9083e99a2e97b8bd','fixed actual image-fidelity receipt');receipt=load(receipt_path);need(len(receipt['allocations'])==691 and stage['raw_RELA']==8280 and receipt['reference_ROM_bytes_supplied']==0,'current fidelity extent')
 modes={}
 for name,m in receipt['modes'].items():
  op=relref(root,m['integrated_object']);wp=relref(root,m['numeric_witness']);need(sha(op.read_bytes())==m['integrated_sha256'] and sha(wp.read_bytes())==m['numeric_witness_sha256'],'actual native/witness object pins')
  sy,alloc,rela=symbols(op);native_gate(sy);need(alloc==691 and rela==8280,'actual native allocation/RELA counts');wy,_,_=symbols(wp);w=next(s for s in wy if s['name']=='__tsl9v4160_rom_entry');need(w['shndx']==0xfff1 and w['value']==0x40000 and w['type']==0 and w['bytes']==0,'numeric witness is ABS address only')
  need(m['strict_rejected'] and m['undefined_symbols']==['__tsl9v4160_rom_entry'],'recorded strict rejection')
  modes[name]={'integrated_sha256':m['integrated_sha256'],'numeric_witness_sha256':m['numeric_witness_sha256'],'resident_symbol':next(s for s in sy if s['name']=='__tsl9v4160_rom_entry'),'witness_resident_symbol':w,'strict_rejection_recorded':True,'strict_link_rerun_in_this_audit':False}
 rawhex=(root/HEX).read_bytes();need(sha(rawhex)=='11d849ac3333535b31dae1941afd8d59fa99ad7760de5c1e64bdfcc8c0024bb5','V131 original HEX source');memory={};base=0;eof=False
 for line in rawhex.decode('ascii').splitlines():
  need(not eof and line.startswith(':'),'HEX framing');r=bytes.fromhex(line[1:]);need(len(r)==r[0]+5 and sum(r)%256==0,'HEX source checksum');t=r[3];a=int.from_bytes(r[1:3],'big');data=r[4:-1]
  if t==0:
   for i,v in enumerate(data):need(base+a+i not in memory,'unique HEX data');memory[base+a+i]=v
  elif t==2:base=int.from_bytes(data,'big')<<4
  elif t==4:base=int.from_bytes(data,'big')<<16
  elif t==1:eof=True
  else:need(t in (3,5),'HEX start type')
 need(eof,'HEX EOF');missing=[p for p in range(0x6eaa4,0x6eb30) if p not in memory];need(missing==list(range(0x6eb2c,0x6eb30)),'independent final requested word absent4')
 negatives=[]
 for label,which,p,value,n in [('MSTATUS_overwrite',0,0x1870c,val(f,0x8000,0x1870c)^0x3000,4),('wrong_MSTATUS_mask',0,0x18708,val(f,0x8000,0x18708)^0x100000,4),('linked_ROM_handoff',0,0x18730,val(f,0x8000,0x18730)|0x80,4),('wrong_MEPC_CSR',0,0x1872c,val(f,0x8000,0x1872c)^0x100000,4),('candidate_RET_for_MRET',1,0x6debe,0x8067,4),('initializer_JALx0',1,0x6deba,val(c,0x40000,0x6deba)&~0xf80,4),('wrong_savedRA_offset',1,0x6de12,val(c,0x40000,0x6de12,2)^0x200,2),('wrong_freshRA_load',1,0x6de72,val(c,0x40000,0x6de72,2)^0x10,2),('exclusive_seed_wordcopy',1,0x40280,val(c,0x40000,0x40280)^0x1000,4)]:
  ff=bytearray(f);cc=bytearray(c);b,base=(ff,0x8000) if which==0 else (cc,0x40000);b[p-base:p-base+n]=value.to_bytes(n,'little');bad=False
  try:raw_gate(ff,cc)
  except AssertionError:bad=True
  need(bad,'raw mutant rejected '+label);negatives.append({'name':label,'PC':p,'rejected':True,'kind':'in-memory raw operand mutation, not target execution'})
 sy,_,_=symbols(relref(root,receipt['modes']['c']['integrated_object']));badrows=copy.deepcopy(sy);r=next(r for r in badrows if r['name']=='__tsl9v4160_rom_entry');r['shndx']=0xfff1;r['value']=0x40000;rejected=False
 try:native_gate(badrows)
 except AssertionError:rejected=True
 need(rejected,'ABS address cannot provide resident body');negatives.append({'name':'numericABS_masquerade','rejected':True,'kind':'actual symbol metadata copied in-memory then changed; no compiled fixture'})
 return {'schema':'ID2966-reset-to-V131-reference-entry-reuse-contract-v1','passed':True,'blocking_findings':[],
 'source_sha256':{n:sha((root/n).read_bytes()) for n in FILES},'original_firmware_sha256':sha(f),'candidate_carrier_sha256':sha(c),'candidate_HEX_sha256':sha(rawhex),'source_map_sha256':sha((HERE/'source-map.json').read_bytes()),'stage_receipt_sha256':stage['receipt_sha256'],'actual_native':modes,
 'original_handoff':{'reset_entry':0x186aa,'GP':0x20004000,'SP':0x20010000,'initializer_source':0x1ab60,'initializer_bytes':128,'BSS_end_exclusive':0x2000c958,'CSR_events':[{'PC':0x186fa,'CSR':0xbc0,'operation':'WRITE','value':31},{'PC':0x18700,'CSR':0x804,'operation':'WRITE','value':3},{'PC':0x1870c,'CSR':0x300,'operation':'SET_OR','value':0x1888},{'PC':0x1871c,'CSR':0x305,'operation':'WRITE','value':0x803b},{'PC':0x1872c,'CSR':0x341,'operation':'WRITE','value':0x9008}],'clock_call_PC':0x18720,'clock_entry':0x1874a,'handoff_PC':0x18730,'handoff_target':0x40000,'JAL_rd':0,'fallthrough_or_new_RA_not_implied':True},
 'reuse_seams':[{'API':'rc_reset / RC_HANDOFF','usable':'Explicit target40000 provider boundary after clock andMEPCwrite; keep terminalRC_TRANSFER even if the callback acknowledges RETURNED.','gap':'initial_gp/sp are prefix diagnostics; rc_model has no live GPR/CSRbank/RA and does not attest postclock registers.'},{'API':'vc_clock','usable':'Typed numericMMIO plus caller-supplied entrySP and explicit RETURNED/HALT/TRANSFER/observationbudget.','gap':'Use declared shared state/provider adapter; returning is not proof of physical clock success or register ABI.'},{'API':'iq_model / IQ_MRET','usable':'Pattern of known-mask GPR/MEPC and explicit terminalMRET request with TRANSFER boundary.','gap':'Do not call iq_restore_8448 or iq_irq_8498 for residententry: they impose IRQframe128 and CSR804/frame operations absent from this entry.'},{'API':'rp_copy','usable':'Separate V131 reference profile and typed memory/MMIO/nonreturn interfaces may inform adapter style.','gap':'It models bytecopy4004C only, not startup seed wordcopy or initializer.'},{'API':'RC_WCH_64BE955_V130 / RK / GB','usable':'Keep oldprofile/sourcecontracts intact; typed provider boundaries may compose explicitly.','gap':'No complete V131 residententry/seed/initializer C implementation exists in these audited sources; profile names or common addresses do not supply it.'}],
 'candidate_control':{'entry':0x6de7e,'sets_GP':0x20004000,'sets_SP':0x20010000,'initializer_call_PC':0x6deba,'initializer_entry':0x6de0c,'call_RA':0x6debe,'initializer_SP':0x2000fff0,'saved_RA_address':0x2000fffc,'save_RA_PC':0x6de12,'fresh_load_RA_PC':0x6de72,'SP_plus16_PC':0x6de74,'copy_calls':[{'PC':0x6de4a,'target':0x20000010,'continuation':0x6de52},{'PC':0x6de6a,'target':0x20000010,'continuation':0x6de72}],'zero_tail_PC':0x6de76,'zero_tail_target':0x20000022,'zero_returns_through':'fresh restoredRA, not hardcoded6DEBE','outer_MRET_PC':0x6debe,'candidate_writes_MEPC_or_MSTATUS':False},
 'absent_source_condition':{'second_source':0x6eaa4,'requested_bytes':140,'captured_bytes':136,'missing_start':0x6eb2c,'missing_end_exclusive':0x6eb30,'missing_destination_word':0x20002ef8,'later_zero_overlap_not_proof_of_prior_read_success':True,'missing_word_synthesized':False},
 'minimum_bridge_contract':['Explicit V131 reference opt-in; never bind it as the original physical ROM or a native UND provider.','Use one shared known-mask memory/provider context for original reset, clock, candidate seed/wordcopy/zero and savedRA stack.','Carry provider-owned CSRbank: originalMSTATUS is OR1888 over prior state, MEPC receives9008 after clock. CandidateMRET must use live suppliedCSRstate, not assume an immutable entry snapshot.','Candidate prelude independently sets GP/SP; do not pass rc_model.initial_gp/sp as postclock liveness proof. If future API carries GPRsnapshot, state exactly which values it overwrites.','Verify/attest copied seed code bytes at20000010..40 before applying its semantic helper body; no target execution or implicit instruction-coherence proof.','Model initializerSP-16/storeRA and fresh stack load before tailzero; do not substitute constant6DEBE for restoreddata. Known divergent return route is TRANSFER; unknown route is a boundary.','First/second wordcopy use inclusive lastword, retaining shared overwrite words and source read order. Absent source4B must remain absent; explicit successful unknown source read is a separate synthetic provider condition.','MRET is a typed terminal control obligation carrying liveMEPC/MSTATUS/GP/SP snapshots as available. Provider acknowledgment must not become ordinary Creturn, privilege change or target execution.','Keep all current691 allocations/8280RELA and true__rom_entry UND intact. A numericwitness ABS40000 is neither code nor ABI.'],
 'proof_obligations':['sourceworker must bind all V131 seed/init/rawfields and sparse HEXcoverage','physical residentidentity/ISA/privilege/vendorCSR804/BC0/MTVEC semantics','physical RAM/stack capacity and reservedlowRAM ownership','instructionvisibility/coherence after RAM codecopy; entry has no invented FENCE.I','clock callback return/registerpreservation and asynchronous IRQeffects','MMIO/memory accesses and absent final sourceword return or fault','fresh restoredRA and target continuation after copy/zero','original caller/C/IRQ ABI and actualMRET target acceptance'],
 'negative_cases':negatives,'original_resident_identity_proved':False,'native_resident_UND_closed':False,'synthetic_candidate_only':True,'physical':False,'target_execution':False,'emulation':False,'network':False,'hardware':False,'provider_generated':False,'OTA_ready':False}
def write_sources(root):
 spans=[]
 for tag,path,base,pc,n in [('ID2966',root/FW,0x8000,0x186aa,138),('V131',root/CAR,0x40000,0x6de7e,68),('V131',root/CAR,0x40000,0x6de0c,114),('V131',root/CAR,0x40000,0x40280,48)]:
  b=path.read_bytes();q=subprocess.run(['C:/Users/locky/Tools/radare2/bin/r2.exe','-q','-a','riscv','-b','32','-m',hex(base),'-c',f'pDj {n} @ {pc};q',str(path)],capture_output=True,text=True,check=True,timeout=45);rows=[{'PC':r['addr'],'width':r['size'],'raw_hex':r['bytes'],'disassembly':r['opcode']} for r in json.loads(q.stdout)];need(sum(r['width'] for r in rows)==n,'full source boundary');spans.append({'source':tag,'originalVA':pc,'bytes':n,'sha256':sha(b[pc-base:pc-base+n]),'instructions':rows})
 funcs=[]
 for file,names in FUNCTIONS.items():
  s=(root/file).read_text(encoding='utf8')
  for name in names:
   a,b=fun(s,name);t=s[a:b];funcs.append({'file':file,'name':name,'start_char':a,'end_char':b,'line':s.count('\n',0,a)+1,'source_utf8':t,'sha256':sha(t.encode())})
 (HERE/'source-map.json').write_bytes(enc({'schema':'ID2966-V131-resident-entry-reuse-source-map-v1','native_spans':spans,'functions':funcs,'target_execution':False}))
def main():
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');p.add_argument('--write-sources',action='store_true');p.add_argument('--repo-root',type=Path,default=DEFAULT);a=p.parse_args();root=a.repo_root.resolve()
 if a.write_sources:write_sources(root)
 r=derive(root)
 if a.check:
  need(load(HERE/'review.json')==r,'exact source/ELF review replay');s=load(HERE/'seal.json');need(s['passed'],'seal pass');need({m['path'] for m in s['members']}=={q.name for q in HERE.iterdir() if q.is_file() and q.name!='seal.json'},'members set')
  for m in s['members']:q=HERE/m['path'];need(q.stat().st_size==m['bytes'] and sha(q.read_bytes())==m['sha256'],'member hash')
 else:(HERE/'review.json').write_bytes(enc(r))
 print(json.dumps({'passed':True,'readonly':a.check,'native_modes':2,'allocations':691,'RELA':8280,'true_UND':1,'negative_cases':len(r['negative_cases']),'target_execution':False,'physical':False}))
if __name__=='__main__':main()
