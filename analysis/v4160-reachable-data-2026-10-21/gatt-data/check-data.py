"""Original registration-window evidence; no provider, build, or target execution."""
import hashlib,importlib.util,json,struct,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
W=HERE.parents[2]
RP=W/'experiments/tsl9-v4160-startup/build/finite-data-extension-190bd08439fa480cbb4400235344099e/verification.json'
RS='19d64ea10cafb390d859689c234a87d02fc8efb58ea27664f52ef7a7ffec2b45'
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
FS='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
EP=W/'apk-analysis/tsl9-v4160-conditional-runtime-2026-10-21/integration-review/elf_review.py'
ES='a839df729fc5ee2eed347a85ae9acf4ddf6ca9c01431d3ce0e3a614e4d54e21e'
IMAGE=W/'apk-analysis/tsl9-ota-image-contract-2026-10-21/native-image-review/report.json'
IS='aa2355be765efc8a63b2b9a36c417d7846838507fd01220fcf1b3a55b9e0e94f'
CONTEXT=[
 'apk-analysis/tsl9-v4160-residual-image-2026-10-21/registration-contract/contract.json',
 'apk-analysis/tsl9-v4160-data-frontier-2026-10-21/ble-local-data/review.json',
 'apk-analysis/tsl9-v4160-literal-contract-2026-10-21/callback-frontier/review.json']
TARGETS=[(0x8b90,'__tsl9v4160_residual_code_8b90'),(0x85c8,'__tsl9v4160_residual_code_85c8'),(0x888c,'__tsl9v4160_gatt_code_888c')]
CRITICAL={0x8872:'b7070400',0x8876:'83a7471a',0x887a:'17160100',0x887e:'13066656',0x8882:'8145',0x8884:'8297',
 0x8fb8:'83270413',0x8fbc:'97160100',0x8fc0:'938606e4',0x8fc4:'4146',0x8fc6:'9145',0x8fc8:'13850100',0x8fcc:'8297'}
def sha(b):return hashlib.sha256(b).hexdigest()
def j(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def pin(p):return {'path':p.relative_to(W).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}
def need(v,m):
 if not v:raise AssertionError(m)
def sx(n,b):return n-(1<<b) if n&(1<<(b-1)) else n
def critical(raw):
 for pc,h in CRITICAL.items():need(raw[pc-0x8000:pc-0x8000+len(bytes.fromhex(h))].hex()==h,'original caller '+hex(pc))
def phdrs(e):
 h=struct.unpack_from('<16sHHIIIIIHHHHHH',e.raw);off,stride,count=h[5],h[9],h[10]
 need(stride==32,'ELF32 program header width')
 return [dict(zip(['type','offset','vaddr','paddr','filesz','memsz','flags','align'],struct.unpack_from('<8I',e.raw,off+i*stride))) for i in range(count)]
def loadbytes(e,va,n):
 data=[]
 for at in range(va,va+n):
  rows=[x for x in phdrs(e) if x['type']==1 and x['vaddr']<=at<x['vaddr']+x['filesz']]
  need(len(rows)==1 and rows[0]['vaddr']==rows[0]['paddr'],'one file-backed originalVA numeric LOAD')
  p=rows[0];data.append(e.raw[p['offset']+at-p['vaddr']])
 return bytes(data)
def derive():
 need(sha(FW.read_bytes())==FS and sha(RP.read_bytes())==RS and sha(EP.read_bytes())==ES and sha(IMAGE.read_bytes())==IS,'fixed source/actual receipt/reader/image evidence')
 raw=FW.read_bytes();r=j(RP);image=j(IMAGE);critical(raw)
 reset=j(W/CONTEXT[0])['reset_snapshot']
 need((reset['source'],reset['destination'],reset['bytes'])==(0x1ab60,0x20004000,128),'pinned prior reset-copy scope')
 need(sha(raw[0x1ab60-0x8000:0x1abe0-0x8000])==reset['sha256'],'original initializer bytes agree with prior reset evidence')
 need(r['passed'] and len(r['allocations'])==651,'actual current651 source map')
 need(image['receipt_sha256']==RS and image['unrepresented_gap_count']==31 and image['unrepresented_gap_bytes']==2074,'same native image baseline')
 spec=importlib.util.spec_from_file_location('independent_elf',EP);em=importlib.util.module_from_spec(spec);spec.loader.exec_module(em)
 windows=[(0x19de0,bytes.fromhex('908b000000000000c8850000')),(0x19dfc,bytes.fromhex('000000008c88000000000000'))]
 for va,b in windows:need(raw[va-0x8000:va-0x8000+12]==b,'original selected12B window')
 need(raw[0x19df9-0x8000:0x19dfc-0x8000]==b'\0'*3,'three intervening source zero bytes')
 modes=[]
 for mode in ['c','cpp']:
  mr=r['modes'][mode];op=Path(mr['integrated_object']);wp=op.parent/'ADDRESS-WITNESS-ONLY.elf'
  need(sha(op.read_bytes())==mr['integrated_sha256'] and sha(wp.read_bytes())==mr['numeric_witness_sha256'],'actual object/witness identities')
  e=em.ELF32(op);w=em.ELF32(wp)
  need(len([s for s in e.sections if s['flags']&2 and s['size']])==651 and len(e.relocations)==8107 and len(e.und())==23,'actual651/8107/23')
  refs=[]
  for va,pc,rd in [(0x19de0,0x887a,12),(0x19dfc,0x8fbc,13)]:
   name='__tsl9v4160_address_'+format(va,'x');sym=e.symbol(name)
   need((sym['index'],sym['binding'],sym['type'],sym['size'],sym['value'])==(0,1,0,0,0),'canonical remains actual UND')
   hits=[x for x in e.relocations if x['symbol']['name']==name];need(len(hits)==1 and hits[0]['type']==23 and hits[0]['addend']==0,'unique canonical HI')
   hi=hits[0];sec=e.bysection[hi['section']];a=r['allocations'][hi['section']]
   need(a['originalVA']+hi['offset']==pc,'original HI PC')
   lows=[x for x in e.relocations if x['section']==hi['section'] and x['type'] in(24,25) and x['symbol']['index']==sec['index'] and x['symbol']['value']==hi['offset']]
   need(len(lows)==1 and lows[0]['type']==24 and lows[0]['offset']==hi['offset']+4 and lows[0]['addend']==0,'own LOW_I')
   h=int.from_bytes(raw[pc-0x8000:pc-0x8000+4],'little');l=int.from_bytes(raw[pc-0x8000+4:pc-0x8000+8],'little')
   need((h&127,(h>>7)&31,l&0x707f,(l>>7)&31,(l>>15)&31)==(0x17,rd,0x13,rd,rd),'raw pair register role')
   need((pc+sx(h&0xfffff000,32)+sx(l>>20,12))&0xffffffff==va,'raw materialized address')
   refs.append({'canonical':name,'target':va,'HI_PC':pc,'LOW_PC':pc+4,'HI':hi,'own_LOW':lows[0]})
  for pc,h in CRITICAL.items():
   n=len(bytes.fromhex(h));owners=[(name,a) for name,a in r['allocations'].items() if a['kind']=='code' and a['originalVA']<=pc and pc+n<=a['originalVA']+a['bytes']]
   need(len(owners)==1,'unique original instruction storage');name,a=owners[0];off=pc-a['originalVA']
   need(w.bysection[name]['data'][off:off+n].hex()==h,'actual witness original caller instruction')
  init=r['allocations']['.rodata.tsl9v4160.initializer']
  need(init['originalVA']==0x1ab60 and init['bytes']==128 and w.bysection['.rodata.tsl9v4160.initializer']['data']==raw[0x1ab60-0x8000:0x1abe0-0x8000],'actual source initializer is separate from registration windows')
  entries=[]
  for va,name in TARGETS:
   sym=e.symbol(name);need(sym['binding']==1 and sym['type']==0 and sym['size']==0 and 0<sym['index']<0xff00,'actual private code address identity, not ABS or typed ABI')
   sec=e.sections[sym['index']];a=r['allocations'][sec['name']]
   need(sec['flags']==6 and sec['type']==1 and a['originalVA']+sym['value']==va,'actual source-backed code target')
   need(w.bysection[sec['name']]['data']==raw[a['originalVA']-0x8000:a['originalVA']-0x8000+a['bytes']],'target entire captured body original source bytes')
   entries.append({'VA':va,'symbol':sym,'section':sec['name'],'allocation':a,'raw_body_sha256':sha(w.bysection[sec['name']]['data'])})
  snapshots=[]
  for va,n in [(0x19de0,12),(0x19df9,15)]:
   overlap=[name for name,a in r['allocations'].items() if a['originalVA']<va+n and a['originalVA']+a['bytes']>va]
   need(overlap==[],'gap not secretly covered by admitted storage')
   old=raw[va-0x8000:va-0x8000+n];loaded=loadbytes(w,va,n)
   need(loaded==b'\0'*n,'actual witness gap consists of loader zeros')
   snapshots.append({'start':va,'end_exclusive':va+n,'bytes':n,'source_hex':old.hex(),'source_sha256':sha(old),'current_LOAD_hex':loaded.hex(),
                     'mismatch_bytes':sum(a!=b for a,b in zip(old,loaded)),'admitted_sections':overlap})
  modes.append({'mode':mode,'object':pin(op),'witness':pin(wp),'allocation_sections':651,'RELA':8107,'UND':23,
                'canonical_references':refs,'private_code_identities':entries,'gap_snapshots':snapshots})
 need(modes[0]['object']['sha256']==modes[1]['object']['sha256'],'C/CPP current object equality')
 proposals=[]
 for va,b in windows:
  words=list(struct.unpack('<3I',b));fields=[]
  for i,value in enumerate(words):
   label=next((name for target,name in TARGETS if target==value),None) if value else None
   fields.append({'offset':i*4,'source_word':value,'symbolic_R32_target_if_admitted':label,'addend':0,'observed_runtime_dereference_proved':False})
  proposals.append({'start':va,'end_exclusive':va+12,'selected_observed_bytes':12,'raw_hex':b.hex(),'sha256':sha(b),
   'private_OBJECT_only':True,'field_words':fields,'original_record_extent_proved':False,'resident_read_domain_proved':False,
   'canonical_definition_or_alias_permitted':False,'integration_recommended_this_round':False,
   'possible_future_representation':'New private GLOBAL OBJECT12, real RO flags2 align4; three pointer-sized address slots only after RV32 size/layout checks. Nonzero values require exact R_RISCV_32 to existing private code labels; no callable prototypes or raw-address ABS substitutions.'})
 neg=[]
 for pc in [0x887a,0x887e,0x8882,0x8fbc,0x8fc4,0x8fcc]:
  changed=bytearray(raw);changed[pc-0x8000]^=4
  try:critical(changed)
  except AssertionError:neg.append({'PC':pc,'rejected':True})
  else:raise AssertionError('changed original caller accepted')
 absolute={hex(va):[0x8000+i for i in range(0,len(raw)-3,4) if raw[i:i+4]==va.to_bytes(4,'little')] for va in [0x8b90,0x85c8,0x888c,0x19de0,0x19dfc]}
 return {'schema':'original-GATT-registration-gap-data-assessment-v1','passed':True,'blocking_findings':[],
  'receipt':pin(RP),'source':pin(FW),'ELF_reader':pin(EP),'native_image_evidence':pin(IMAGE),'prior_sealed_context':[pin(W/p) for p in CONTEXT],
  'modes':modes,'candidate_private_windows':proposals,
  'source_consumers':[
   {'target':0x19de0,'HI_PC':0x887a,'materialized_register':'a2','other_args':{'a0':'original role-event entry value','a1':0},'call_PC':0x8884,'nominal_slot':0x401a4,'record_bytes_locally_dereferenced':False},
   {'target':0x19dfc,'HI_PC':0x8fbc,'materialized_register':'a3','other_args':{'a0':'GP','a1':4,'a2':16},'call_PC':0x8fcc,'nominal_slot':0x40130,'slot_base_preservation_assumption':True,'record_bytes_locally_dereferenced':False}],
  'word19E00':{'raw_hex':'8c880000','numeric_VA':0x888c,'matches_existing_section_entry':True,'runtime_dereference_or_callback_ABI_proved':False,
               'current_witness_word':0,'not_semantically_equivalent_loader_zero':True},
  'three_bytes19DF9_to19DFC':{'raw_hex':'000000','included_in_candidate_windows':False,'known_local_reader_proved':False,'semantic_padding_or_inertness_proved':False},
  'initialization_and_alias':{'original_literal_addresses_are_direct_flash_numeric_addresses':True,
   'known_reset_copy_source':[0x1ab60,0x1abe0],'known_reset_RAM_destination':[0x20004000,0x20004080],
   'two_record_windows_intersect_known_reset_initializer':False,
   'reset_or_all_runtime_writers_excluded':False,'resident_retention_copy_mutation_alias_or_IRQ_lifetime_proved':False,
   'scope':'Only local materialization-to-call register flow is inspected. No global flash immutability, physical alias or RAM-snapshot substitution.'},
  'bounded_word_occurrence_scan':{'alignment':4,'source_bytes':76800,'occurrences':absolute,'all_alias_references_closed':False},
  'negative_raw_snapshot_fixtures':neg,
  'decision':'Do not integrate these windows this round. Private symbolic-address record views are technically plausible storage preservation, but original record extent/local resident read domain remains unproved. Keep both canonicals and all23 UND unchanged.',
  'future_admission_requirements':['Independent explicit acceptance of conditional observed windows, not a claim of complete callback record implementation.',
   'Actual two OBJECT12 RO sections with exact original VA/bytes/flags and no overlap; exclude19DF9..19DFC.',
   'Exact three nonzero R32 address expressions to current real private code labels; reject ABS, wrong/interior targets, changed zeros and extra/omitted relocations.',
   'Canonical19DE0/19DFC remain true UND with original HI/ownLOW; no dummy references or aliases for count reduction.',
   'Preserve every old section/symbol/relocation; no original callable ABI or physical readiness claim.'],
  'limits':['The12B windows are conditional source snapshots, not a minimal or maximum original C object/read extent deduced from Runtime dereferences.',
   'Candidate SDK callback layouts support only a hypothesis; no provider ABI is inferred from header or same numeric VA.',
   'Three private labels identify captured original instruction entries, not proof that resident invokes them with correct arguments/returns/context.',
   'No object, native C module, relocation stage, linker output or BIN was produced to demonstrate the possible future design.'],
  'native_modified':False,'D_modified':False,'target_executed':False,'emulation':False,'network':False,'hardware':False,'provider_generated':False,'BIN_generated':False,'OTA_ready':False}
if __name__=='__main__':
 report=derive()
 if '--check' in sys.argv:
  need(j(HERE/'report.json')==report,'readonly assessment replay')
  seal=j(HERE/'final-audit.json');need(seal['passed'] and seal['sealed'],'seal flags')
  for row in seal['members']:
   p=HERE/row['path'];need((p.stat().st_size,sha(p.read_bytes()))==(row['bytes'],row['sha256']),'sealed member bytes')
  need(seal['review_sha256']==sha((HERE/'report.json').read_bytes()),'report hash')
  print(json.dumps({'passed':True,'readonly_byteexact_replay':True,'members':len(seal['members'])}))
 else:
  (HERE/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
  print(json.dumps({'passed':True,'current_UND':23,'conditional_windows':2,'new_provider_recommended':False}))
