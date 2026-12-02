"""Bounded offline V1.31 copy mapping / legacy host seam audit. No target run."""
import argparse,hashlib,json,re,struct,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
CAND=ROOT/'apk-analysis/tsl9-wch-resident-candidate-2026-10-21'
CARRIER=CAND/'carrier-dec2023/REFERENCE-CANDIDATE-ONLY-00040000-0006EA66.bin'
HEX=CAND/'original-dec2023/wchble_rom.hex'
OLD=ROOT/'apk-analysis/tsl9-function-hardware/tenth-round/rom/fresh-candidate-decode.json'
CONTRACT=ROOT/'apk-analysis/tsl9-function-hardware/tenth-round/rom/contracts.json'
SRC=ROOT/'experiments/tsl9-contract-model/src'
COPY_SHA='558a82658cb54901945d4c2884f2e87e763f64d57c0cafa831307beb44ae0c36'
CSHA='133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22'
HSHA='11d849ac3333535b31dae1941afd8d59fa99ad7760de5c1e64bdfcc8c0024bb5'
FILES=['rom_candidate.c','rom_candidate.h','rom_kernel.c','rom_kernel.h','feature.c','feature.h','general_ble.c','general_ble.h','general_helpers.c','general_helpers.h','ram_bridge.c','ram_bridge.h']
SPANS=[(0x405a2,58),(0x6de0c,114),(0x6de7e,68),(0x40280,48)]
sha=lambda b:hashlib.sha256(b).hexdigest()
sx=lambda x,n:x-(1<<n) if x&(1<<(n-1)) else x
enc=lambda j:(json.dumps(j,ensure_ascii=False,indent=2)+'\n').encode()
load=lambda p:json.loads(p.read_bytes())
def need(v,m):
 if not v:raise AssertionError(m)
def ihex(raw):
 need(sha(raw)==HSHA,'fixed V1.31 original HEX identity');mem={};base=0;eof=False
 lines=raw.decode('ascii').splitlines();need(len(lines)<20000,'bounded HEX records')
 for line in lines:
  need(not eof and line.startswith(':'),'HEX EOF/record');r=bytes.fromhex(line[1:]);n=r[0];a=int.from_bytes(r[1:3],'big');t=r[3];d=r[4:-1]
  need(len(r)==n+5 and sum(r)%256==0,'HEX checksum/length')
  if t==0:
   for k,v in enumerate(d):p=base+a+k;need(0x40000<=p<0x80000 and p not in mem,'HEX source ownership');mem[p]=v
  elif t==2:need(n==2,'segment size');base=int.from_bytes(d,'big')<<4
  elif t==4:need(n==2,'linear size');base=int.from_bytes(d,'big')<<16
  elif t==1:need(n==0,'EOF size');eof=True
  else:need(t in (3,5) and n==4,'start record')
 need(eof,'HEX EOF present');return mem
def u(b,p,n=4):return int.from_bytes(b[p-0x40000:p-0x40000+n],'little')
def addi(b,p):
 x=u(b,p);need(x&0x707f==0x13,'ADDI');return((x>>7)&31,(x>>15)&31,sx(x>>20,12))
def lui(b,p):
 x=u(b,p);need(x&127==0x37,'LUI');return((x>>7)&31,x&0xfffff000)
def auipc_addi(b,p):
 x=u(b,p);need(x&127==0x17,'AUIPC');rd=(x>>7)&31;d,s,v=addi(b,p+4);need(d==s==rd,'AUIPC own ADDI');return(rd,(p+(x&0xfffff000)+v)&0xffffffff)
def branch(b,p):
 x=u(b,p);need(x&127==0x63,'branch');v=((x>>31)&1)*4096+((x>>25)&63)*32+((x>>8)&15)*2+((x>>7)&1)*2048
 return((x>>12)&7,(x>>15)&31,(x>>20)&31,p+sx(v,13))
def cb(b,p):
 x=u(b,p,2);need(x&0xe003 in (0xc001,0xe001),'C.BEQZ/BNEZ');v=((x>>12)&1)*256+((x>>10)&3)*8+((x>>5)&3)*64+((x>>3)&3)*2+((x>>2)&1)*32
 return((x>>13)&7,8+((x>>7)&7),p+sx(v,9))
def jal(b,p):
 x=u(b,p);need(x&127==0x6f,'JAL');v=((x>>31)&1)*0x100000+((x>>21)&1023)*2+((x>>20)&1)*0x800+((x>>12)&255)*0x1000
 return((x>>7)&31,p+sx(v,21))
def pair_call(b,p):
 x=u(b,p);y=u(b,p+4);need(x&127==0x17 and y&0x707f==0x67 and (x>>7)&31==(y>>15)&31,'AUIPC/JALR own pair')
 return((y>>7)&31,(p+(x&0xfffff000)+sx(y>>20,12))&0xfffffffe)
def copy_gate(b):
 need(lui(b,0x405a2)==(15,0x40024000),'MMIO base')
 x=u(b,0x405a6);need((x&0x707f,(x>>7)&31,(x>>15)&31,sx(x>>20,12))==(0x2003,14,15,524),'MMIO LW32 saved a4')
 need(u(b,0x405aa)==0x2007a623 and u(b,0x405ae)==0x100f,'zero MMIO then FENCE.I')
 need(cb(b,0x405b2)==(6,10,0x405ba) and cb(b,0x405b4)==(6,11,0x405ba) and cb(b,0x405b8)==(7,12,0x405c4),'null/length guards')
 need(u(b,0x405be)==0x20e7a623 and u(b,0x405c2,2)==0x8082,'restore saved MMIO then RET')
 need(u(b,0x405c4)==0x00f586b3 and u(b,0x405c8)==0x0006c803 and u(b,0x405cc)==0x00f506b3,'source ADD/LBU then destination ADD')
 need(u(b,0x405d0,2)==0x0785 and u(b,0x405d2)==0x01068023,'increment index then SB8')
 need(branch(b,0x405d6)==(1,12,15,0x405c4) and u(b,0x405da,2)==0xb7c5,'forward loop to common restore')
 return True
def mapping_gate(b):
 need(u(b,0x4004c)==0x20000332,'candidate slot4004C raw RAM entry')
 need(jal(b,0x40000)==(0,0x6de7e),'current entry')
 need(auipc_addi(b,0x6de8e)==(10,0x40280) and auipc_addi(b,0x6de96)==(11,0x20000010) and auipc_addi(b,0x6de9e)==(12,0x20000040),'seed source/destination/bound')
 need(branch(b,0x6deb6)==(6,11,12,0x6deaa) and jal(b,0x6deba)==(1,0x6de0c),'seed exclusive branch/init call')
 need(lui(b,0x6de38)==(10,0x40000) and addi(b,0x6de46)==(10,10,0x2b0),'code copy source')
 need(lui(b,0x6de34)==(11,0x20000000) and addi(b,0x6de42)==(11,11,64),'code copy destination')
 need(lui(b,0x6de30)==(12,0x20003000) and addi(b,0x6de3e)==(12,12,-400),'inclusive code copy endpoint')
 need(pair_call(b,0x6de4a)==(1,0x20000010),'actual copy helper call')
 need(branch(b,0x40280)==(7,12,11,0x40286),'inclusive helper BGEU')
 need(0x402b0+(0x20000332-0x20000040)==0x405a2,'source mapping equation')
 copy_gate(b);return True
def block_end(s,p):
 d=0;q=None;i=p
 while i<len(s):
  c=s[i]
  if q:
   if c=='\\':i+=2;continue
   if c==q:q=None
  elif c in ('"',"'"):q=c
  elif s.startswith('//',i):j=s.find('\n',i+2);i=len(s) if j<0 else j;continue
  elif s.startswith('/*',i):j=s.find('*/',i+2);need(j>=0,'C comment end');i=j+2;continue
  elif c=='{':d+=1
  elif c=='}':
   d-=1
   if d==0:return i+1
  i+=1
 raise AssertionError('C block extent')
def function(s,name):
 hits=list(re.finditer(r'(?m)^(?:static\s+)?[A-Za-z_]\w*\s+'+re.escape(name)+r'\s*\([^;{}]*\)\s*\{',s));need(len(hits)==1,'unique C function '+name);p=hits[0].start();return p,block_end(s,s.index('{',hits[0].start(),hits[0].end()))
FUNCS={'rom_candidate.c':['begin','rc_attach','rc_rom_status'],'rom_kernel.c':['begin','rk_attach'],'ram_bridge.c':['general_invoke','external_copy'],'general_ble.c':['copy','uid_equal'],'feature.c':['tf_reset_scope']}
def source_gate(s):
 required={'rom_candidate.h':['RC_PHYSICAL_UNKNOWN=0, RC_WCH_64BE955_V130=1'],
 'rom_candidate.c':['profile!=RC_WCH_64BE955_V130'],
 'rom_kernel.c':['a->profile!=RC_WCH_64BE955_V130'],
 'ram_bridge.c':['if(r->kind==GB_ROM_COPY && m->memory.backend.memory_contracts)','if(m->candidate && (r->arguments[1]==0','for(i=0;i<n;i++)','address=r->arguments[1]+(uint32_t)i','m->memory.ram[address-TF_RAM_BASE]=value','if(m->external.rom_copy)m->external.rom_copy'],
 'general_ble.c':['call(m,GB_ROM_COPY,76,site,args,3','GB_ROM_COPY,76,0x92b4','GB_ROM_COPY,76,0x92ce'],
 'feature.c':['if(m->backend.memory_contracts==1)']}
 for name,ts in required.items():
  for t in ts:need(t in s[name],'source seam '+name)
 return True
def derive(carrier,hexpath,legacy,legacy_contract,src):
 b=carrier.read_bytes();need(len(b)==191078 and sha(b)==CSHA,'current V1.31 carrier');mem=ihex(hexpath.read_bytes())
 need(all(mem.get(0x40000+i)==v for i,v in enumerate(b)),'whole primary segment source equality without holes')
 mapping_gate(b);old=load(legacy);need(old['source']['raw_sha256']=='42766be9b9aea7a819b61ee6bdb6c49c47838b2177947a460364888c4b621c57','legacy V1.30 source provenance')
 r=next(r for r in old['regions'] if r['label']=='tmos_memcpy');oldraw=bytes.fromhex(r['raw_hex']);need(sha(oldraw)==r['sha256']==COPY_SHA and oldraw==b[0x5a2:0x5dc],'actual saved V1.30 copy bytes equal V1.31')
 oldc=load(legacy_contract);need(oldc['revision']=='64be9554615df522899579633530fd234d685682' and oldc['hex_raw_sha256']==old['source']['raw_sha256'],'legacy contract exact source binding')
 need(oldc['tmos_memcpy']['table_va']=='0x4004C' and oldc['tmos_memcpy']['table_word']=='0x20000332' and oldc['tmos_memcpy']['rom_backing']=='0x405A2','legacy reported slot/source')
 oldentry=next(r for r in old['regions'] if r['label']=='entry');oldinit=next(r for r in old['regions'] if r['label']=='reset_body');need(oldentry['rom_address']==0x6dd04 and oldinit['rom_address']==0x6dc92,'different legacy entry/init')
 sources={n:(src/n).read_text(encoding='utf8') for n in FILES};source_gate(sources)
 sm=load(HERE/'source-map.json')
 need(sm['legacy_saved_raw_regions']==[x for x in old['regions'] if x['label'] in ['entry','reset_body','stage1_copy_primitive','tmos_memcpy']],'saved raw legacy source rows')
 for r in sm['native_spans']:
  raw=b[r['originalVA']-0x40000:r['originalVA']-0x40000+r['bytes']];need(sha(raw)==r['sha256'],'source span')
  for row in r['instructions']:need(b[row['PC']-0x40000:row['PC']-0x40000+row['width']].hex()==row['raw_hex'],'r2 original bytes')
 for r in sm['functions']:
  s=sources[r['file']];x,y=function(s,r['name']);need(s[x:y]==r['source_utf8'] and sha(s[x:y].encode())==r['sha256'],'C source function exact')
 vp=u(b,0x40034);z=b.index(0,vp-0x40000);marker=b[vp-0x40000:z].decode();need(marker=='CH32V20x_BLE_LIB_V1.31','candidate full version marker')
 negatives=[]
 for label,p,value,width in [('wrong_RAM_slot',0x4004c,0x20000334,4),('wrong_copy_source',0x6de46,u(b,0x6de46)^0x100000,4),('LBU_to_LW',0x405c8,u(b,0x405c8)^0x6000,4),('SB_to_SW',0x405d2,u(b,0x405d2)^0x2000,4),('BNE_to_BEQ',0x405d6,u(b,0x405d6)^0x1000,4),('no_FENCEI',0x405ae,0x13,4),('wrong_restore',0x405be,u(b,0x405be)^0x100000,4)]:
  bad=bytearray(b);bad[p-0x40000:p-0x40000+width]=value.to_bytes(width,'little');rejected=False
  try:mapping_gate(bad)
  except AssertionError:rejected=True
  need(rejected,'operand mutation rejected '+label);negatives.append({'name':label,'PC':p,'rejected':True})
 return {'schema':'WCH-V131-copy-reference-version-and-reuse-audit-v1','passed':True,'blocking_findings':[],
 'source_identities':{'current_carrier_sha256':CSHA,'current_HEX_sha256':HSHA,'current_HEX_git_blob_sha1':hashlib.sha1(b'blob '+str(hexpath.stat().st_size).encode()+b'\0'+hexpath.read_bytes()).hexdigest(),'legacy_saved_decode_sha256':sha(legacy.read_bytes()),'legacy_saved_contract_sha256':sha(legacy_contract.read_bytes()),'legacy_full_original_HEX_reverified_this_scope':False,'source_map_sha256':sha((HERE/'source-map.json').read_bytes()),'host_sources':{n:sha((src/n).read_bytes()) for n in FILES}},
 'current_mapping':{'marker':marker,'version_pointer_slot':0x40034,'version_pointer':vp,'copy_slot':0x4004c,'slot_raw_value':0x20000332,'entry':0x6de7e,'initializer':0x6de0c,'seed_source':0x40280,'seed_destination':0x20000010,'seed_bytes':48,'code_copy_source':0x402b0,'code_copy_destination':0x20000040,'inclusive_last_word':0x20002e70,'code_copy_end_exclusive':0x20002e74,'copy_helper':0x20000010,'copy_body_flash':0x405a2,'copy_body_RAM':0x20000332,'copy_body_bytes':58,'copy_body_sha256':COPY_SHA,'conditional_on_init_memory_and_instruction_visibility':True},
 'version_comparison':{'old_profile':'RC_WCH_64BE955_V130','old_full_marker_reported':'CH32V20x_BLE_LIB_V1.30','old_entry':0x6dd04,'new_entry':0x6de7e,'old_initializer':0x6dc92,'new_initializer':0x6de0c,'copy_slot_same_as_legacy_saved_contract':True,'copy_mapped_source_same':True,'copy_raw_58B_equal':True,'whole_profile_equivalent':False,'legacy_evidence_level':'Saved source-provenanced raw region/operand decode and contracts, not a freshly loaded complete V1.30 HEX.'},
 'copy_body_contract':{'RAM_entry':0x20000332,'bytes':58,'instructions':18,'prelude':[{'PC':0x20000336,'kind':'READ32','address':0x4002420c,'saved_in':'a4'},{'PC':0x2000033a,'kind':'WRITE32','address':0x4002420c,'value':0},{'PC':0x2000033e,'kind':'FENCE.I'}],'guard_PCs':[0x20000342,0x20000344,0x20000348],'null_or_zero':'After prelude, either pointer0 or length0 causes no payload read/write; restore still occurs.','per_byte_order':'ascending index i: LBU(src+i) at20000358; SB(dst+i) at20000362; repeat while i!=length','restore_PC':0x2000034e,'return_PC':0x20000352,'incidental_a0':'entry destination remains unchanged; declared candidate API is void','explicit_register_writes':['a3','a4','a5','a6'],'explicit_register_preservation_only':'This bounded body does not write sp/ra/s0/s1/s2/a0/a1/a2; memory alias effects, IRQs and physical MMIO behavior remain separate conditions.','overlap':'forward byte effects, no backward path/snapshot; not memmove','address_arithmetic':'32bit wrapping additions; no subsequent range/alignment/fault guard in this body','normal_RV32_decoder_sufficient_for_this_58B':True,'physical_semantics_proved':False},
 'reuse':{'rom_candidate_kernel':'Existing APIs/profile explicitly V1.30; no exposed full slot76 copy API in audited headers, and profile gating must remain unchanged.','ram_bridge_general_invoke':'Has explicitly opted-in GB_ROM_COPY byte-loop, null/zero/incidentalA0 candidate shortcuts and known-mask SRAM writes; useful partial host memory seam, no candidate MMIO/FENCE/primitive nonreturn sequence.','general_ble':'Provides typed GB_ROM_COPY offset76 and abstract OUT-buffer UID8+6; preserves call boundary but delegates copy effects.','external_copy':'Void old callback lacks HALT/TRANSFER; do not silently use it for full resident control contract.','feature':'memory_contracts host memset/copy assumptions are not resident copy ABI evidence.','recommended_new_seam':['Separate explicit V1.31 reference descriptor/carrier/body hash, not changed RC_WCH_64BE955_V130 enum.','Numeric read8/write8/MMIO read32/write32/FENCE.I typed effects; preserve live order, known masks, observer limits and nonreturn prefix.','UB_COPY receives exact dst/src/length, raw/normalized slot target and continuation; bind only selected known20000332+verified initialization reference context.','BC_INDIRECT_COPY may share that explicit reference provider; RETURNED scalar is incidental entrydst, not a declared C return promise.','Synthetic caller supplies memory including identity source; no physical1FFFF7E8 reads or UID packets.']},
 'negative_cases':negatives,'limits':['V1.31 public reference is not original installed BOOT physical resident.','58B copy identity does not establish heap/task/clock/radio/internal-state profile compatibility.','Whole resident startup still has earlier source-coverage/runtimeconditions; this scope does not execute or repair it.','No C copy implementation/provider generated in this audit; raw operands and existing source seams only.','No actualUID, targetCPU execution/emulation, network, hardware, nativeROOT or D mutation.'],'target_execution':False,'emulation':False,'network':False,'hardware':False,'actual_UID_used':False,'provider_generated':False}
def write_sources(carrier,legacy,src):
 b=carrier.read_bytes();need(sha(b)==CSHA,'carrier fixed before focused disassembly');spans=[]
 for pc,n in SPANS:
  cp=subprocess.run(['C:/Users/locky/Tools/radare2/bin/r2.exe','-q','-a','riscv','-b','32','-m','0x40000','-c',f'pDj {n} @ {pc};q',str(carrier)],capture_output=True,text=True,check=True,timeout=45)
  rows=[{'PC':x['addr'],'width':x['size'],'raw_hex':x['bytes'],'disassembly':x['opcode']} for x in json.loads(cp.stdout)];need(sum(x['width'] for x in rows)==n,'full span partition')
  spans.append({'originalVA':pc,'bytes':n,'sha256':sha(b[pc-0x40000:pc-0x40000+n]),'instructions':rows})
 funcs=[]
 for name,ns in FUNCS.items():
  s=(src/name).read_text(encoding='utf8')
  for n in ns:
   x,y=function(s,n);snippet=s[x:y];funcs.append({'file':name,'name':n,'start_char':x,'end_char':y,'line':s.count('\n',0,x)+1,'source_utf8':snippet,'sha256':sha(snippet.encode())})
 old=load(legacy);oldrows=[x for x in old['regions'] if x['label'] in ['entry','reset_body','stage1_copy_primitive','tmos_memcpy']]
 (HERE/'source-map.json').write_bytes(enc({'schema':'WCH-V131-copy-source-map-v1','native_spans':spans,'legacy_saved_raw_regions':oldrows,'functions':funcs,'target_execution':False}))
def main():
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');p.add_argument('--write-sources',action='store_true');p.add_argument('--carrier',type=Path,default=CARRIER);p.add_argument('--hex',type=Path,default=HEX);p.add_argument('--legacy-decode',type=Path,default=OLD);p.add_argument('--legacy-contract',type=Path,default=CONTRACT);p.add_argument('--model-source',type=Path,default=SRC);a=p.parse_args()
 if a.write_sources:write_sources(a.carrier,a.legacy_decode,a.model_source)
 r=derive(a.carrier,a.hex,a.legacy_decode,a.legacy_contract,a.model_source)
 if a.check:
  need(load(HERE/'review.json')==r,'exact audit replay');s=load(HERE/'seal.json');need(s['passed'],'seal pass');need({m['path'] for m in s['members']}=={x.name for x in HERE.iterdir() if x.is_file() and x.name!='seal.json'},'scope member set')
  for m in s['members']:q=HERE/m['path'];need(q.stat().st_size==m['bytes'] and sha(q.read_bytes())==m['sha256'],'scope hash')
 else:(HERE/'review.json').write_bytes(enc(r))
 print(json.dumps({'passed':True,'readonly':a.check,'copy_bytes':58,'legacy_copy_equal':True,'source_functions':sum(map(len,FUNCS.values())),'negative_cases':len(r['negative_cases']),'target_execution':False,'physical_ABI_closed':False}))
if __name__=='__main__':main()
