"""Five original data consumers, static/read-only; no native producer or target."""
import hashlib, importlib.util, json, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
W=HERE.parents[2]
ROOT=W/'experiments/tsl9-v4160-startup'
RP=ROOT/'build/version-literal-extension-e18f9d93ea074c468930b7192aeeb65d/verification.json'
RS='c90df8154b0b7bb514693128ac1a1968de54382c7cff40b675feddd5422780bf'
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
FS='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
EP=W/'apk-analysis/tsl9-v4160-conditional-runtime-2026-10-21/integration-review/elf_review.py'
ES='a839df729fc5ee2eed347a85ae9acf4ddf6ca9c01431d3ce0e3a614e4d54e21e'
PRIOR=[('apk-analysis/tsl9-v4160-residual-image-2026-10-21/registration-contract/contract.json','58643b60e35a8f8d2af156c2d23e6c2484947fbac1b76312c943f213fcf8c5f9'),
 ('apk-analysis/tsl9-v4160-data-contracts-2026-10-20/read-domains/local-read-proof.json','02cfe1168354229678c1ed0b46eb0b7687719eb07429a307bc70153591d5fc7d')]
AD=bytes.fromhex('0201060302f0ff050954534c39')
SITES=[(0x19de0,0x887a,12,0x8884,0x401a4),(0x19dec,0x8db4,12,0x8dc2,0x40174),
       (0x19dec,0x8ee8,12,0x8ef6,0x40174),(0x19dfc,0x8fbc,13,0x8fcc,0x40130),
       (0x1a078,0xcf4e,15,None,None),(0x1a0d8,0xd2cc,11,0xd2d4,0x4004c)]
CRITICAL={0x8872:'b7070400',0x8876:'83a7471a',0x8882:'8145',
 0x8dbc:'b545',0x8dbe:'13056030',0x8ef0:'b545',0x8ef2:'13056030',
 0x8fc4:'4146',0x8fc6:'9145',0x8fc8:'13850100',
 0xd2c0:'b7070400',0xd2c4:'fc47',0xd2c6:'13853400',0xd2ca:'0d46',
 0xcf0a:'03473703',0xcf3a:'83474500',0xcf3e:'1207',0xcf40:'93861700',
 0xcf44:'bd8a',0xcf56:'3e97',0xcf58:'3697',0xcf5a:'83470700',
 0xcf7a:'0147',0xcf7c:'93767700',0xcf80:'9206',0xcf88:'7db7'}
def sha(b):return hashlib.sha256(b).hexdigest()
def j(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def pin(p):return {'path':p.relative_to(W).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}
def sx(n,b):return n-(1<<b) if n&(1<<(b-1)) else n
def need(v,m):
 if not v:raise AssertionError(m)
def parse_ad(data):
 at=0;rows=[]
 while at<len(data):
  size=data[at];need(size>=1 and at+size+1<=len(data),'AD length bounds')
  rows.append({'offset':at,'length_field':size,'type':data[at+1],'payload_hex':data[at+2:at+size+1].hex()})
  at+=size+1
 need(at==13 and len(rows)==3,'exact13B three-record extent')
 return rows
def critical_check(raw):
 for pc,h in CRITICAL.items():need(raw[pc-0x8000:pc-0x8000+len(bytes.fromhex(h))].hex()==h,'critical raw '+hex(pc))
def run():
 need(sha(FW.read_bytes())==FS and sha(RP.read_bytes())==RS and sha(EP.read_bytes())==ES,'source/receipt/parser hashes')
 raw=FW.read_bytes();r=j(RP);need(r['passed'] and len(r['allocations'])==641,'current641 receipt')
 deps=[]
 for rel,s in PRIOR:
  p=W/rel;need(sha(p.read_bytes())==s,'prior sealed source evidence');deps.append(pin(p))
 critical_check(raw)
 need(raw[0x19dec-0x8000:0x19dec-0x8000+13]==AD,'original13B AD identity')
 tlv=parse_ad(AD)
 spec=importlib.util.spec_from_file_location('independent_elf',EP);em=importlib.util.module_from_spec(spec);spec.loader.exec_module(em)
 modes=[];reference_rows=[]
 for mode in ['c','cpp']:
  mr=r['modes'][mode];op=Path(mr['integrated_object']);wp=op.parent/'ADDRESS-WITNESS-ONLY.elf'
  need(sha(op.read_bytes())==mr['integrated_sha256'] and sha(wp.read_bytes())==mr['numeric_witness_sha256'],'actual artifact hashes')
  e=em.ELF32(op);w=em.ELF32(wp)
  need(len([s for s in e.sections if s['flags']&2 and s['size']])==641 and len(e.relocations)==8107 and len(e.und())==30,'actual641/8107/30')
  refs=[]
  for target,pc,reg,call,slot in SITES:
   name='__tsl9v4160_address_'+format(target,'x');symbol=e.symbol(name)
   need((symbol['binding'],symbol['type'],symbol['index'],symbol['size'])==(1,0,0,0),'five canonicals remain UND')
   hits=[x for x in e.relocations if x['symbol']['name']==name and x['section'] in r['allocations'] and r['allocations'][x['section']]['originalVA']+x['offset']==pc]
   need(len(hits)==1 and hits[0]['type']==23 and hits[0]['addend']==0,'exact canonical HI')
   hi=hits[0];sec=e.bysection[hi['section']]
   lows=[x for x in e.relocations if x['section']==hi['section'] and x['type'] in(24,25) and x['symbol']['index']==sec['index'] and x['symbol']['value']==hi['offset']]
   need(len(lows)==1 and lows[0]['type']==24 and lows[0]['offset']==hi['offset']+4 and lows[0]['addend']==0,'ownLOWI')
   hb=raw[pc-0x8000:pc-0x8000+4];lb=raw[pc-0x8000+4:pc-0x8000+8]
   h=int.from_bytes(hb,'little');l=int.from_bytes(lb,'little')
   need((h&127,(h>>7)&31,l&0x707f,(l>>7)&31,(l>>15)&31)==(0x17,reg,0x13,reg,reg),'raw normal PCREL registers/opcodes')
   need((pc+sx(h&0xfffff000,32)+sx(l>>20,12))&0xffffffff==target,'raw canonical address')
   ws=w.bysection[hi['section']];need(ws['data'][hi['offset']:hi['offset']+8]==hb+lb,'witness originalVA pair bytes')
   if call:need(raw[call-0x8000:call-0x8000+2]==bytes.fromhex('8297'),'original indirect C.JALR')
   refs.append({'canonical':name,'target':target,'HI_PC':pc,'LOW_PC':pc+4,'register':reg,'raw_hex':(hb+lb).hex(),'call_PC':call,'nominal_slot':slot,'HI':hi,'own_LOW':lows[0]})
  for target in {s[0] for s in SITES}:
   name='__tsl9v4160_address_'+format(target,'x')
   need(len([x for x in e.relocations if x['symbol']['name']==name])==sum(t==target for t,*_ in SITES),'all actual canonical references accounted')
  for pc,h in CRITICAL.items():
   width=len(bytes.fromhex(h));owners=[(n,a) for n,a in r['allocations'].items() if a['kind']=='code' and a['originalVA']<=pc and pc+width<=a['originalVA']+a['bytes']]
   need(len(owners)==1,'critical instruction has one actual storage owner')
   n,a=owners[0];off=pc-a['originalVA'];need(w.bysection[n]['data'][off:off+width].hex()==h,'actual witness critical raw instruction')
  storage=[]
  for target,n in [(0x19de0,12),(0x19dec,13),(0x19dfc,12),(0x1a078,1),(0x1a0d8,3)]:
   overlap=[]
   for name,a in r['allocations'].items():
    if a['originalVA']<target+n and a['originalVA']+a['bytes']>target:
     sec=e.bysection[name];ws=w.bysection[name]
     objs=[x for x in e.symbols if x['index']==sec['index'] and x['type']==1]
     overlap.append({'section':name,'allocation':a,'type':sec['type'],'flags':sec['flags'],'size':sec['size'],
      'canonical_offset':target-a['originalVA'],'OBJECT_symbols':objs,'object_data_sha256':sha(sec['data']),
      'witness_data_sha256':sha(ws['data'])})
     need(ws['data']==raw[a['originalVA']-0x8000:a['originalVA']-0x8000+a['bytes']],'overlap witness original bytes')
   need(bool(overlap)==(target==0x1a078),'only1A078 inside existing storage')
   if target==0x1a078:
    need(len(overlap)==1 and overlap[0]['canonical_offset']==416 and overlap[0]['size']==432 and overlap[0]['flags']==2 and overlap[0]['type']==1,'exact old union metadata')
    need(any(s['name']=='__tsl9v4160_observed_readonly_union_19ed8' and s['binding']==1 and s['value']==0 and s['size']==432 for s in overlap[0]['OBJECT_symbols']),'true old OBJECT432 provider')
   storage.append({'target':target,'observed_window_bytes':n,'existing_storage':overlap})
  modes.append({'mode':mode,'object':pin(op),'witness':pin(wp),'allocation_sections':641,'RELA':8107,'UND':30,'references':refs,'storage':storage})
 need(modes[0]['object']['sha256']==modes[1]['object']['sha256'],'C/CPP same actual object')
 offsets={16*row+col for row in range(256) for col in range(16)}
 need(offsets==set(range(4096)),'conservative first-read finite domain')
 neg=[]
 for mutated,label in [(AD[:-1],'truncated13B payload'),(bytes([255])+AD[1:],'overrunning first TLV'),(AD+b'\0','padding included as record')]:
  try:parse_ad(mutated)
  except AssertionError:neg.append({'case':label,'rejected':True})
  else:raise AssertionError('invalid AD extent accepted')
 for pc,label in [(0x8dbc,'first caller13'),(0x8ef0,'second caller13'),(0xcf44,'low nibble mask'),(0xcf7c,'masked register versus address row')]:
  changed=bytearray(raw);changed[pc-0x8000]^=4
  try:critical_check(changed)
  except AssertionError:neg.append({'case':label,'PC':pc,'rejected':True})
  else:raise AssertionError('critical raw mutation accepted')
 ledger=[
 {'target':0x19de0,'status':'open','observed_bytes':12,'raw_hex':raw[0x19de0-0x8000:0x19dec-0x8000].hex(),'raw_words':[0x8b90,0,0x85c8],
  'reason':'Only pointer passed in a2, a1=0. No original local record dereference or size12 guard. Candidate role-callback struct is not target ABI.'},
 {'target':0x19dec,'status':'finite original payload identity proposal','proposed_bytes':13,'raw_hex':AD.hex(),'sha256':sha(AD),'AD_like_length_prefixed_records':tlv,
  'argument_evidence':{'a0':0x306,'a1':13,'a2':0x19dec,'two_original_calls':True},
  'proposal':{'canonical':'__tsl9v4160_address_19dec','section':'.rodata.tsl9v4160.original_ad_payload_19dec','type':1,'binding':1,'size':13,'offset':0,'alignment':1,'flags':2,'originalVA':0x19dec,'new_real_storage':True,'ABS':False},
  'scope':'Reconstructed exact self-delimiting payload13, not original whole C object, actual ROM read bound, BLE effect, pointer lifetime or ABI.'},
 {'target':0x19dfc,'status':'open','observed_bytes':12,'raw_hex':raw[0x19dfc-0x8000:0x19e08-0x8000].hex(),'raw_words':[0,0x888c,0],
  'reason':'a0=GP,a1=4,a2=16,a3=record. Neither4 nor16 proves callback record12. Independent19E08 table does not expand canonical.'},
 {'target':0x1a078,'status':'open','local_read_PC':0xcf5a,'width':1,'offsets_inclusive':[0,4095],
  'formula':'16*fresh_U8_a4 + ((fresh_packet4+1)&15)','required_bytes':4096,'source_available_bytes':len(raw)-(0x1a078-0x8000),'missing_bytes':1144,
  'existing_union_offset':416,'existing_union_remaining_bytes':16,'reason':'CF7C AND7 produces a3, not address row a4. No writer/ABI invariant narrows first row. Existing16B cannot close4096B domain.'},
 {'target':0x1a0d8,'status':'open','observed_first3_hex':raw[0x1a0d8-0x8000:0x1a0db-0x8000].hex(),'observed_first4_hex':raw[0x1a0d8-0x8000:0x1a0dc-0x8000].hex(),
  'argument_evidence':{'a0':'entry saved input+3','a1':0x1a0d8,'a2':3,'nominal_slot':0x4004c},
  'reason':'No local dereference or independently self-delimiting3B format. a2=3 alone is not proof of length; NUL at+3 is not proof of a C string/header. Neighbor1A0DC96B independently indexed relative table does not include base.'}]
 return {'schema':'original-five-data-consumer-frontier-v1','passed':True,'blocking_findings':[],
  'receipt':pin(RP),'source':pin(FW),'ELF_reader':pin(EP),'prior_source_bound_evidence':deps,'modes':modes,'ledger':ledger,
  'critical_raw_fields':[{'PC':p,'raw_hex':h} for p,h in CRITICAL.items()],
  'negative_fixtures':neg,'recommended_new_canonical_data_providers':[0x19dec],'unclosed_targets':[0x19de0,0x19dfc,0x1a078,0x1a0d8],
  'new_stage_conditions':['Only if admitted as data-identity closure: exact new13B real GLOBAL OBJECT offset0/flags2/align1, no ABS or old storage alias.',
  'Current641/8107/30 is unchanged by this review; a separate admitted stage must preserve all oldbytes and RELA, add only13B, and remove only19DEC from UND.',
  'Do not include the3 trailing padding bytes or extend12B callback records based on candidate header.','Retain ROM/ABI, alias/lifetime and missing1144B obligations.'],
  'limits':['TLV parsing is observable byte-format evidence, not a claim that original ROM implements BLE AD semantics.',
  '13 argument is not independently proven maximum ROM read length; exact self-delimiting payload is separate data-identity evidence.',
  'Known actual canonical HI/ownLOW references are exhaustive only within current8107RELAs; no global arbitrary alias or dynamic-entry closure.',
  'Nominal slots using saved registers retain prior opaque-call register-preservation assumptions.',
  'No native provider, ABI signature, target execution, network, device behavior or OTA readiness is supplied.'],
  'target_executed':False,'emulation':False,'network':False,'hardware':False,'native_modified':False,'D_modified':False,'BIN_generated':False,'OTA_ready':False}
if __name__=='__main__':
 report=run()
 if '--check' in sys.argv:
  need(j(HERE/'review.json')==report,'readonly report replay')
  seal=j(HERE/'final-audit.json');need(seal['passed'] and seal['sealed'],'seal flags')
  for row in seal['members']:
   p=HERE/row['path'];need((p.stat().st_size,sha(p.read_bytes()))==(row['bytes'],row['sha256']),'sealed member')
  need(seal['review_sha256']==sha((HERE/'review.json').read_bytes()),'review hash')
  print(json.dumps({'passed':True,'readonly_byteexact_replay':True,'members':len(seal['members'])}))
 else:
  (HERE/'review.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
  print(json.dumps({'passed':True,'proposed_finite_payloads':1,'open':4,'current_UND':30}))
