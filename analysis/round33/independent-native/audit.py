"""Independent compile-only vector relocation/default primitive audit."""
import collections,hashlib,json,pathlib,struct,subprocess,sys,uuid
OWN=pathlib.Path(__file__).resolve().parent;ROOT=OWN.parents[3];FH=ROOT/'apk-analysis/tsl9-function-hardware';BASELINE='--baseline' in sys.argv;SNAP=OWN/('red-baseline' if BASELINE else 'green-baseline');SRC=SNAP/'src'
BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin';CAN=ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json';PRIOR=FH/'thirty-second-round/independent-platform/final-evidence.json';PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9/export-manifest.json');R2=pathlib.Path('C:/Users/locky/Tools/radare2/bin/r2.exe');TOOLS=pathlib.Path('C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin');CLANG=TOOLS/'clang.exe';LINK=TOOLS/'ld.lld.exe'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
manifest=json.loads((OWN/('red-baseline-manifest.json' if BASELINE else 'green-baseline-manifest.json')).read_text('utf-8'))
inputs=[pathlib.Path(x['copy']) for x in manifest['files']]+[BIN,CAN,PRIOR,PRODUCT,R2,CLANG,LINK,pathlib.Path(__file__).resolve()];before={str(p):sha(p) for p in inputs}
for x in manifest['files']:assert sha(pathlib.Path(x['copy']))==x['sha256']
assert sha(BIN)=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc';assert sha(CAN)=='82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8'
raw=BIN.read_bytes();words=list(struct.unpack_from('<82I',raw,0x38));assert len(words)==82 and words.count(0)==20
UNPORTED={0x8440,0x977c,0x12a34,0x16d22,0x19928};KNOWN={0x8000:'tsl9_image_entry',0x18492:'tsl9_ble_bb_irq',0x8490:'tsl9_ble_lle_irq'};defaults=sorted(set(words)-UNPORTED-set(KNOWN)-{0});assert len(defaults)==53 and sum(raw[v-0x8000:v-0x8000+2]==b'\x01\xa0' for v in defaults)==52 and raw[0x1848c-0x8000:0x18490-0x8000]==bytes.fromhex('73002030')
def symbol_for(va):return KNOWN.get(va,'tsl9_vector_unported_'+format(va,'x') if va in UNPORTED else 'tsl9_default_irq_'+format(va,'x'))
decoder=json.JSONDecoder();text=subprocess.run([str(R2),'-N','-q','-a','riscv','-b','32','-m','0x8000','-c',';'.join('pdj 1 @ '+hex(v) for v in [0x8000]+defaults),str(BIN)],capture_output=True,text=True,check=True,timeout=30).stdout.strip();fresh=[]
while text:q,n=decoder.raw_decode(text);fresh.append(q[0]);text=text[n:].lstrip()
assert len(fresh)==54
for va,q in zip([0x8000]+defaults,fresh):
 assert q['addr']==va and raw[va-0x8000:va-0x8000+q['size']].hex()==q['bytes']
 if va==0x8000:assert q['size']==4 and q['jump']==0x183fe
 elif va==0x1848c:assert q['size']==4 and q['opcode']=='mret'
 else:assert q['size']==2 and q['jump']==va
def cstr(d,n):return d[n:d.index(0,n)].decode('ascii')
def elf(p):
 d=p.read_bytes();h=struct.unpack_from('<16sHHIIIIIHHHHHH',d,0);assert h[0][:6]==b'\x7fELF\x01\x01' and h[1]==1 and h[2]==243 and h[4]==0
 sh=[struct.unpack_from('<IIIIIIIIII',d,h[6]+i*40) for i in range(h[12])];sn=d[sh[h[13]][4]:sh[h[13]][4]+sh[h[13]][5]];sec=[{'index':i,'name':cstr(sn,s[0]),'type':s[1],'flags':s[2],'offset':s[4],'size':s[5],'link':s[6],'info':s[7],'entsize':s[9],'alignment':s[8]} for i,s in enumerate(sh)];tables={};syms=[]
 for s in sec:
  assert s['type']==8 or s['offset']+s['size']<=len(d)
  if s['type']!=2:continue
  assert s['entsize']==16;st=sec[s['link']];strings=d[st['offset']:st['offset']+st['size']];tab=[]
  for o in range(s['offset'],s['offset']+s['size'],16):
   a=struct.unpack_from('<IIIBBH',d,o);v={'name':cstr(strings,a[0]),'value':a[1],'size':a[2],'bind':a[3]>>4,'type':a[3]&15,'section':a[5]};tab.append(v)
   if v['name']:syms.append(v)
  tables[s['index']]=tab
 rel=[]
 for s in sec:
  if s['type']!=4:continue
  assert s['entsize']==12
  for o in range(s['offset'],s['offset']+s['size'],12):
   off,info,addend=struct.unpack_from('<IIi',d,o);v=tables[s['link']][info>>8];x={'section':s['info'],'offset':off,'type':info&255,'symbol':v['name'],'symbol_section':v['section'],'symbol_value':v['value'],'defined':bool(v['section']),'addend':addend};assert x['type']!=51;rel.append(x)
 return {'path':str(p),'bytes':len(d),'sha256':sha(p),'elf_type':'ET_REL','machine':'RISC-V','entry':0,'exports':[x['name'] for x in syms if x['bind']==1 and x['section']],'undefined':[x['name'] for x in syms if not x['section']],'writable_allocated':[s['name'] for s in sec if s['size'] and s['flags']&3==3],'symbols':syms,'sections':sec,'relocations':rel}
def sym(o,name):
 hits=[s for s in o['symbols'] if s['name']==name];assert len(hits)==1,(name,len(hits));return hits[0]
def body(o,name):
 s=sym(o,name);sec=o['sections'][s['section']];d=pathlib.Path(o['path']).read_bytes();return d[sec['offset']+s['value']:sec['offset']+s['value']+s['size']]
def vector_review(o):
 table=sym(o,'__tsl9_vector_table');sec=o['sections'][table['section']];assert table['type']==1 and table['size']==328 and sec['flags']&7==2 and sec['alignment']>=4 and table['value']%4==0
 data=body(o,'__tsl9_vector_table');assert data==bytes(328),'no old absolute addresses in new unrelocated table'
 rel=[r for r in o['relocations'] if r['section']==table['section'] and table['value']<=r['offset']<table['value']+328];assert len(rel)==62;slots=[]
 for i,va in enumerate(words):
  rr=[r for r in rel if r['offset']==table['value']+i*4]
  if va==0:assert not rr;continue
  assert len(rr)==1;r=rr[0];assert r['type']==1;expected=sym(o,symbol_for(va))
  if not expected['section']:assert r['symbol']==expected['name'] and not r['defined'] and r['addend']==0
  else:assert r['defined'] and r['symbol_section']==expected['section'] and r['symbol_value']+r['addend']==expected['value'] and expected['type']==2
  slots.append([i,hex(va),symbol_for(va),r['symbol'],r['symbol_section'],r['symbol_value'],r['addend']])
 primitives=[]
 for va in defaults:
  name=symbol_for(va);s=sym(o,name);actual=body(o,name);expected=raw[va-0x8000:va-0x8000+(4 if va==0x1848c else 2)];assert s['bind']==0 and s['type']==2 and o['sections'][s['section']]['flags']&7==6
  primitives.append([name,hex(va),len(actual),actual.hex(),actual==expected])
 assert len({sym(o,symbol_for(va))['section'] for va in defaults})==53
 entry=sym(o,'tsl9_image_entry');b=body(o,'tsl9_image_entry');assert len(b)==4 and int.from_bytes(b,'little')&0xfff==0x6f
 er=[r for r in o['relocations'] if r['section']==entry['section'] and r['offset']==entry['value']];assert len(er)==1 and er[0]['type']==17 and er[0]['symbol']=='tsl9_reset_entry' and er[0]['addend']==0
 return {'table_bytes':328,'section_flags':sec['flags'],'alignment':sec['alignment'],'observed_words':82,'zero_words':20,'pointer_relocations':62,'slot_records':slots,'primitive_checks':primitives,'image_entry_jal_x0':er[0],'primitive_failure_count':sum(not x[-1] for x in primitives),'physical_placement_verified':False,'physical_IRQ_count_verified':False}
def compact(o):
 o['relocation_count']=len(o['relocations']);o['relocation_types']=dict(collections.Counter(r['type'] for r in o['relocations']));o.pop('symbols');o.pop('sections');o.pop('relocations');return o
base=['--target=riscv32-unknown-elf','-march=rv32imac_zicsr','-mabi=ilp32','-mno-relax','-ffreestanding','-fno-builtin','-fno-stack-protector','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-fno-pic','-fstack-usage','-Oz','-Wall','-Wextra','-Werror'];prior=json.loads(PRIOR.read_text('utf-8'));runs=[];fails=0
unit_und={'tsl9_reset_entry','tsl9_ble_bb_irq','tsl9_ble_lle_irq'}|{symbol_for(v) for v in UNPORTED}
for lang in ['c','cpp']:
 build=OWN/('native-'+('red-' if BASELINE else 'green-')+lang+'-'+uuid.uuid4().hex);build.mkdir();flags=base+(['-x','c','-std=c11'] if lang=='c' else ['-x','c++','-std=c++17','-fno-exceptions','-fno-rtti']);commands=[];objects=[]
 names=['target_vectors'] if BASELINE else ['startup_clock','target_reset','target_irq','target_vectors']
 for name in names:
  p=build/(name+'.o');cmd=[str(CLANG),*flags,'-c',str(SRC/(name+'.c')),'-o',str(p)];r=subprocess.run(cmd,capture_output=True,text=True)
  if r.returncode:raise RuntimeError(r.stdout+r.stderr)
  commands.append(cmd);objects.append(elf(p))
 unit_path=build/'vectors-unit.o';cmd=[str(LINK),'-r','--no-relax',objects[-1]['path'],'-o',str(unit_path)];subprocess.run(cmd,capture_output=True,text=True,check=True);commands.append(cmd);unit=elf(unit_path)
 assert set(unit['exports'])=={'tsl9_image_entry','__tsl9_vector_table'} and set(unit['undefined'])==unit_und and len(unit['relocations'])==63 and not unit['writable_allocated'];review=vector_review(unit);fails+=review['primitive_failure_count'];rec={'language':lang,'commands':commands,'unit':unit,'unit_review':review,'compiled':True,'objects':objects}
 if not BASELINE:
  old=next(r for r in prior['runs'] if r['language']==lang)
  for new,previous in zip(objects[:3],old['objects']):assert new['sha256']==previous['sha256'],'prior R32 raw object changed'
  out=build/'image-platform.o';cmd=[str(LINK),'-r','--no-relax',*[o['path'] for o in objects],'-o',str(out)];subprocess.run(cmd,capture_output=True,text=True,check=True);commands.append(cmd);platform=elf(out);expected_exports=set(old['bundle']['exports'])|{'tsl9_image_entry','__tsl9_vector_table'};expected_und=(set(old['bundle']['undefined'])-{'__tsl9_vector_table'})|{symbol_for(v) for v in UNPORTED}
  assert set(platform['exports'])==expected_exports and set(platform['undefined'])==expected_und and len(platform['relocations'])==84 and not platform['writable_allocated'];pr=vector_review(platform);assert pr['primitive_failure_count']==0
  for va,name,n in [(0x18492,'tsl9_ble_bb_irq',12),(0x8490,'tsl9_ble_lle_irq',134)]:assert body(platform,name)==raw[va-0x8000:va-0x8000+n]
  previous=elf(pathlib.Path(old['bundle']['path']));preserved=[]
  for s in previous['symbols']:
   if s['type']==2 and s['size']:assert body(platform,s['name'])==body(previous,s['name']);preserved.append(s['name'])
  assert len(preserved)==13;rec['prior_R32_functions_preserved']=preserved;rec['platform_review_summary']={k:v for k,v in pr.items() if k not in ('slot_records','primitive_checks')};rec['platform']=platform
 for o in objects+[unit]+([rec['platform']] if 'platform' in rec else []):compact(o)
 rec['stack_usage']=[{'path':str(p),'sha256':sha(p),'text':p.read_text('utf-8')} for p in build.glob('*.su')];runs.append(rec)
assert before=={str(p):sha(p) for p in inputs};product=json.loads(PRODUCT.read_text('utf-8'))
print(json.dumps({'schema':'R33-independent-vector-platform-native-audit','phase':'red-frozen-primitives' if BASELINE else 'green-frozen-current','compiled':True,'passed':fails==0,'failed_primitive_checks':fails,'source_sha256':before,'unchanged':True,'original_table':{'start':'0x8038','end_exclusive':'0x8180','words':list(map(hex,words)),'bytes':328,'raw_sha256':hashlib.sha256(raw[0x38:0x180]).hexdigest(),'zero_count':20,'pointer_count':62},'fresh_original_entry_and_53_primitives':[{'va':hex(q['addr']),'bytes':q['bytes'],'opcode':q['opcode']} for q in fresh],'runs':runs,'product_baseline':{'round':product['round'],'files':len(product['files']),'sha256':sha(PRODUCT)},'network':False,'original_executed':False,'emulated':False,'hardware':False,'final_image':False,'native_bin':False},separators=(',',':')))
sys.exit(1 if fails else 0)
