"""Source-bound pre-existing clock-query coverage audit. No target execution."""
import argparse,copy,hashlib,json,struct,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
FW='exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
FILES=['experiments/tsl9-v4160-startup/src/initialization_native.c','experiments/tsl9-v4160-startup/src/initialization_native.h','experiments/tsl9-v4160-startup/src/core_flow_native.c','experiments/tsl9-v4160-clock-contract/src/clock_contract.c','experiments/tsl9-v4160-clock-contract/src/clock_contract.h','experiments/tsl9-v4160-runtime-loop/src/runtime_loop.c','experiments/tsl9-v4160-runtime-loop/src/runtime_loop.h','apk-analysis/tsl9-function-hardware/hardware/wch-ch32v20x.h']
sha=lambda b:hashlib.sha256(b).hexdigest()
load=lambda p:json.loads(p.read_bytes())
enc=lambda r:(json.dumps(r,ensure_ascii=False,indent=2)+'\n').encode()
def need(v,m):
 if not v:raise AssertionError(m)
def u(b,pc,n=4):return int.from_bytes(b[pc-0x8000:pc-0x8000+n],'little')
def raw_gate(b):
 for pc,width,bits in [(0x18834,4,0x40021737),(0x18838,2,0x435c),(0x1883c,2,0x8bb1),(0x18850,4,0x06f1a623),(0x18858,2,0x43dc),(0x1885a,4,0x04018713),(0x18860,2,0x8bbd),(0x18864,4,0x0007c703),(0x18868,4,0x06c18793),(0x1886c,2,0x439c),(0x1886e,4,0x00e7d7b3),(0x18872,4,0x06f1a623),(0x18876,2,0x8082),(0x18882,2,0x435c),(0x18884,2,0x4358),(0x1888e,2,0x0789),(0x18896,2,0x47c9),(0x1889e,4,0x80072703),(0x188b4,2,0x42d8),(0x188ce,2,0x42d8),(0x188c8,4,0x02e787b3),(0x188e0,2,0xb7e5),(0x1973c,4,0x06c18793),(0x19740,2,0x439c),(0x1974a,4,0x02e7d7b3),(0x1974e,4,0x0ff7f793),(0x19752,4,0x16f18f23),(0x19756,4,0x3e800713),(0x1975a,4,0x02e787b3),(0x1975e,4,0x16f19e23),(0x19762,2,0x8082)]:need(u(b,pc,width)==bits,'exact raw memory/control/arithmetic operand '+hex(pc))
 return True
def elf(path):
 b=path.read_bytes();h=struct.unpack_from('<16sHHIIIIIHHHHHH',b);need(h[0][:7]==b'\x7fELF\x01\x01\x01' and h[2]==243,'RV32ELF')
 ss=[struct.unpack_from('<10I',b,h[6]+i*h[11]) for i in range(h[12])];out=[]
 for s in ss:
  if s[1]!=2:continue
  st=ss[s[6]];names=b[st[4]:st[4]+st[5]]
  for at in range(s[4],s[4]+s[5],s[9]):
   n,v,z,inf,o,x=struct.unpack_from('<IIIBBH',b,at);name=names[n:names.find(b'\0',n)].decode()
   out.append({'name':name,'value':v,'bytes':z,'type':inf&15,'bind':inf>>4,'visibility':o,'shndx':x})
 return b,ss,out
def resolve(s):
 s=str(s).replace('\\','/');return ROOT/s[s.index('experiments/'):]
def derive():
 b=(ROOT/FW).read_bytes();need(len(b)==76800 and sha(b)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667','selected original');raw_gate(b)
 sm=load(HERE/'source-map.json')
 for row in sm['sources']:need(sha((ROOT/row['path']).read_bytes())==row['sha256'],'pre-existing frozen source '+row['path'])
 for row in sm['spans']:
  pc=row['originalVA'];need(sha(b[pc-0x8000:pc-0x8000+row['bytes']])==row['sha256'],'exact raw span')
  for x in row['instructions']:need(x['PC']==pc and b[pc-0x8000:pc-0x8000+x['width']].hex()==x['raw_hex'],'complete instruction row');pc+=x['width']
  need(pc==row['originalVA']+row['bytes'],'cold tail not firstRET-truncated')
 need(sum(x['bytes'] for x in sm['spans'])==214 and sum(len(x['instructions']) for x in sm['spans'])==69,'214B69instructions')
 stage=load(ROOT/'exports/v4160-image-fidelity-stage.json');rp=resolve(stage['receipt']);need(sha(rp.read_bytes())==stage['receipt_sha256']=='2e6585594c1b02de058e2fbb5838f591a5915efed7bc461b9083e99a2e97b8bd','actual native receipt')
 r=load(rp);modes={}
 for mode,m in r['modes'].items():
  p=resolve(m['integrated_object']);need(sha(p.read_bytes())==m['integrated_sha256'],'actual integratedobject');blob,ss,sy=elf(p)
  need(sum(1 for x in ss if x[2]&2 and x[5])==691 and sum(x[5]//x[9] for x in ss if x[1]==4)==8280,'actualnativecounts')
  need([x['name'] for x in sy if x['bind'] and x['name'] and not x['shndx']]==['__tsl9v4160_rom_entry'],'true strictresidentUND')
  rows=[]
  for pc,n in [(0x18834,174),(0x1973c,40)]:
   x=next(x for x in sy if x['name']=='__tsl9v4160_call_'+format(pc,'x'));s=ss[x['shndx']];raw=blob[s[4]:s[4]+s[5]]
   need(x['bind']==1 and x['type']==2 and x['bytes']==n and x['value']==x['visibility']==0 and s[2]==6 and s[5]==n,'true boundedFUNC storage')
   need(raw==b[pc-0x8000:pc-0x8000+n],'actual native section original bytes')
   rows.append({**x,'originalVA':pc,'section_flags':s[2],'section_bytes':s[5],'sha256':sha(raw),'RELA_count':sum(z[5]//z[9] for z in ss if z[1]==4 and z[7]==x['shndx'])})
  modes[mode]={'integrated_sha256':m['integrated_sha256'],'providers':rows}
 texts={n:(ROOT/n).read_text(encoding='utf-8-sig') for n in FILES}
 need('Original1874A..18834' in texts[FILES[4]] and 'vc_flow vc_clock(' in texts[FILES[3]],'existing readable clock ends beforequery')
 need('.type __tsl9v4160_call_18834,@function' in texts[FILES[0]] and '.type __tsl9v4160_call_1973c,@function' in texts[FILES[0]],'prior coverage native asm only')
 need('0x9254,0x9258,0x925c' in texts[FILES[5]] and '0x18834,0x9a42,0x1973c' in texts[FILES[5]],'actual ML bridge call order')
 negative=[]
 for label,pc,width,value in [('clockbasewriteoffset',0x18850,4,u(b,0x18850)+(4<<7)),('prescalerreadwidth',0x18864,4,u(b,0x18864)^(4<<12)),('cachedsecondclockread',0x1886c,2,0x0001),('PLLsecondfreshread',0x18884,2,0x0001),('postRETcoldtail',0x188e0,2,0x0001),('DIVUsigned',0x1974a,4,u(b,0x1974a)^(1<<12)),('quotientnotbyte',0x1974e,4,0x00078793),('bytewritewidth',0x19752,4,u(b,0x19752)|(2<<12)),('halfwriteoffset',0x1975e,4,u(b,0x1975e)^128),('derivedreturnmissing',0x19762,2,0x0001)]:
  changed=bytearray(b);changed[pc-0x8000:pc-0x8000+width]=value.to_bytes(width,'little')
  try:raw_gate(changed)
  except AssertionError as e:negative.append({'case':label,'rejected':True,'reason':str(e),'kind':'in-memory raw operand checker fixture, no ISA execution'})
  else:raise AssertionError('negative accepted')
 return {'schema':'ID2966-system-clock-query-pre-existing-reuse-v1','passed':True,'blocking_findings':[],'raw_bytes':214,'instructions':69,'source_map_sha256':sha((HERE/'source-map.json').read_bytes()),'native_receipt_sha256':sha(rp.read_bytes()),'modes':modes,
  'coverage':{'18834':'174B native inlineasm FUNC; no prior readableC implementation in the audited legacy set','1973C':'40B native inlineasm FUNC; no prior readableC implementation in the audited legacy set','1874A':'separate234B readable vc_clock, exclusive end18834; do not call it a second time for9254','new_round_SF':'parent is now creating this new semantic port; excluded from pre-existing source pins'},
  'query_contract':{'entry':0x18834,'end_exclusive':0x188e2,'SP_frame':0,'RA_written':False,'A0_written':False,'effects':'MMIO READ32 only; RAM writes GP+108, table read8 GP+64+index0..15; RETURN uses live normalized RA','first_read':{'PC':0x18838,'address':0x40021004},'base_write_PC':0x18850,'fresh_prescale_PC':0x18858,'table_read_PC':0x18864,'fresh_clockload_PC':0x1886c,'final_clockwrite_PC':0x18872,'return_PC':0x18876,'coldbytes_after_firstRET_must_preserve':106,'selected_numeric_bases':[4000000,8000000,16000000,32000000],'hardware_frequency_measurement_or_chip_identity':False},
  'derived_contract':{'entry':0x1973c,'bytes':40,'source':'fresh32[GP+108]','arithmetic':'((clock DIVU8000000)&255); then multiply that truncated byte by1000','writes':[{'PC':0x19752,'offset':382,'width':1},{'PC':0x1975e,'offset':380,'width':2}],'return_PC':0x19762,'SP_RA_A0_written':False},
  'minimum_bridge':['Use actual ML9254->18834 returned_to9258 and ML925C->1973C returned_to9260, non-tail only, known normalized target/continuation.','All ML represented registers move into/out of SF. SP/GP/RA are live knownmask values; original source has no frame or call, and argumentA0 must not be replaced by a synthetic frequency scalar.','MMIO reads at separate sourcePCs are fresh; no reuse of earlierCFGR snapshots. Table read is fresh sharedRAM initialized byactualRuntime128Bcopy, not a hardcodedSDKtable.','GP+108 intermediatewrite, laterfreshread andfinalwrite use then-liveGP; effectprovider may explicitly alter GP/sharedmemory. Parent middle9A42 remainsopaque and may alterGP/clock before925C.','Returned status alone cannot assert callroute; SF_RETURN carries normalized liveRA, ML must validate returned_to. Unknowncontrol remainsunknown, HALT/TRANSFER/LIMIT preserve sourceprefix.','Strict capturedV131 source cannotMRET into main; use only an explicit synthetic missingword premise, not alteredcarrier. Preserve nativeROMUND and physicalABIunknown.'],
  'hardware_candidate':'Saved CH32V20x header RCC CFGR0 and EXTEN address layout is only a candidate consistency clue. Numeric8/16/32M choices do not identify physicalMCU or crystal. No otherBIN cross-version substitution or comparison was needed.',
  'negative_cases':negative,'new_engine_created':False,'physical_ABI_proved':False,'target_execution':False,'ISA_emulation':False,'network':False,'hardware':False,'native_UND_closed':False}
def write_sources():
 b=(ROOT/FW).read_bytes();spans=[]
 for pc,n in [(0x18834,174),(0x1973c,40)]:
  p=subprocess.run(['C:/Users/locky/Tools/radare2/bin/r2.exe','-q','-a','riscv','-b','32','-m','0x8000','-c',f'pDj {n} @ {pc};q',str(ROOT/FW)],capture_output=True,text=True,check=True,timeout=45)
  spans.append({'originalVA':pc,'bytes':n,'raw_hex':b[pc-0x8000:pc-0x8000+n].hex(),'sha256':sha(b[pc-0x8000:pc-0x8000+n]),'instructions':[{'PC':x['addr'],'width':x['size'],'raw_hex':x['bytes'],'disassembly':x['opcode']} for x in json.loads(p.stdout)]})
 sources=[]
 for name in FILES:
  p=ROOT/name;s=p.read_text(encoding='utf-8-sig');hits=[{'line':i,'text':line[:220]} for i,line in enumerate(s.splitlines(),1) if any(t in line for t in ['18834','1973c','1973C','vc_clock','Original1874A','RCC_BASE','EXTEN_BASE','CFGR0;'])]
  sources.append({'path':name,'sha256':sha(p.read_bytes()),'bounded_line_evidence':hits})
 (HERE/'source-map.json').write_bytes(enc({'schema':'ID2966-system-clock-query-reuse-source-map-v1','spans':spans,'sources':sources,'target_execution':False}))
def main():
 global ROOT
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');p.add_argument('--write-sources',action='store_true');p.add_argument('--repo-root',type=Path);a=p.parse_args()
 if a.repo_root:ROOT=a.repo_root.resolve()
 if a.write_sources:write_sources()
 r=derive()
 if a.check:
  need(load(HERE/'review.json')==r,'exact replay');s=load(HERE/'seal.json');need(s['passed'],'sealpass')
  need({x['path'] for x in s['members']}=={q.name for q in HERE.iterdir() if q.is_file() and q.name!='seal.json'},'exact members')
  for x in s['members']:
   q=HERE/x['path'];need(q.stat().st_size==x['bytes'] and sha(q.read_bytes())==x['sha256'],'sealedbytes')
 else:(HERE/'review.json').write_bytes(enc(r))
 print(json.dumps({'passed':True,'readonly':a.check,'bytes':214,'instructions':69,'native_modes':2,'static_negative_cases':10,'target_execution':False}))
if __name__=='__main__':main()
