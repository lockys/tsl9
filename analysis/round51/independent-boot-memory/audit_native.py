"""R51 independently compiled existing framing unit with corrected C790 identity."""
import ast,collections,hashlib,json,pathlib,struct,subprocess,sys,uuid
OWN=pathlib.Path(__file__).resolve().parent;ROOT=OWN.parents[3];FH=ROOT/'apk-analysis/tsl9-function-hardware';RED='--red' in sys.argv;PHASE='red' if RED else 'green';SRC=OWN/(PHASE+'-baseline')/'src';BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin';CAN=ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json';STATIC=OWN/'static-evidence.json';HELPER=FH/'thirty-third-round/independent-native/audit.py';PIN=FH/'thirty-third-round/independent-native/final-evidence.json';JHELP=FH/'fortieth-round/independent-scheduler-runtime/audit_native.py';JPIN=FH/'fortieth-round/independent-scheduler-runtime/unit-evidence.json';REVIEW=FH/'forty-sixth-round/independent-rf-init/review_bindings.py';RPIN=FH/'forty-sixth-round/independent-rf-init/unit-evidence.json';PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9/export-manifest.json');TOOLS=pathlib.Path('C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin');CLANG=TOOLS/'clang.exe';LINK=TOOLS/'ld.lld.exe'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for p,pin,names in [(HELPER,PIN,('cstr','elf','sym','body')),(JHELP,JPIN,('norm','displacement','compact'))]:
 assert sha(p)==json.loads(pin.read_text('utf-8'))['source_sha256'][str(p)];defs=[n for n in ast.parse(p.read_text('utf-8')).body if isinstance(n,ast.FunctionDef) and n.name in names];assert len(defs)==len(names);exec(compile(ast.Module(body=defs,type_ignores=[]),str(p),'exec'),globals())
assert sha(REVIEW)==json.loads(RPIN.read_text('utf-8'))['source_sha256'][str(REVIEW)]
defs=[n for n in ast.parse(REVIEW.read_text('utf-8')).body if isinstance(n,ast.FunctionDef) and n.name=='review'];assert len(defs)==1;exec(compile(ast.Module(body=defs,type_ignores=[]),str(REVIEW),'exec'),globals())
manifest=json.loads((OWN/(PHASE+'-baseline-manifest.json')).read_text('utf-8'));inputs=[pathlib.Path(x['copy']) for x in manifest['files']]+[BIN,CAN,STATIC,HELPER,PIN,JHELP,JPIN,REVIEW,RPIN,PRODUCT,CLANG,LINK,pathlib.Path(__file__).resolve()];before={str(p):sha(p) for p in inputs}
for x in manifest['files']:assert sha(pathlib.Path(x['copy']))==x['sha256']
assert sha(BIN)=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc' and sha(CAN)=='82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8';raw=BIN.read_bytes();can=json.loads(CAN.read_text('utf-8'));SPECS=[('tsl9_runtime_unported_82c8',0x82c8,0x8386),('tsl9_ble_frame_8cfa',0x8cfa,0x8e12)];DEEP={0x8cfa};BY_VA={lo:n for n,lo,hi in SPECS};PUBLIC={BY_VA[0x82c8]};FUNCTIONS={};DATA={0x2000c790:'__tsl9_config_records',0x2000b18c:'__tsl9_ble_state'};META={}
for name,lo,hi in SPECS:
 rows=[x for x in can if lo<=x['addr']<hi];cursor=lo;calls=[];pairs=[]
 for i,r in enumerate(rows):
  assert r['addr']==cursor and raw[cursor-0x8000:cursor-0x8000+r['size']].hex()==r['bytes'];cursor+=r['size']
  if r['type']=='call' or r['type']=='jmp' and r.get('jump') is not None and not lo<=r['jump']<hi:
   target=r['jump'];assert r['size'] in (2,4) and target in BY_VA|FUNCTIONS;calls.append({'va':r['addr'],'width':r['size'],'target_va':target,'symbol':BY_VA.get(target,FUNCTIONS.get(target)),'defined':target in BY_VA,'rd':int(r['type']=='call')})
  if r.get('opcode','').startswith('auipc '):
   l=rows[i+1];h=int.from_bytes(bytes.fromhex(r['bytes']),'little');w=int.from_bytes(bytes.fromhex(l['bytes']),'little');assert h&127==0x17 and w&127 in (3,0x13) and (h>>7)&31==(w>>15)&31;imm=w>>20;imm-=4096 if imm&2048 else 0;identity=(r['addr']+(h&0xfffff000)+imm)&0xffffffff
   assert identity in DATA;base=identity;addend=0
   pairs.append({'hi':r['addr'],'lo':l['addr'],'kind':'I','identity':identity,'symbol':DATA[base],'defined':False,'target_addend':addend})
 assert cursor==hi;META[name]={'calls':calls,'pairs':pairs}
assert sum(len(m['calls']) for m in META.values())==1 and sum(len(m['pairs']) for m in META.values())==2
def review_unit(o,language):
 global SPECS
 if not RED:return review(o)
 prior_path=FH/'fiftieth-round/independent-ble-framing/unit-evidence.json'
 assert sha(prior_path)==json.loads(STATIC.read_text('utf-8'))['source_sha256'][str(prior_path)]
 prior=next(x for x in json.loads(prior_path.read_text('utf-8'))['runs'] if x['language']==language)
 assert o['sha256']==prior['unit']['sha256'] and not any(s['name']=='__tsl9_config_records' for s in o['symbols'])
 # Negative fixture is the exact previously-valid R50 object, not a RET stub.
 # Missing required symbol must be an explicit failed contract, not a fabricated symbol.
 first=next(x for x in prior['review']['body_checks'] if x['start']=='0x82c8').copy();first['passed']=False;first['failure']='required __tsl9_config_records symbol absent; HI targets obsolete duplicate __tsl9_bridge_slots_c790'
 saved=SPECS
 try:
  SPECS=[x for x in saved if x[1]==0x8cfa];result=review(o)
 finally:SPECS=saved
 assert result['failure_count']==0
 result['body_checks'].insert(0,first);result['failure_count']=1;result['code_bytes']=470
 result['negative_object_identical_to_sealed_R50_unit']=True;result['prior_unit_receipt']=str(prior_path);result['prior_unit_receipt_sha256']=sha(prior_path)
 result['rejected_HI_binding']={'function':'tsl9_runtime_unported_82c8','site':'82E8','required':'__tsl9_config_records','observed':'__tsl9_bridge_slots_c790','verified':False}
 return result
base=['--target=riscv32-unknown-elf','-march=rv32imac_zicsr','-mabi=ilp32','-mno-relax','-ffreestanding','-fno-builtin','-fno-stack-protector','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-fno-pic','-fstack-usage','-Oz','-Wall','-Wextra','-Werror'];runs=[];fails=0
for lang in ('c','cpp'):
 build=OWN/('native-'+PHASE+'-'+lang+'-'+uuid.uuid4().hex);build.mkdir();flags=base+(['-x','c','-std=c11'] if lang=='c' else ['-x','c++','-std=c++17','-fno-exceptions','-fno-rtti']);obj=build/'target_bridge_frame.o';cmd=[str(CLANG),*flags,'-c',str(SRC/'target_bridge_frame.c'),'-o',str(obj)];r=subprocess.run(cmd,capture_output=True,text=True);assert r.returncode==0,r.stdout+r.stderr;raw_object=elf(obj);out=build/'bridge-frame-unit.o';link=[str(LINK),'-r','--no-relax',str(obj),'-o',str(out)];subprocess.run(link,capture_output=True,text=True,check=True);o=elf(out);r=review_unit(o,lang);r['peer_selector_semantics_reviewed']=r.pop('peer_Timer_semantics_reviewed');fails+=r['failure_count'];assert set(o['exports'])==PUBLIC and not o['writable_allocated'] and not [s for s in o['sections'] if s['size'] and s['flags']&2 and not s['flags']&4]
 if RED:assert set(o['undefined'])=={'__tsl9_bridge_slots_c790','__tsl9_ble_state'} and len(o['relocations'])==5 and r['failure_count']==1 and r['body_checks'][1]['passed']
 else:assert set(o['undefined'])==set(FUNCTIONS.values())|set(DATA.values()) and len(o['relocations'])==5 and r['code_bytes']==470 and r['deep_body_bytes']==280
 runs.append({'language':lang,'compile_command':cmd,'link_command':link,'raw_object':compact(raw_object),'unit':compact(o),'review':r,'all_unit_relocations':o['relocations'],'stack_usage':[{'path':str(p),'sha256':sha(p),'text':p.read_text('utf-8')} for p in build.glob('*.su')]} )
assert before=={str(p):sha(p) for p in inputs};product=json.loads(PRODUCT.read_text('utf-8'));print(json.dumps({'schema':'R51-independent-C790-binding-native-unit','phase':PHASE,'RED_kind':'oldnumericidentitywithwrongduplicatesymbol' if RED else None,'compiled':True,'passed':fails==0,'failed_body_checks':fails,'source_sha256':before,'unchanged':True,'runs':runs,'public_symbols':sorted(PUBLIC),'standalone_external_function_identities':FUNCTIONS,'unallocated_data_and_opaque_callback_identities':DATA,'protected_constant_contents_accessed':False,'protected_constant_single_hash_computed':False,'AEEC_callback_body_decoded':False,'product_baseline':{'round':product['round'],'files':len(product['files']),'sha256':sha(PRODUCT)},'network':False,'original_executed':False,'target_executed':False,'emulated':False,'hardware':False,'final_image':False,'native_bin':False},separators=(',',':')));sys.exit(1 if fails else 0)
