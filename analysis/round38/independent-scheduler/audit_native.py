"""Independent R38 C/C++ native ELF proof; never run reconstructed functions."""
import ast,collections,hashlib,json,pathlib,re,struct,subprocess,sys,uuid
OWN=pathlib.Path(__file__).resolve().parent;ROOT=OWN.parents[3];FH=ROOT/'apk-analysis/tsl9-function-hardware';RED='--red' in sys.argv;PHASE='red' if RED else 'green';SRC=OWN/(PHASE+'-baseline')/'src';BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin';CAN=ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json';STATIC=OWN/'static-evidence.json';HELPER=FH/'thirty-third-round/independent-native/audit.py';PIN=FH/'thirty-third-round/independent-native/final-evidence.json';PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9/export-manifest.json');TOOLS=pathlib.Path('C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin');CLANG=TOOLS/'clang.exe';LINK=TOOLS/'ld.lld.exe'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(HELPER)==json.loads(PIN.read_text('utf-8'))['source_sha256'][str(HELPER)];defs=[n for n in ast.parse(HELPER.read_text('utf-8')).body if isinstance(n,ast.FunctionDef) and n.name in ('cstr','elf','sym','body')];exec(compile(ast.Module(body=defs,type_ignores=[]),str(HELPER),'exec'),globals())
manifest=json.loads((OWN/(PHASE+'-baseline-manifest.json')).read_text('utf-8'));inputs=[pathlib.Path(x['copy']) for x in manifest['files']]+[BIN,CAN,STATIC,HELPER,PIN,PRODUCT,CLANG,LINK,pathlib.Path(__file__).resolve()];before={str(p):sha(p) for p in inputs}
for x in manifest['files']:assert sha(pathlib.Path(x['copy']))==x['sha256']
assert sha(BIN)=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc';assert sha(CAN)=='82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8';raw=BIN.read_bytes();can=json.loads(CAN.read_text('utf-8'))
SPECS=[('tsl9_runtime_unported_9b2c',0x9b2c,0x9b6c),('tsl9_runtime_unported_9b14',0x9b14,0x9b2c),('tsl9_sgpio_register_9102',0x9102,0x922e),('tsl9_sgpio_pin_init_9a02',0x9a02,0x9a20),('tsl9_sgpio_config_18cdc',0x18cdc,0x18d9e),('tsl9_sgpio_idle_9ace',0x9ace,0x9ae0),('tsl9_sgpio_expire_9ab0',0x9ab0,0x9ac2)];BY_VA={lo:n for n,lo,hi in SPECS};PUBLIC={n for n,_,_ in SPECS[:2]};DATA='__tsl9_scheduler_slots';META={};instruction_count=0
for name,lo,hi in SPECS:
 rows=[r for r in can if lo<=r['addr']<hi];cursor=lo;calls=[];pairs=[]
 for i,r in enumerate(rows):
  assert r['addr']==cursor and raw[cursor-0x8000:cursor-0x8000+r['size']].hex()==r['bytes'];cursor+=r['size']
  if r.get('type')=='call' or (r.get('type')=='jmp' and r.get('jump') is not None and not lo<=r['jump']<hi):
   target=r['jump'];assert target in BY_VA;calls.append({'va':r['addr'],'width':r['size'],'target_va':target,'symbol':BY_VA[target],'rd':0 if r['type']=='jmp' else 1})
  elif r.get('jump') is not None:assert lo<=r['jump']<hi
  if r['opcode'].startswith('auipc '):
   low=rows[i+1];a=re.fullmatch(r'auipc (\w+), 0x([0-9a-f]+)',r['opcode']);b=re.fullmatch(r'addi (\w+), (\w+), (-?\d+)',low['opcode']);assert a and b and a[1]==b[1]==b[2] and low['addr']==r['addr']+4;address=(r['addr']+(int(a[2],16)<<12)+int(b[3]))&0xffffffff;assert address==0x2000be08 or address in BY_VA;pairs.append({'hi':r['addr'],'lo':low['addr'],'identity':address,'symbol':DATA if address==0x2000be08 else BY_VA[address],'defined':address in BY_VA})
 assert cursor==hi;META[name]={'calls':calls,'pairs':pairs};instruction_count+=len(rows)
assert sum(len(m['calls']) for m in META.values())==4 and sum(len(m['pairs']) for m in META.values())==3 and instruction_count==230
def norm(b,offset,width,mask):
 w=int.from_bytes(b[offset:offset+width],'little');b[offset:offset+width]=(w&mask).to_bytes(width,'little');return w
def displacement(w,width,rd):
 if width==4:
  assert w&0xfff==(rd<<7)|0x6f;v=((w>>31)&1)*0x100000+((w>>21)&0x3ff)*2+((w>>20)&1)*0x800+((w>>12)&255)*0x1000;return v-0x200000 if v&0x100000 else v
 assert width==2 and w&0xe003==(0x2001 if rd else 0xa001);v=((w>>12)&1)*2048+((w>>11)&1)*16+((w>>9)&3)*256+((w>>8)&1)*1024+((w>>7)&1)*64+((w>>6)&1)*128+((w>>3)&7)*2+((w>>2)&1)*32;return v-4096 if v&2048 else v
def review(o):
 checks=[];calls=[];pairs=[]
 for name,lo,hi in SPECS:
  s=sym(o,name);assert s['type']==2 and o['sections'][s['section']]['flags']&7==6;actual=bytearray(body(o,name));original=bytearray(raw[lo-0x8000:hi-0x8000]);same_length=len(actual)==hi-lo;ok=same_length;sites=[]
  for c in META[name]['calls']:
   off=c['va']-lo;width=c['width'];mask=0xfff if width==4 else 0xe003;rt=17 if width==4 else 45;ow=int.from_bytes(original[off:off+width],'little');assert c['va']+displacement(ow,width,c['rd'])==c['target_va'];rr=[r for r in o['relocations'] if r['section']==s['section'] and r['offset']==s['value']+off];passed=False
   if same_length and len(rr)==1:
    r=rr[0];aw=norm(actual,off,width,mask);norm(original,off,width,mask);t=sym(o,c['symbol']);passed=r['type']==rt and aw&mask==ow&mask and r['defined'] and t['section'] and r['symbol_section']==t['section'] and r['symbol_value']+r['addend']==t['value']
   ok=ok and passed;sites.append(off);calls.append({'caller':name,'original_site':hex(c['va']),'target_va':hex(c['target_va']),'target_symbol':c['symbol'],'width':width,'rd':c['rd'],'relocation_type':rt,'verified':bool(passed)})
  for p in META[name]['pairs']:
   ho=p['hi']-lo;ll=p['lo']-lo;hw=int.from_bytes(original[ho:ho+4],'little');lw=int.from_bytes(original[ll:ll+4],'little');upper=hw&0xfffff000;upper=upper-0x100000000 if upper&0x80000000 else upper;imm=(lw>>20)&4095;imm=imm-4096 if imm&2048 else imm;assert hw&127==0x17 and lw&127==19 and (hw>>7)&31==(lw>>15)&31 and (p['hi']+upper+imm)&0xffffffff==p['identity'];hr=[r for r in o['relocations'] if r['section']==s['section'] and r['offset']==s['value']+ho];lr=[r for r in o['relocations'] if r['section']==s['section'] and r['offset']==s['value']+ll];passed=False
   if same_length and len(hr)==len(lr)==1:
    h,l=hr[0],lr[0];ah=norm(actual,ho,4,0xfff);al=norm(actual,ll,4,0xfffff);norm(original,ho,4,0xfff);norm(original,ll,4,0xfffff);t=sym(o,p['symbol']);target_ok=h['defined'] and t['section'] and h['symbol_section']==t['section'] and h['symbol_value']+h['addend']==t['value'] if p['defined'] else not h['defined'] and h['symbol']==DATA and h['addend']==0;passed=h['type']==23 and target_ok and l['type']==24 and l['defined'] and l['symbol_section']==s['section'] and l['symbol_value']==s['value']+ho and l['addend']==0 and ah&0xfff==hw&0xfff and al&0xfffff==lw&0xfffff
   ok=ok and passed;sites.extend([ho,ll]);pairs.append({'function':name,'hi':hex(p['hi']),'lo':hex(p['lo']),'original_identity':hex(p['identity']),'symbol':p['symbol'],'defined_callback_pointer':p['defined'],'verified':bool(passed)})
  rr=[r for r in o['relocations'] if r['section']==s['section'] and s['value']<=r['offset']<s['value']+s['size']]
  if not RED:assert sorted(r['offset']-s['value'] for r in rr)==sorted(sites)
  same=actual==original;ok=ok and same;checks.append({'function':name,'start':hex(lo),'end_exclusive':hex(hi),'expected_bytes':hi-lo,'actual_bytes':s['size'],'normalized_sha256':hashlib.sha256(actual).hexdigest(),'nonrelocation_bytes_equal':same,'passed':bool(ok)})
 return {'body_checks':checks,'call_proofs':calls,'PC_pair_proofs':pairs,'failure_count':sum(not c['passed'] for c in checks),'module_code_bytes':sum(c['actual_bytes'] for c in checks),'scheduler_bytes':checks[2]['actual_bytes'],'opaque_ROM_JR_tails_not_masked':['0x915c','0x91da']}
def compact(o):return {k:v for k,v in o.items() if k not in ('symbols','sections','relocations')}|{'relocation_count':len(o['relocations']),'relocation_types':dict(collections.Counter(r['type'] for r in o['relocations']))}
base=['--target=riscv32-unknown-elf','-march=rv32imac_zicsr','-mabi=ilp32','-mno-relax','-ffreestanding','-fno-builtin','-fno-stack-protector','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-fno-pic','-fstack-usage','-Oz','-Wall','-Wextra','-Werror'];runs=[];fails=0
for lang in ('c','cpp'):
 build=OWN/('native-'+PHASE+'-'+lang+'-'+uuid.uuid4().hex);build.mkdir();flags=base+(['-x','c','-std=c11'] if lang=='c' else ['-x','c++','-std=c++17','-fno-exceptions','-fno-rtti']);obj=build/'target_scheduler_gpio.o';cmd=[str(CLANG),*flags,'-c',str(SRC/'target_scheduler_gpio.c'),'-o',str(obj)];r=subprocess.run(cmd,capture_output=True,text=True);assert r.returncode==0,r.stdout+r.stderr;raw_object=elf(obj);out=build/'scheduler-gpio-unit.o';link=[str(LINK),'-r','--no-relax',str(obj),'-o',str(out)];subprocess.run(link,capture_output=True,text=True,check=True);unit=elf(out);r=review(unit);fails+=r['failure_count'];assert set(unit['exports'])==PUBLIC and not unit['writable_allocated']
 if not RED:assert set(unit['undefined'])=={DATA} and len(unit['relocations'])==10 and r['module_code_bytes']==648 and r['scheduler_bytes']==300
 else:assert not unit['undefined'] and not unit['relocations'] and r['failure_count']==7
 runs.append({'language':lang,'compile_command':cmd,'link_command':link,'raw_object':compact(raw_object),'unit':compact(unit),'review':r,'all_unit_relocations':unit['relocations'],'stack_usage':[{'path':str(p),'sha256':sha(p),'text':p.read_text('utf-8')} for p in build.glob('*.su')]})
assert before=={str(p):sha(p) for p in inputs};product=json.loads(PRODUCT.read_text('utf-8'));print(json.dumps({'schema':'R38-independent-scheduler-gpio-native-unit','phase':PHASE,'compiled':True,'passed':fails==0,'failed_body_checks':fails,'source_sha256':before,'unchanged':True,'runs':runs,'public_symbols':sorted(PUBLIC),'product_baseline':{'round':product['round'],'files':len(product['files']),'sha256':sha(PRODUCT)},'network':False,'original_executed':False,'emulated':False,'hardware':False,'opaque_ROM_named':False,'final_image':False,'native_bin':False},separators=(',',':')));sys.exit(1 if fails else 0)
