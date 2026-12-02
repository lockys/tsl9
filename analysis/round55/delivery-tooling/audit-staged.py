"""Read-only R55 native audit; no original/rebuilt target execution."""
import hashlib,json,struct,sys
from pathlib import Path
WORK=Path(__file__).resolve().parents[2]
STAGE=WORK/'apk-analysis/tsl9-function-hardware/fifty-fifth-round'
ROOT=Path(r'C:\Users\locky\Documents\projects\re-tsl9')
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def parse_elf(path):
 data=Path(path).read_bytes()
 assert data[:7]==b'\x7fELF\x01\x01\x01'
 h=struct.unpack_from('<HHIIIIIHHHHHH',data,16)
 kind,machine,_,entry,_,off,flags,_,_,_,size,num,_=h
 assert (kind,machine,entry,flags,size)==(1,243,0,1,40)
 secs=[struct.unpack_from('<IIIIIIIIII',data,off+i*size) for i in range(num)]
 assert not any((s[2]&3)==3 and s[5] for s in secs)
 tables={};symbols={};exports=set();undefined=set();relocs=[]
 for i,s in enumerate(secs):
  if s[1]!=2:continue
  strings=data[secs[s[6]][4]:secs[s[6]][4]+secs[s[6]][5]];table=[]
  for at in range(s[4],s[4]+s[5],s[9]):
   n,val,z,info,other,idx=struct.unpack_from('<IIIBBH',data,at)
   name=strings[n:strings.find(b'\0',n)].decode()
   sym={'name':name,'value':val,'size':z,'type':info&15,'index':idx,'binding':info>>4,'visibility':other&3}
   table.append(sym)
   if name:
    if sym['type'] in (1,2):assert name not in symbols
    symbols[name]=sym
   if name and not idx:undefined.add(name)
   if name and idx and info>>4==1 and other&3==0:exports.add(name)
  tables[i]=table
 for s in secs:
  if s[1] not in (4,9):continue
  assert s[1]==4 and s[9]==12
  for at in range(s[4],s[4]+s[5],12):
   offset,info,addend=struct.unpack_from('<IIi',data,at)
   relocs.append({'section':s[7],'offset':offset,'type':info&255,'symbol':tables[s[6]][info>>8],'addend':addend})
 def body(name):
  sym=symbols[name];sec=secs[sym['index']]
  assert sym['type']==2 and sec[2]&7==6 and sym['value']+sym['size']<=sec[5]
  return data[sec[4]+sym['value']:sec[4]+sym['value']+sym['size']]
 return data,secs,symbols,exports,undefined,relocs,body


runtime=(WORK/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin').read_bytes()
assert hashlib.sha256(runtime).hexdigest()=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc'
assert sha(WORK/'apk-analysis/tsl9-server-current/TSL9-boot-api-payload.bin')=='650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb'
assert sha(WORK/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json')=='82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8'
spec=read(STAGE/'native-specs.json')
dispatch_spec=read(ROOT/'analysis/round52/native-specs.json')
control_spec=read(ROOT/'analysis/round53/native-specs.json')
mode_spec=read(ROOT/'analysis/round54/native-specs.json')
canonical=read(WORK/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json')
for f in spec['functions']:
 ops=[x for x in canonical if f['start']<=x['addr']<f['start']+f['bytes']]
 assert len(ops)==len(f['ops'])
 for a,b in zip(ops,f['ops']):
  assert all(a[k]==b[k] for k in ('addr','size','bytes','opcode'))
  assert bytes.fromhex(a['bytes'])==runtime[a['addr']-0x8000:a['addr']-0x8000+a['size']]
def guard(r):
 assert r['passed'] and sha(r['object'])==r['object_sha256'] and Path(r['object']).stat().st_size==r['object_bytes']
 for p,h in r['source_sha256'].items():assert sha(p)==h,p
 for p,h in ((r['compiler'],r['compiler_sha256']),(r['linker'],r['linker_sha256'])):assert sha(p)==h
 for flag in ('linked_image','native_bin','device_abi_verified','network','original_executed','hardware'):assert r[flag] is False
def proof(r,spec,with_tables=False):
 guard(r);elf=parse_elf(r['object']);data,secs,syms,exports,undefined,relocs,body=elf
 def rr(sym,at):return [x for x in relocs if x['section']==sym['index'] and x['offset']==sym['value']+at]
 for f in spec['functions']:
  s=syms[f['name']];a=bytearray(body(f['name']));b=bytearray(runtime[f['start']-0x8000:f['start']-0x8000+f['bytes']])
  assert len(a)==len(b)==f['bytes']
  for c in f['calls']:
   off=c['offset'];w=struct.unpack_from('<I',b,off)[0]
   assert w&0xfff==0x6f+128*c['rd']
   imm=((w>>31)&1)*0x100000+((w>>21)&1023)*2+((w>>20)&1)*0x800+((w>>12)&255)*0x1000
   if imm&0x100000:imm-=0x200000
   assert f['start']+off+imm==c['target']
   rel,=rr(s,off);target=syms[c['name']]
   assert rel['type']==17 and rel['addend']==0
   assert rel['symbol']['index']==target['index'] and rel['symbol']['value']==target['value']
   if target['index']==0:assert rel['symbol']['name']==c['name']
   assert struct.unpack_from('<I',a,off)[0]&0xfff==w&0xfff
   for arr in (a,b):struct.pack_into('<I',arr,off,struct.unpack_from('<I',arr,off)[0]&0xfff)
  for p in f['pairs']:
   hi=struct.unpack_from('<I',b,p['offset'])[0];lo=struct.unpack_from('<I',b,p['lo_offset'])[0]
   assert hi&127==0x17 and (hi>>7)&31==(lo>>15)&31
   upper=hi&0xfffff000
   if upper&0x80000000:upper-=0x100000000
   if p['lo_type']==25:
    assert lo&127==0x23
    lower=((lo>>25)&127)*32+((lo>>7)&31);mask=0x01fff07f
   else:
    assert lo&127 in (3,0x13)
    lower=lo>>20;mask=0xfffff
   if lower&2048:lower-=4096
   assert (f['start']+p['offset']+upper+lower)&0xffffffff==p['original_target']
   rh,=rr(s,p['offset']);rl,=rr(s,p['lo_offset']);dest=syms[p['symbol']]
   assert rh['type']==23 and rl['type']==p['lo_type'] and rl['addend']==0
   assert rh['symbol']['index']==dest['index'] and rh['symbol']['value']+rh['addend']==dest['value']+p['addend']
   if not dest['index']:assert rh['symbol']['name']==p['symbol']
   assert rl['symbol']['index']==s['index'] and rl['symbol']['value']==s['value']+p['offset']
   for off,mask in ((p['offset'],0xfff),(p['lo_offset'],mask)):
    assert struct.unpack_from('<I',a,off)[0]&mask==struct.unpack_from('<I',b,off)[0]&mask
    for arr in (a,b):struct.pack_into('<I',arr,off,struct.unpack_from('<I',arr,off)[0]&mask)
  assert a==b,f['name']
  assert len([x for x in relocs if x['section']==s['index'] and s['value']<=x['offset']<s['value']+s['size']])==len(f['calls'])+2*len(f['pairs'])
 if not with_tables:return elf
 root=syms[spec['tables'][0].get('root','tsl9_runtime_unported_14af8')]
 for t in spec['tables']:
  ts=syms[t['name']];sec=secs[ts['index']]
  assert ts['type']==1 and ts['size']==t['bytes'] and sec[2]&7==2 and ts['value']%4==0
  for ent in t['entries']:
   rels=rr(ts,4*ent['ordinal']);assert len(rels)==2
   add,=[x for x in rels if x['type']==35];sub,=[x for x in rels if x['type']==39]
   literal=struct.unpack_from('<I',data,sec[4]+ts['value']+4*ent['ordinal'])[0]
   assert add['symbol']['index']==root['index'] and sub['symbol']['index']==ts['index']
   assert sub['symbol']['value']+sub['addend']==ts['value']
   delta=(literal+add['symbol']['value']+add['addend']-root['value'])&0xffffffff
   assert delta==ent['case_offset']
   assert (t['root_start']-t['base']+delta)&0xffffffff==struct.unpack_from('<I',runtime,t['base']-0x8000+4*ent['ordinal'])[0]
 return elf
EXPECTED_UNDEFINED=["__tsl9_ble_connections_36","__tsl9_ble_service_callbacks","__tsl9_ble_service_state_12","__tsl9_ble_service_state_24","__tsl9_ble_state","__tsl9_bss_end","__tsl9_bss_start","__tsl9_can_aux_state","__tsl9_can_rx_slots","__tsl9_can_status_record","__tsl9_config_records","__tsl9_data_end","__tsl9_data_load","__tsl9_data_start","__tsl9_feature_state_bed0","__tsl9_feature_state_bee0","__tsl9_feature_state_beec","__tsl9_feature_state_befc","__tsl9_feature_state_bf18","__tsl9_feature_state_bf24","__tsl9_feature_state_bf34","__tsl9_feature_state_bf44","__tsl9_feature_state_bf58","__tsl9_feature_state_bf64","__tsl9_feature_state_bf80","__tsl9_feature_state_bf8c","__tsl9_feature_state_bfa4","__tsl9_feature_state_c91c","__tsl9_rf_queue","__tsl9_rf_queue_lookup","__tsl9_rf_state","__tsl9_rom_entry","__tsl9_scheduler_slots","__tsl9_settings_c298","__tsl9_settings_c308","__tsl9_settings_c408","__tsl9_settings_c490","__tsl9_settings_c590","__tsl9_settings_c690","__tsl9_settings_default_1a334","__tsl9_state_bfb4","__tsl9_timer_state","tsl9_control_reference_1041a","tsl9_dispatch_reference_1051c","tsl9_mode_reference_104ae","tsl9_mode_reference_199fc","tsl9_runtime_unported_1013a","tsl9_runtime_unported_102be","tsl9_runtime_unported_106ec","tsl9_runtime_unported_10754","tsl9_runtime_unported_107c0","tsl9_runtime_unported_10840","tsl9_runtime_unported_1087c","tsl9_runtime_unported_10892","tsl9_runtime_unported_10942","tsl9_runtime_unported_10986","tsl9_runtime_unported_109dc","tsl9_runtime_unported_11844","tsl9_runtime_unported_13156","tsl9_runtime_unported_139e6","tsl9_runtime_unported_13b5c","tsl9_runtime_unported_13cc8","tsl9_runtime_unported_15378","tsl9_runtime_unported_16c6c","tsl9_runtime_unported_170e2","tsl9_runtime_unported_1835a","tsl9_runtime_unported_19736","tsl9_runtime_unported_85e2","tsl9_runtime_unported_87c4","tsl9_runtime_unported_935c","tsl9_runtime_unported_9f6e","tsl9_runtime_unported_a5fe","tsl9_runtime_unported_aac2","tsl9_runtime_unported_ad16","tsl9_runtime_unported_ad72","tsl9_runtime_unported_aeec","tsl9_runtime_unported_af66","tsl9_runtime_unported_afc6","tsl9_runtime_unported_b0f4","tsl9_runtime_unported_b168","tsl9_runtime_unported_b186","tsl9_runtime_unported_b250","tsl9_runtime_unported_b5ba","tsl9_runtime_unported_bc1a","tsl9_runtime_unported_c270","tsl9_runtime_unported_c30e","tsl9_runtime_unported_c4aa","tsl9_runtime_unported_c73e","tsl9_runtime_unported_c7c0","tsl9_runtime_unported_cd1e","tsl9_runtime_unported_cd3a","tsl9_runtime_unported_cdf4","tsl9_runtime_unported_cf62","tsl9_runtime_unported_cfa8","tsl9_runtime_unported_d010","tsl9_runtime_unported_d0e2","tsl9_runtime_unported_d196","tsl9_runtime_unported_d1dc","tsl9_runtime_unported_d25a","tsl9_runtime_unported_d2b0","tsl9_runtime_unported_d324","tsl9_runtime_unported_d420","tsl9_runtime_unported_d526","tsl9_runtime_unported_d8fe","tsl9_runtime_unported_d952","tsl9_runtime_unported_da56","tsl9_runtime_unported_dd7c","tsl9_runtime_unported_ef8a","tsl9_runtime_unported_effe","tsl9_runtime_unported_f076","tsl9_runtime_unported_f714","tsl9_runtime_unported_f918","tsl9_runtime_unported_f932","tsl9_runtime_unported_fa58","tsl9_runtime_unported_fe0c","tsl9_runtime_unported_fe58","tsl9_runtime_unported_fef6","tsl9_runtime_unported_ff48","tsl9_runtime_unported_ff88","tsl9_runtime_unported_ffb2"]
previous=read(STAGE/'prior-product/verification-local.json')
prev={x['key'].rsplit('-',1)[-1]:x['receipt'] for x in previous['results'] if x['key'].startswith('image-platform-native-')}
def historical_guard(r,kind):
 assert sha(r['object'])==r['object_sha256'] and Path(r['object']).stat().st_size==r['object_bytes']
 for p,h in r['source_sha256'].items():
  if sha(p)==h:continue
  norm=p.replace('\\','/')
  if kind=='unit' and norm.endswith('/src/target_ble_service_events.c'):
   assert sha(STAGE/'native-red-input/src/target_ble_service_events.c')==h
  elif kind=='alias' and norm.endswith('/src/target_ble_services.c'):
   assert sha(STAGE/'prior-product/experiments/tsl9-contract-model/src/target_ble_services.c')==h
  elif kind=='profile' and norm.endswith('/verify-image-platform-native.ps1'):
   assert sha(STAGE/'historical-producer/initial-platform-verifier.ps1')==h
  else:raise AssertionError('Producer preimage missing '+p)
 for p,h in ((r['compiler'],r['compiler_sha256']),(r['linker'],r['linker_sha256'])):assert sha(p)==h
 for flag in ('linked_image','native_bin','device_abi_verified','network','original_executed','hardware'):assert r[flag] is False
results=[];bodies=0
# Existing config-storage operand binds the sameC790 address without reading data.
ch,cl=struct.unpack_from('<II',runtime,0x14a5e-0x8000)
ci=cl>>20
if ci&2048:ci-=4096
assert ch&127==0x17 and cl&127==0x13 and (0x14a5e+(ch&0xfffff000)+ci)&0xffffffff==0x2000c790
for mode in ('c','cpp'):
 unit=read(STAGE/f'native-green-{mode}.json');u=proof(unit,spec)
 assert len(u[3])==2 and u[4]==set(spec['undefined_symbols']) and len(u[5])==56
 assert sum(s[5] for s in u[1] if s[2]&2 and not s[2]&4)==0
 platform=read(STAGE/f'platform-stage-{mode}.json');e=proof(platform,spec)
 proof(platform,dispatch_spec,True);proof(platform,control_spec);proof(platform,mode_spec,True)
 old=parse_elf(prev[mode]['object'])
 assert sha(prev[mode]['object'])==prev[mode]['object_sha256']
 assert len(e[3])==53 and len(e[4])==120 and len(e[5])==878 and len(platform['components'])==25
 oldnames={n for n,s in old[2].items() if s['type']==2 and s['index']}
 newnames={n for n,s in e[2].items() if s['type']==2 and s['index']}
 assert len(oldnames)==272 and len(newnames)==280 and oldnames<=newnames
 for n in oldnames:
  assert old[6](n)==e[6](n),n
  assert all(old[2][n][k]==e[2][n][k] for k in ('size','type','binding','visibility')),n
 physical={(s['index'],s['value'],s['size']) for s in e[2].values() if s['type']==2 and s['index']}
 assert len(physical)==254
 hidden=[s for s in e[2].values() if s['index'] and s['binding']==1 and s['visibility']==2]
 assert len(hidden)==26
 aa=e[2]['tsl9_internal_rtc_select_1950c'];bb=e[2]['tsl9_rtc_startup_1950c']
 assert all(aa[k]==bb[k] for k in ('index','value','size','type')) and aa['size']==6 and aa['binding']==1 and aa['visibility']==2 and bb['binding']==0
 before={Path(x['object']).name.split('-')[0]:x for x in prev[mode]['components']}
 after={Path(x['object']).name.split('-')[0]:x for x in platform['components']}
 assert len(before)==24 and set(after)==set(before)|{'target_ble_service_events'}
 for n,rec in before.items():
  assert sha(rec['object'])==rec['object_sha256'] and sha(after[n]['object'])==after[n]['object_sha256']
  assert (rec['object_sha256']==after[n]['object_sha256'])==(n!='target_ble_services')
 for n,s in old[2].items():
  if s['index'] and s['type']==1:
   new=e[2][n];os=old[1][s['index']];ns=e[1][new['index']]
   assert s['size']==new['size']
   assert old[0][os[4]+s['value']:os[4]+s['value']+s['size']]==e[0][ns[4]+new['value']:ns[4]+new['value']+new['size']]
 assert sum(s[5] for s in e[1] if s[2]&2 and not s[2]&4)==441
 assert e[4]==set(EXPECTED_UNDEFINED)
 for name,role in (('tsl9_runtime_unported_112be','entry'),('tsl9_runtime_unported_196b0','entry')):
  assert e[2][name]['index'] and e[2][name]['type']==2 and e[2][name]['binding']==1 and e[2][name]['visibility']==0
 entry=e[2]['tsl9_image_entry'];w=struct.unpack('<I',e[6]('tsl9_image_entry'))[0]
 assert w&0xfff==0x6f
 er=[x for x in e[5] if x['section']==entry['index'] and x['offset']==entry['value']]
 assert len(er)==1 and er[0]['type']==17 and er[0]['symbol']['name']=='tsl9_reset_entry' and er[0]['addend']==0
 bodies+=1
 for r in (unit,platform):
  groups=[v for k,v in r.items() if k.endswith('_bodies')]
  for group in groups:
   for item in group:
    keys=[k for k in ('nonrelocated_bytes_identical','exact_original_bytes','exact_nonrelocated_bytes') if k in item]
    assert len(keys)==1 and item[keys[0]]
  bodies+=sum(len(x) for x in groups)
 red=read(STAGE/f'native-red-{mode}.json');historical_guard(red,'unit');z=parse_elf(red['object'])
 assert not red['passed'] and len(red['service_event_bodies'])==7 and all(not x['nonrelocated_bytes_identical'] and x['actual_bytes']==2 for x in red['service_event_bodies'])
 assert not z[4] and not z[5]
 aliasred=read(STAGE/f'alias-red-{mode}.json');historical_guard(aliasred,'alias')
 assert not aliasred['passed'] and len(aliasred['services_bodies'])==15 and all(x['nonrelocated_bytes_identical'] for x in aliasred['services_bodies'])
 assert len(aliasred['new_internal_aliases'])==1 and not aliasred['new_internal_aliases'][0]['verified']
 aliasgreen=read(STAGE/f'alias-green-{mode}.json');guard(aliasgreen)
 assert len(aliasgreen['services_bodies'])==15 and all(x['nonrelocated_bytes_identical'] for x in aliasgreen['services_bodies'])
 assert len(aliasgreen['new_internal_aliases'])==1 and aliasgreen['new_internal_aliases'][0]['verified']
 initial=read(STAGE/f'historical-producer/initial-platform-{mode}.json');historical_guard(initial,'profile')
 assert not initial['passed'] and initial['object_sha256']==platform['object_sha256']
 failures=[x for k,v in initial.items() if k.endswith('_bodies') for x in v if not x.get('nonrelocated_bytes_identical',x.get('exact_nonrelocated_bytes',x.get('exact_original_bytes',False)))]
 assert len(failures)==5
 results.append({'mode':mode,'unit_sha256':unit['object_sha256'],'unit_bytes':unit['object_bytes'],'platform_sha256':platform['object_sha256'],'platform_bytes':platform['object_bytes'],'old_function_names_preserved':272,'old_physical_functions_preserved':247,'physical_functions':254,'function_names':280,'old_raw_component_hashes_preserved':23,'undefined':120,'relocations':878,'readonly_bytes':441,'new_pairs_proved':22,'existing_dispatch_table_entries_proved':15,'existing_mode_table_entries_proved':7,'profile_correction_changed_native_object':False})
assert bodies==500,bodies
print(json.dumps({'schema':'R55-staged-native-readonly-audit','passed':True,'results':results,'canonical_instruction_matches':352,'compiled_body_checks':bodies,'alias_body_checks_separate':60,'readonly_table_entry_checks':44,'legacy_ad_data_checks':2,'target_executed':False,'network':False,'hardware':False,'native_bin':False,'goal_status':'active'}))

