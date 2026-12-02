"""R54 actual C/C++ native unit and independent table-expression mutation probes."""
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
static=json.loads(STATIC.read_text('utf-8'));TABLES=[static['table']];NAMES=['tsl9_mode_clear_10586','tsl9_runtime_unported_105c8','tsl9_mode_filters_clear_12820','tsl9_mode_channel_clear_128ec','tsl9_runtime_unported_1291c','tsl9_mode_channel_flags_16b20','tsl9_mode_channel_mask_16b48','tsl9_runtime_unported_19944'];SPECS=[(n,int(f['start'],16),int(f['end_exclusive'],16)) for n,f in zip(NAMES,static['functions'])];DEEP=set();PUBLIC={n for n in NAMES if n.startswith('tsl9_runtime_unported_')};BY_VA={lo:n for n,lo,hi in SPECS}
FUNCTIONS={0xfee4:'tsl9_internal_feature_init_fee4',0x1049a:'tsl9_internal_rf_cancel_1049a',0x9ace:'tsl9_internal_sgpio_idle_9ace',0x908e:'tsl9_internal_scheduler_cancel_908e',0xd0cc:'tsl9_internal_feature_init_d0cc',0xaf18:'tsl9_internal_feature_init_af18',0x8202:'tsl9_runtime_unported_8202',0x9102:'tsl9_internal_scheduler_register_9102',0x13b5c:'tsl9_runtime_unported_13b5c',0x188f6:'tsl9_internal_can_filter_regs_188f6',0x12780:'tsl9_internal_can_filter_fill_12780',0x1290a:'tsl9_runtime_unported_1290a',0x16a38:'tsl9_internal_spi_filters_16a38'}
DATA={0x2000bfb4:'__tsl9_state_bfb4',0x9b14:'tsl9_runtime_unported_9b14',0x1063c:'tsl9_internal_control_zero_1063c',0x104ae:'tsl9_mode_reference_104ae',0x199fc:'tsl9_mode_reference_199fc',0x1a318:'tsl9_mode_table_1a318'}
raw=bytearray(BIN.stat().st_size);META={n:{'calls':[],'pairs':[]} for n in NAMES}
with BIN.open('rb') as f:
 for name,lo,hi in SPECS:f.seek(lo-0x8000);raw[lo-0x8000:hi-0x8000]=f.read(hi-lo)
for c in static['direct_edges']:
 target=int(c['target'],16);caller=BY_VA[int(c['function'],16)];assert target in BY_VA|FUNCTIONS;META[caller]['calls'].append({'va':int(c['site'],16),'width':4,'target_va':target,'symbol':BY_VA.get(target,FUNCTIONS.get(target)),'defined':target in BY_VA,'rd':c['rd']})
for p in static['PC_pairs']:
 identity=int(p['original_identity'],16);base=int(p['symbolic_base'],16);assert base in DATA;META[BY_VA[int(p['function'],16)]]['pairs'].append({'hi':int(p['hi'],16),'lo':int(p['lo'],16),'kind':p['kind'],'identity':identity,'symbol':DATA[base],'defined':base==0x1a318,'target_type':1 if base==0x1a318 else 0,'target_addend':p['addend']})
assert sum(len(x['calls']) for x in META.values())==30 and sum(len(x['pairs']) for x in META.values())==9

def probes(o):
 tests=[]
 for t in TABLES:
  symbol=sym(o,'tsl9_mode_table_1a318');rs=[r for r in o['relocations'] if r['section']==symbol['section'] and symbol['value']<=r['offset']<symbol['value']+symbol['size']]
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
    else:s['symbol_section']=sym(o,'tsl9_runtime_unported_1291c')['section']
   elif kind=='writable-table':mutated['sections'][symbol['section']]['flags']|=1
   else:b=bytearray(body(o,symbol['name']));b[0]^=1;override={symbol['name']:bytes(b)}
   r=table_review(mutated,override);assert r['failure_count']>0;tests.append({'kind':kind,'table':t['base'],'rejected':True,'failures':r['failure_count']})
 assert len(tests)==18;return tests
base=['--target=riscv32-unknown-elf','-march=rv32imac_zicsr','-mabi=ilp32','-mno-relax','-ffreestanding','-fno-builtin','-fno-stack-protector','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-fno-pic','-fstack-usage','-Oz','-Wall','-Wextra','-Werror'];runs=[];failures=0
for language in ('c','cpp'):
 build=OWN/('native-'+PHASE+'-'+language+'-'+uuid.uuid4().hex);build.mkdir();flags=base+(['-x','c','-std=c11'] if language=='c' else ['-x','c++','-std=c++17','-fno-exceptions','-fno-rtti']);obj=build/'target_mode_setup.o';cmd=[str(CLANG),*flags,'-c',str(SRC/'target_mode_setup.c'),'-o',str(obj)];p=subprocess.run(cmd,capture_output=True,text=True);assert p.returncode==0,p.stdout+p.stderr;raw_object=elf(obj);out=build/'dispatch-unit.o';link=[str(LINK),'-r','--no-relax',str(obj),'-o',str(out)];subprocess.run(link,capture_output=True,text=True,check=True);o=elf(out);code=review(o);code['peer_root_semantics_reviewed']=code.pop('peer_Timer_semantics_reviewed');tr=table_review(o);failures+=code['failure_count']+tr['failure_count'];assert set(o['exports'])==PUBLIC and not o['writable_allocated'];ro=[s for s in o['sections'] if s['flags']&2 and not s['flags']&4 and s['size']];assert sum(s['size'] for s in ro)==28 and all(s['flags']&7==2 for s in ro)
 if RED:assert code['failure_count']==8 and tr['failure_count']==7 and not o['undefined'] and not o['relocations'];negative=[]
 else:
  assert code['failure_count']==tr['failure_count']==0 and code['code_bytes']==738 and set(o['undefined'])==set(FUNCTIONS.values())|{v for k,v in DATA.items() if k!=0x1a318} and len(o['relocations'])==62 and all(x['actual_literal_u32']==0 for x in tr['entry_proofs']);negative=probes(o)
 runs.append({'language':language,'compile_command':cmd,'link_command':link,'raw_object':compact(raw_object),'unit':compact(o),'review':code,'table_review':tr,'table_negative_probes':negative,'all_relocations':o['relocations'],'stack_usage':[{'path':str(p),'sha256':sha(p),'text':p.read_text('utf-8')} for p in build.glob('*.su')]})
assert before=={str(p):sha(p) for p in inputs};product=json.loads(PRODUCT.read_text('utf-8'));print(json.dumps({'schema':'R54-independent-dispatch-tables-native-unit','phase':PHASE,'compiled':True,'passed':failures==0,'failure_count':failures,'source_sha256':before,'unchanged':True,'runs':runs,'public_symbols':sorted(PUBLIC),'external_function_identities':FUNCTIONS,'address_identities':DATA,'opaque_addresses':['104AE','199FC'],'new_allocation':False,'only_new_original_data_content_ranges':['1A318..1A334'],'protected_or_neighbor_contents_read':False,'product_baseline':{'round':product['round'],'files':len(product['files']),'sha256':sha(PRODUCT)},'network':False,'original_executed':False,'target_executed':False,'emulated':False,'hardware':False,'native_bin':False},separators=(',',':')));sys.exit(1 if failures else 0)
