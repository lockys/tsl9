"""R52 actual C/C++ native unit and independent table-expression mutation probes."""
import ast,collections,copy,hashlib,json,pathlib,struct,subprocess,sys,uuid
OWN=pathlib.Path(__file__).resolve().parent;ROOT=OWN.parents[3];FH=ROOT/'apk-analysis/tsl9-function-hardware';RED='--red' in sys.argv;PHASE='red' if RED else 'green';SRC=OWN/(PHASE+'-baseline/src');BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin';CAN=ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json';STATIC=OWN/'static-evidence.json';HELPER=FH/'thirty-third-round/independent-native/audit.py';PIN=FH/'thirty-third-round/independent-native/final-evidence.json';OLD_REVIEW=FH/'fortieth-round/independent-scheduler-runtime/audit_native.py';OPIN=FH/'fortieth-round/independent-scheduler-runtime/unit-evidence.json';CODE=OWN/'review_code.py';TABLE=OWN/'review_tables.py';PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9/export-manifest.json');TOOLS=pathlib.Path('C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin');CLANG=TOOLS/'clang.exe';LINK=TOOLS/'ld.lld.exe'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(65536),b''):h.update(b)
 return h.hexdigest()
for p,pin,names in [(HELPER,PIN,('cstr','elf','sym','body')),(OLD_REVIEW,OPIN,('norm','displacement','compact'))]:
 assert sha(p)==json.loads(pin.read_text('utf-8'))['source_sha256'][str(p)];ds=[x for x in ast.parse(p.read_text('utf-8')).body if isinstance(x,ast.FunctionDef) and x.name in names];assert len(ds)==len(names);exec(compile(ast.Module(body=ds,type_ignores=[]),str(p),'exec'),globals())
for p,name in [(CODE,'review'),(TABLE,'table_review')]:
 ds=[x for x in ast.parse(p.read_text('utf-8')).body if isinstance(x,ast.FunctionDef) and x.name==name];assert len(ds)==1;exec(compile(ast.Module(body=ds,type_ignores=[]),str(p),'exec'),globals())
manifest=json.loads((OWN/(PHASE+'-baseline-manifest.json')).read_text('utf-8'));inputs=[pathlib.Path(x['copy']) for x in manifest['files']]+[BIN,CAN,STATIC,HELPER,PIN,OLD_REVIEW,OPIN,CODE,TABLE,PRODUCT,CLANG,LINK,pathlib.Path(__file__).resolve()];before={str(p):sha(p) for p in inputs}
for x in manifest['files']:assert sha(pathlib.Path(x['copy']))==x['sha256']
static=json.loads(STATIC.read_text('utf-8'));TABLES=static['tables'];SPECS=[('tsl9_dispatch_mode_8294',0x8294,0x829e),('tsl9_runtime_unported_14af8',0x14af8,0x1524e)];DEEP=set();PUBLIC={'tsl9_runtime_unported_14af8'};BY_VA={lo:name for name,lo,hi in SPECS};FUNCTIONS={int(x['target'],16):'tsl9_runtime_unported_'+x['target'][2:] for x in static['direct_edge_metadata'] if int(x['target'],16) not in BY_VA and x['target']!='0xc544'};FUNCTIONS[0xc544]='tsl9_internal_tx_apply_c544';assert len(FUNCTIONS)==68;DATA={0x2000bfb4:'__tsl9_state_bfb4',0x1051c:'tsl9_dispatch_reference_1051c',0x1a33c:'tsl9_dispatch_mode_table_1a33c',0x1a358:'tsl9_dispatch_bits_table_1a358'};can=json.loads(CAN.read_text('utf-8'));raw=bytearray(BIN.stat().st_size);META={}
with BIN.open('rb') as f:
 for name,lo,hi in SPECS:f.seek(lo-0x8000);raw[lo-0x8000:hi-0x8000]=f.read(hi-lo)
for name,lo,hi in SPECS:
 rows=[r for r in can if lo<=r['addr']<hi];calls=[];pairs=[];cursor=lo
 for i,r in enumerate(rows):
  assert r['addr']==cursor and raw[cursor-0x8000:cursor-0x8000+r['size']].hex()==r['bytes'];cursor+=r['size']
  if r['type']=='call' or r['type']=='jmp' and r.get('jump') is not None and not lo<=r['jump']<hi:
   target=r['jump'];calls.append({'va':r['addr'],'width':4,'target_va':target,'symbol':BY_VA.get(target,FUNCTIONS.get(target)),'defined':target in BY_VA,'rd':int(r['type']=='call')})
  if r['opcode'].startswith('auipc '):
   l=rows[i+1];h=int.from_bytes(bytes.fromhex(r['bytes']),'little');w=int.from_bytes(bytes.fromhex(l['bytes']),'little');imm=w>>20;imm-=4096 if imm&2048 else 0;identity=(r['addr']+(h&0xfffff000)+imm)&0xffffffff;base=0x2000bfb4 if identity==0x2000bfb1 else identity;defined=base in (0x1a33c,0x1a358);pairs.append({'hi':r['addr'],'lo':l['addr'],'kind':'I','identity':identity,'symbol':DATA[base],'defined':defined,'target_type':1 if defined else 0,'target_addend':-3 if base==0x2000bfb4 else 0})
 assert cursor==hi;META[name]={'calls':calls,'pairs':pairs}
assert sum(len(x['calls']) for x in META.values())==79 and sum(len(x['pairs']) for x in META.values())==6
def probes(o):
 tests=[]
 for t in TABLES:
  symbol=next(s for s in o['symbols'] if s['type']==1 and s['size']==t['bytes']);rs=[r for r in o['relocations'] if r['section']==symbol['section'] and symbol['value']<=r['offset']<symbol['value']+symbol['size']]
  for e in t['entries']:
   off=symbol['value']+e['ordinal']*4
   for kind in ('wrong-case','missing-SUB'):
    mutated=copy.deepcopy(o)
    if kind=='wrong-case':next(r for r in mutated['relocations'] if r['section']==symbol['section'] and r['offset']==off and r['type']==35)['addend']+=2
    else:mutated['relocations']=[r for r in mutated['relocations'] if not(r['section']==symbol['section'] and r['offset']==off and r['type']==39)]
    r=table_review(mutated);assert r['failure_count']>0;tests.append({'kind':kind,'table':t['base'],'ordinal':e['ordinal'],'rejected':True,'failures':r['failure_count']})
  for kind in ('wrong-SUB-base','wrong-SUB-section','writable-table','literal-term'):
   mutated=copy.deepcopy(o);override=None
   if kind.startswith('wrong-SUB'):
    s=next(r for r in mutated['relocations'] if r['section']==symbol['section'] and r['offset']==symbol['value'] and r['type']==39)
    if kind=='wrong-SUB-base':s['addend']+=4
    else:s['symbol_section']=sym(o,'tsl9_runtime_unported_14af8')['section']
   elif kind=='writable-table':mutated['sections'][symbol['section']]['flags']|=1
   else:b=bytearray(body(o,symbol['name']));b[0]^=1;override={symbol['name']:bytes(b)}
   r=table_review(mutated,override);assert r['failure_count']>0;tests.append({'kind':kind,'table':t['base'],'rejected':True,'failures':r['failure_count']})
 assert len(tests)==38;return tests
base=['--target=riscv32-unknown-elf','-march=rv32imac_zicsr','-mabi=ilp32','-mno-relax','-ffreestanding','-fno-builtin','-fno-stack-protector','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-fno-pic','-fstack-usage','-Oz','-Wall','-Wextra','-Werror'];runs=[];failures=0
for language in ('c','cpp'):
 build=OWN/('native-'+PHASE+'-'+language+'-'+uuid.uuid4().hex);build.mkdir();flags=base+(['-x','c','-std=c11'] if language=='c' else ['-x','c++','-std=c++17','-fno-exceptions','-fno-rtti']);obj=build/'target_dispatch.o';cmd=[str(CLANG),*flags,'-c',str(SRC/'target_dispatch.c'),'-o',str(obj)];p=subprocess.run(cmd,capture_output=True,text=True);assert p.returncode==0,p.stdout+p.stderr;raw_object=elf(obj);out=build/'dispatch-unit.o';link=[str(LINK),'-r','--no-relax',str(obj),'-o',str(out)];subprocess.run(link,capture_output=True,text=True,check=True);o=elf(out);code=review(o);code['peer_root_semantics_reviewed']=code.pop('peer_Timer_semantics_reviewed');tr=table_review(o);failures+=code['failure_count']+tr['failure_count'];assert set(o['exports'])==PUBLIC and not o['writable_allocated'];ro=[s for s in o['sections'] if s['flags']&2 and not s['flags']&4 and s['size']];assert sum(s['size'] for s in ro)==60 and all(s['flags']&7==2 for s in ro)
 if RED:assert code['failure_count']==1 and code['body_checks'][0]['passed'] and tr['failure_count']==15 and o['undefined']==['__tsl9_state_bfb4'] and len(o['relocations'])==2;negative=[]
 else:
  assert code['failure_count']==tr['failure_count']==0 and code['code_bytes']==1888 and set(o['undefined'])==set(FUNCTIONS.values())|{'__tsl9_state_bfb4','tsl9_dispatch_reference_1051c'} and len(o['relocations'])==121 and all(x['actual_literal_u32']==0 for x in tr['entry_proofs']);negative=probes(o)
 runs.append({'language':language,'compile_command':cmd,'link_command':link,'raw_object':compact(raw_object),'unit':compact(o),'review':code,'table_review':tr,'table_negative_probes':negative,'all_relocations':o['relocations'],'stack_usage':[{'path':str(p),'sha256':sha(p),'text':p.read_text('utf-8')} for p in build.glob('*.su')]})
assert before=={str(p):sha(p) for p in inputs};product=json.loads(PRODUCT.read_text('utf-8'));print(json.dumps({'schema':'R52-independent-dispatch-tables-native-unit','phase':PHASE,'compiled':True,'passed':failures==0,'failure_count':failures,'source_sha256':before,'unchanged':True,'runs':runs,'public_symbols':sorted(PUBLIC),'external_function_identities':FUNCTIONS,'address_identities':DATA,'1051C_role':'opaqueaddressonly;notprovedfunction/callback','new_allocation':False,'only_new_original_data_content_ranges':['1A33C..1A358','1A358..1A378'],'protected_or_neighbor_contents_read':False,'product_baseline':{'round':product['round'],'files':len(product['files']),'sha256':sha(PRODUCT)},'network':False,'original_executed':False,'target_executed':False,'emulated':False,'hardware':False,'native_bin':False},separators=(',',':')));sys.exit(1 if failures else 0)
