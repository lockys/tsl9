"""Independent bounded review of tail-data; static artifacts only."""
import hashlib,importlib.util,json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
W=HERE.parents[2]
TAIL=HERE.parent/'tail-data'
RP=W/'experiments/tsl9-v4160-startup/build/version-literal-extension-e18f9d93ea074c468930b7192aeeb65d/verification.json'
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
EP=W/'apk-analysis/tsl9-v4160-conditional-runtime-2026-10-21/integration-review/elf_review.py'
def sha(b):return hashlib.sha256(b).hexdigest()
def j(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def pin(p):return {'path':p.relative_to(W).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}
def need(v,m):
 if not v:raise AssertionError(m)
def sx(n,b):return n-(1<<b) if n&(1<<(b-1)) else n
CHECKS={0x1316e:'b7040400',0x13188:'8297',0x131a0:'93874105',0x131a4:'8843',0x131a6:'fc44',
 0x131a8:'1146',0x131b2:'3105',0x131b4:'8297',0x17832:'83c72117',0x17836:'13962700',
 0x17842:'b296',0x17844:'9442',0x17856:'8507',0x17858:'1d47',0x1785a:'b3e7e702',
 0x17868:'2389f116',0xa146:'83c7010b',0xa14a:'13971700',0xa156:'ba97',0xa158:'83d70700'}
def critical(raw):
 for pc,h in CHECKS.items():need(raw[pc-0x8000:pc-0x8000+len(bytes.fromhex(h))].hex()==h,'critical original operand '+hex(pc))
def derive():
 raw=FW.read_bytes();r=j(RP);parent=j(TAIL/'review.json')
 need(sha(raw)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667','source identity')
 need(sha(RP.read_bytes())=='c90df8154b0b7bb514693128ac1a1968de54382c7cff40b675feddd5422780bf','current receipt identity')
 need(sha(EP.read_bytes())=='a839df729fc5ee2eed347a85ae9acf4ddf6ca9c01431d3ce0e3a614e4d54e21e','independent parser identity')
 critical(raw)
 need(parent['passed'] and parent['proposed_literal']['raw_hex']=='3132333400' and parent['proposed_literal']['bytes']==5 and parent['proposed_literal']['caller_requested_a2']==4,'parent literal5/count4')
 need(raw[0x1a69c-0x8000:0x1a6a1-0x8000]==b'1234\0','original literal identity')
 need(parent['proposed_literal']['original_C_object_extent_proved'] is False and parent['proposed_literal']['callee_read_extent_proved'] is False,'parent scope boundaries')
 # Independently derive source-index byte unions; the later REM cannot precede LW.
 domains=[]
 for base,step,width,pc in [(0x1aae8,4,4,0x17844),(0x1ab48,2,2,0xa158)]:
  offsets={i*step+k for i in range(256) for k in range(width)}
  need(offsets==set(range(256*step)),'first freshU8 full byte footprint')
  available=0x1ac00-base;missing=256*step-available
  domains.append({'base':base,'read_PC':pc,'index_inclusive':[0,255],'stride':step,'read_bytes':width,
                  'required_bytes':len(offsets),'source_available':available,'missing_source_bytes':missing,'provider_justified':False})
 need([x['missing_source_bytes'] for x in domains]==[744,328],'missing byte counts')
 for actual,old in zip(domains,parent['open_tables']):
  need((actual['base'],actual['read_bytes'],actual['missing_source_bytes'])==(old['base'],old['read_bytes'],old['missing_source_bytes']),'parent table domain agreement')
 spec=importlib.util.spec_from_file_location('independent_elf',EP);em=importlib.util.module_from_spec(spec);spec.loader.exec_module(em)
 modes=[]
 for mode in ['c','cpp']:
  mr=r['modes'][mode];op=Path(mr['integrated_object']);wp=op.parent/'ADDRESS-WITNESS-ONLY.elf'
  need(sha(op.read_bytes())==mr['integrated_sha256'] and sha(wp.read_bytes())==mr['numeric_witness_sha256'],'actual artifacts hash')
  e=em.ELF32(op);w=em.ELF32(wp)
  need(len([s for s in e.sections if s['flags']&2 and s['size']])==641 and len(e.relocations)==8107 and len(e.und())==30,'actual baseline641/8107/30')
  refs=[]
  for target,pc,reg in [(0x1a69c,0x131aa,11),(0x1aae8,0x1783a,13),(0x1ab48,0xa14e,15)]:
   name='__tsl9v4160_address_'+format(target,'x');sym=e.symbol(name)
   need((sym['index'],sym['binding'],sym['type'],sym['size'])==(0,1,0,0),'actual canonical UND')
   rel=[x for x in e.relocations if x['symbol']['name']==name]
   need(len(rel)==1 and rel[0]['type']==23 and rel[0]['addend']==0,'unique actual HI')
   hi=rel[0];sec=e.bysection[hi['section']];a=r['allocations'][hi['section']]
   need(a['originalVA']+hi['offset']==pc,'HI original PC')
   low=[x for x in e.relocations if x['section']==hi['section'] and x['type'] in(24,25) and x['symbol']['index']==sec['index'] and x['symbol']['value']==hi['offset']]
   need(len(low)==1 and low[0]['type']==24 and low[0]['offset']==hi['offset']+4 and low[0]['addend']==0,'unique own LOW_I')
   hb=raw[pc-0x8000:pc-0x8000+4];lb=raw[pc-0x8000+4:pc-0x8000+8]
   h=int.from_bytes(hb,'little');l=int.from_bytes(lb,'little')
   need((h&127,(h>>7)&31,l&0x707f,(l>>7)&31,(l>>15)&31)==(0x17,reg,0x13,reg,reg),'raw pair opcodes/registers')
   need((pc+sx(h&0xfffff000,32)+sx(l>>20,12))&0xffffffff==target,'raw target arithmetic')
   need(w.bysection[hi['section']]['data'][hi['offset']:hi['offset']+8]==hb+lb,'actual witness pair source bytes')
   refs.append({'target':target,'HI_PC':pc,'LOW_PC':pc+4,'HI':hi,'own_LOW':low[0]})
  need(not any(a['originalVA']<0x1a6a1 and a['originalVA']+a['bytes']>0x1a69c for a in r['allocations'].values()),'no old literal overlap')
  for pc,h in CHECKS.items():
   length=len(bytes.fromhex(h));owners=[(n,a) for n,a in r['allocations'].items() if a['kind']=='code' and a['originalVA']<=pc and pc+length<=a['originalVA']+a['bytes']]
   need(len(owners)==1,'one critical code owner');n,a=owners[0];off=pc-a['originalVA']
   need(w.bysection[n]['data'][off:off+length].hex()==h,'current witness critical bytes')
  modes.append({'mode':mode,'object':pin(op),'witness':pin(wp),'allocation_sections':641,'RELA':8107,'UND':30,'unique_references':refs,'literal_overlap':[]})
 need(modes[0]['object']['sha256']==modes[1]['object']['sha256'],'C/CPP actual objects equal')
 neg=[]
 for pc in [0x131a8,0x131b4,0x17832,0x17836,0x1785a,0xa146,0xa14a]:
  b=bytearray(raw);b[pc-0x8000]^=4
  try:critical(b)
  except AssertionError:neg.append({'PC':pc,'rejected':True})
  else:raise AssertionError('critical mutation accepted')
 # This inspected parent's --check path only reads/disassembles; never --write.
 proc=subprocess.run([sys.executable,'-B',str(TAIL/'check-tail.py'),'--check'],capture_output=True,timeout=60)
 need(proc.returncode==0,'parent readonly proof replay')
 replay=json.loads(proc.stdout.decode('utf-8-sig'))
 need(replay['passed'] and replay['mode']=='check' and replay['literal_bytes']==5 and replay['open_tables']==2,'parent replay result')
 return {'schema':'independent-tail-literal-domain-review-v1','passed':True,'blocking_findings':[],
  'reviewed_parent_files':{n:pin(TAIL/n) for n in ['check-tail.py','review.json']},'parent_readonly_replay':replay,
  'receipt':pin(RP),'source':pin(FW),'ELF_reader':pin(EP),'modes':modes,'first_read_domains':domains,
  'literal':{'canonical':'__tsl9v4160_address_1a69c','originalVA':0x1a69c,'bytes':5,'raw_hex':'3132333400',
   'source_sha256':sha(b'1234\0'),'caller_a2':4,'NUL_excluded_from_requested_count':True,'proposal_accepted_for_data_storage_identity_only':True,
   'required_future_type':'GLOBAL STT_OBJECT size5 offset0 in new real RO PROGBITS flags2 align1, nonABS',
   'original_C_object_extent_proved':False,'ROM_read_extent_proved':False,'purpose_proved':False},
  'nominal_slot_qualification':{'slot':0x4004c,'base_setup_PC':0x1316e,'prior_opaque_call_PC':0x13188,'slot_load_PC':0x131a6,
   'requires_s1_preserved_by_prior_opaque_call':True,'unconditional_actual_slot_or_original_ABI_proved':False},
  'critical_original_and_witness_checks':[{'PC':pc,'raw_hex':h} for pc,h in CHECKS.items()],
  'independent_raw_snapshot_negative_fixtures':neg,
  'limits':['Literal5 is an explicit reconstructed byte-array, not original source type, callee maximal domain, purpose or provider ABI.',
   'The observed post-LW REM7/store occurs later and cannot constrain the first fresh index.',
   'Reset/global writer/lifetime/alias invariants are not supplied; neither missing tail may be filled or indexed via invented guards.',
   'This is a bounded source/actual-artifact review; no current native contract was changed or stage rebuilt.'],
  'target_executed':False,'emulation':False,'network':False,'hardware':False,'native_modified':False,'D_modified':False,'BIN_generated':False,'OTA_ready':False}
if __name__=='__main__':
 report=derive()
 if '--check' in sys.argv:
  need(j(HERE/'review.json')==report,'readonly review replay')
  seal=j(HERE/'final-audit.json');need(seal['passed'] and seal['sealed'],'seal flags')
  for row in seal['members']:
   p=HERE/row['path'];need((p.stat().st_size,sha(p.read_bytes()))==(row['bytes'],row['sha256']),'sealed member bytes')
  need(seal['review_sha256']==sha((HERE/'review.json').read_bytes()),'review hash')
  print(json.dumps({'passed':True,'readonly_byteexact_replay':True,'members':len(seal['members'])}))
 else:
  (HERE/'review.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
  print(json.dumps({'passed':True,'blocking_findings':[],'literal5':True,'open_missing':[744,328]}))
