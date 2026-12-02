"""Independent R35 raw instruction/ELF proof; compile only, never execute RV32."""
import ast,collections,hashlib,json,pathlib,struct,subprocess,sys,uuid
OWN=pathlib.Path(__file__).resolve().parent;ROOT=OWN.parents[3];FH=ROOT/'apk-analysis/tsl9-function-hardware';RED='--red' in sys.argv;PLATFORM='--platform' in sys.argv
PROFILE='red' if RED else 'platform' if PLATFORM else 'green';SRC=OWN/(PROFILE+'-baseline')/'src';BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin';CAN=ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json';STATIC=OWN/'static-evidence.json';HELPER=FH/'thirty-third-round/independent-native/audit.py';HELPER_PIN=FH/'thirty-third-round/independent-native/final-evidence.json';PRIOR=FH/'thirty-fourth-round/independent-rtc/platform-evidence.json';PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9/export-manifest.json');TOOLS=pathlib.Path('C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin');CLANG=TOOLS/'clang.exe';LINK=TOOLS/'ld.lld.exe'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(HELPER)==json.loads(HELPER_PIN.read_text('utf-8'))['source_sha256'][str(HELPER)]
defs=[n for n in ast.parse(HELPER.read_text('utf-8')).body if isinstance(n,ast.FunctionDef) and n.name in ('cstr','elf','sym','body','vector_review')];exec(compile(ast.Module(body=defs,type_ignores=[]),str(HELPER),'exec'),globals())
manifest=json.loads((OWN/(PROFILE+'-baseline-manifest.json')).read_text('utf-8'));inputs=[pathlib.Path(x['copy']) for x in manifest['files']]+[BIN,CAN,STATIC,HELPER,HELPER_PIN,PRIOR,PRODUCT,CLANG,LINK,pathlib.Path(__file__).resolve()];before={str(p):sha(p) for p in inputs}
for x in manifest['files']:assert sha(pathlib.Path(x['copy']))==x['sha256']
assert sha(BIN)=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc';assert sha(CAN)=='82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8'
raw=BIN.read_bytes();static=json.loads(STATIC.read_text('utf-8'));can=json.loads(CAN.read_text('utf-8'));prior=json.loads(PRIOR.read_text('utf-8'));SPECS=[('tsl9_can_rx0_irq',0x12a34,0x12a68),('tsl9_periph_can_capture_18acc',0x18acc,0x18b70),('tsl9_periph_can_enqueue_129d8',0x129d8,0x12a34),('tsl9_timer3_irq',0x977c,0x9936),('tsl9_periph_clock_81b0',0x81b0,0x81ca),('tsl9_periph_timer_stop_93cc',0x93cc,0x93ee)];PUBLIC={'tsl9_can_rx0_irq','tsl9_timer3_irq'};DATA={'__tsl9_can_rx_slots','__tsl9_timer_state'};BY_VA={lo:name for name,lo,hi in SPECS};METADATA={}
for name,lo,hi in SPECS:
 rows=[r for r in can if lo<=r['addr']<hi];cursor=lo
 for r in rows:assert r['addr']==cursor and raw[cursor-0x8000:cursor-0x8000+r['size']].hex()==r['bytes'];cursor+=r['size']
 assert cursor==hi
 calls=[{'va':r['addr'],'width':r['size'],'target':r['jump'],'target_symbol':BY_VA[r['jump']]} for r in rows if r.get('type')=='call'];pairs=[]
 if name=='tsl9_timer3_irq':pairs=[{'hi':int(p['hi_va'],16),'lo':int(p['lo_va'],16),'lo_type':p['LO_type'],'symbol':p['new_linker_symbol'],'addend':p['state_offset'],'identity':int(p['computed_identity'],16)} for p in static['PC_pairs']]
 elif name=='tsl9_periph_can_enqueue_129d8':pairs=[{'hi':0x129e2,'lo':0x129e6,'lo_type':24,'symbol':'__tsl9_can_rx_slots','addend':0,'identity':0x2000c034}]
 METADATA[name]={'calls':calls,'pairs':pairs}
assert len(METADATA['tsl9_timer3_irq']['calls'])==6 and len(METADATA['tsl9_timer3_irq']['pairs'])==18
def norm(b,offset,width,mask):
 w=int.from_bytes(b[offset:offset+width],'little');b[offset:offset+width]=(w&mask).to_bytes(width,'little');return w
def decode_jal(w,width):
 if width==4:
  assert w&0xfff==0xef;imm=((w>>31)&1)*0x100000+((w>>21)&0x3ff)*2+((w>>20)&1)*0x800+((w>>12)&255)*0x1000;return imm-0x200000 if imm&0x100000 else imm
 assert w&0xe003==0x2001;imm=((w>>12)&1)*2048+((w>>11)&1)*16+((w>>9)&3)*256+((w>>8)&1)*1024+((w>>7)&1)*64+((w>>6)&1)*128+((w>>3)&7)*2+((w>>2)&1)*32;return imm-4096 if imm&2048 else imm
def review(o):
 checks=[];proof=[];pairproof=[]
 for name,lo,hi in SPECS:
  s=sym(o,name);assert s['type']==2 and o['sections'][s['section']]['flags']&7==6
  actual=bytearray(body(o,name));original=bytearray(raw[lo-0x8000:hi-0x8000]);length=len(actual)==len(original);ok=length;expected_sites=[]
  for c in METADATA[name]['calls']:
   off=c['va']-lo;width=c['width'];mask=0xfff if width==4 else 0xe003;rt=17 if width==4 else 45;ow=int.from_bytes(original[off:off+width],'little');assert c['va']+decode_jal(ow,width)==c['target'];r=[x for x in o['relocations'] if x['section']==s['section'] and x['offset']==s['value']+off];verified=False
   if length and len(r)==1:
    r=r[0];t=sym(o,c['target_symbol']);aw=norm(actual,off,width,mask);norm(original,off,width,mask);verified=r['type']==rt and r['defined'] and r['symbol_section']==t['section'] and r['symbol_value']+r['addend']==t['value'] and aw&mask==ow&mask
   ok=ok and verified;expected_sites.append(off);proof.append({'caller':name,'va':hex(c['va']),'width':width,'target':c['target_symbol'],'relocation_type':rt,'verified':verified})
  for p in METADATA[name]['pairs']:
   ho=p['hi']-lo;ll=p['lo']-lo;hw=int.from_bytes(original[ho:ho+4],'little');lw=int.from_bytes(original[ll:ll+4],'little');assert hw&127==0x17 and (hw>>7)&31==(lw>>15)&31
   upper=hw&0xfffff000;upper=upper-0x100000000 if upper&0x80000000 else upper
   if p['lo_type']==25:assert lw&127==0x23;imm=((lw>>25)&127)*32+((lw>>7)&31);mask=0x01fff07f
   else:assert lw&127 in (3,19);imm=(lw>>20)&4095;mask=0xfffff
   imm=imm-4096 if imm&2048 else imm;assert (p['hi']+upper+imm)&0xffffffff==p['identity'];hr=[x for x in o['relocations'] if x['section']==s['section'] and x['offset']==s['value']+ho];lr=[x for x in o['relocations'] if x['section']==s['section'] and x['offset']==s['value']+ll];verified=False
   if length and len(hr)==len(lr)==1:
    h,l=hr[0],lr[0];ah=norm(actual,ho,4,0xfff);al=norm(actual,ll,4,mask);norm(original,ho,4,0xfff);norm(original,ll,4,mask);verified=h['type']==23 and h['symbol']==p['symbol'] and not h['defined'] and h['addend']==p['addend'] and l['type']==p['lo_type'] and l['defined'] and l['symbol_section']==s['section'] and l['symbol_value']+l['addend']==s['value']+ho and l['addend']==0 and ah&0xfff==hw&0xfff and al&mask==lw&mask
   ok=ok and verified;expected_sites.extend([ho,ll]);pairproof.append({'function':name,'hi':hex(p['hi']),'lo':hex(p['lo']),'identity':hex(p['identity']),'symbol':p['symbol'],'addend':p['addend'],'lo_type':p['lo_type'],'verified':verified})
  rr=[r for r in o['relocations'] if r['section']==s['section'] and s['value']<=r['offset']<s['value']+s['size']]
  if not RED:assert sorted(r['offset']-s['value'] for r in rr)==sorted(expected_sites)
  same=actual==original;ok=ok and same;checks.append({'function':name,'original_start':hex(lo),'original_end_exclusive':hex(hi),'expected_bytes':hi-lo,'actual_bytes':s['size'],'normalized_sha256':hashlib.sha256(actual).hexdigest(),'nonrelocation_bytes_equal':same,'passed':ok})
 return {'body_checks':checks,'JAL_target_proofs':proof,'PC_pair_proofs':pairproof,'failure_count':sum(not x['passed'] for x in checks),'timer_bytes':sum(x['actual_bytes'] for x in checks[3:]),'module_bytes':sum(x['actual_bytes'] for x in checks)}
def compact(o):
 return {k:v for k,v in o.items() if k not in ('symbols','sections','relocations')}|{'relocation_count':len(o['relocations']),'relocation_types':dict(collections.Counter(r['type'] for r in o['relocations']))}
words=list(struct.unpack_from('<82I',raw,0x38));KNOWN={0x8000:'tsl9_image_entry',0x18492:'tsl9_ble_bb_irq',0x8490:'tsl9_ble_lle_irq',0x8440:'tsl9_context_restore_irq',0x16d22:'tsl9_exti_5_9_irq',0x19928:'tsl9_rtc_alarm_irq',0x977c:'tsl9_timer3_irq',0x12a34:'tsl9_can_rx0_irq'};UNPORTED=set();defaults=sorted(set(words)-set(KNOWN)-{0})
def symbol_for(v):return KNOWN.get(v,'tsl9_default_irq_'+format(v,'x'))
base=['--target=riscv32-unknown-elf','-march=rv32imac_zicsr','-mabi=ilp32','-mno-relax','-ffreestanding','-fno-builtin','-fno-stack-protector','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-fno-pic','-fstack-usage','-Oz','-Wall','-Wextra','-Werror'];NAMES=['startup_clock','target_reset','target_irq','target_vectors','target_events','target_peripherals'] if PLATFORM else ['target_peripherals'];runs=[];fails=0
for lang in ('c','cpp'):
 build=OWN/('native-'+PROFILE+'-'+lang+'-'+uuid.uuid4().hex);build.mkdir();flags=base+(['-x','c','-std=c11'] if lang=='c' else ['-x','c++','-std=c++17','-fno-exceptions','-fno-rtti']);objects=[];commands=[]
 for name in NAMES:
  out=build/(name+'.o');cmd=[str(CLANG),*flags,'-c',str(SRC/(name+'.c')),'-o',str(out)];r=subprocess.run(cmd,capture_output=True,text=True);assert r.returncode==0,r.stdout+r.stderr;objects.append(elf(out));commands.append(cmd)
 out=build/'peripherals-unit.o';cmd=[str(LINK),'-r','--no-relax',objects[-1]['path'],'-o',str(out)];subprocess.run(cmd,capture_output=True,text=True,check=True);commands.append(cmd);unit=elf(out);ur=review(unit);fails+=ur['failure_count'];assert set(unit['exports'])==PUBLIC and not unit['writable_allocated']
 if not RED:assert set(unit['undefined'])==DATA and len(unit['relocations'])==46 and ur['module_bytes']==810 and ur['timer_bytes']==502
 else:assert not unit['undefined'] and not unit['relocations'] and ur['failure_count']==6
 rec={'language':lang,'compiler':str(CLANG),'flags':flags,'compile_sources':[str(SRC/(n+'.c')) for n in NAMES],'compile_recipe':['COMPILER','FLAGS','-c','SRC','-o','OBJECT'],'link_commands':[c for c in commands if c[0]==str(LINK)],'objects':[compact(o) for o in objects],'unit':compact(unit),'review':ur}
 if PLATFORM:
  out=build/'vectors-unit.o';cmd=[str(LINK),'-r','--no-relax',objects[3]['path'],'-o',str(out)];subprocess.run(cmd,capture_output=True,text=True,check=True);commands.append(cmd);v=elf(out);vr=vector_review(v);assert vr['primitive_failure_count']==0 and len(v['exports'])==2 and len(v['undefined'])==8 and len(v['relocations'])==63
  out=build/'image-platform.o';cmd=[str(LINK),'-r','--no-relax',*[o['path'] for o in objects],'-o',str(out)];subprocess.run(cmd,capture_output=True,text=True,check=True);commands.append(cmd);platform=elf(out);old=next(r for r in prior['runs'] if r['language']==lang);expected_und={n for n in old['platform']['undefined'] if n.startswith('__tsl9_')}|DATA;assert len(expected_und)==9 and set(platform['undefined'])==expected_und and set(platform['exports'])==set(old['platform']['exports'])|PUBLIC and len(platform['exports'])==13 and len(platform['relocations'])==134 and not platform['writable_allocated'];assert all(r['defined'] or r['symbol'] in expected_und for r in platform['relocations'])
  pr=vector_review(platform);assert pr['primitive_failure_count']==0;view=dict(platform);sections={sym(platform,n)['section'] for n,_,_ in SPECS};view['relocations']=[r for r in platform['relocations'] if r['section'] in sections];assert review(view)['failure_count']==0;previous=elf(pathlib.Path(old['platform']['path']));preserved=[]
  for s in previous['symbols']:
   if s['type']==2 and s['size']:assert body(platform,s['name'])==body(previous,s['name']);preserved.append(s['name'])
  assert len(preserved)==74 and body(platform,'__tsl9_vector_table')==body(previous,'__tsl9_vector_table')==bytes(328)
  for i in (36,45):assert words[i] in (0x12a34,0x977c) and sym(platform,symbol_for(words[i]))['section']
  for i in (0,1,2,4):assert objects[i]['sha256']==old['objects'][i]['sha256']
  rec.update({'vectors_unit':compact(v),'vector_review':pr,'platform':compact(platform),'prior_R34_functions_preserved':preserved,'raw_vector_zeros_preserved':True,'all_platform_relocations':platform['relocations']});rec['link_commands']=[c for c in commands if c[0]==str(LINK)]
 rec['stack_usage']=[{'path':str(p),'sha256':sha(p),'text':p.read_text('utf-8')} for p in build.glob('*.su')];runs.append(rec)
assert before=={str(p):sha(p) for p in inputs};product=json.loads(PRODUCT.read_text('utf-8'))
print(json.dumps({'schema':'R35-independent-native-Timer-and-platform-proof','phase':PROFILE,'compiled':True,'passed':fails==0,'failed_body_checks':fails,'source_sha256':before,'unchanged':True,'runs':runs,'product_baseline':{'round':product['round'],'files':len(product['files']),'sha256':sha(PRODUCT)},'network':False,'original_executed':False,'emulated':False,'hardware':False,'final_image':False,'native_bin':False},separators=(',',':')))
sys.exit(1 if fails else 0)
