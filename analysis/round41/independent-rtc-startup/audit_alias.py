"""Read-only old-object missing-alias RED, or compile-only shared-body GREEN."""
import ast,hashlib,json,pathlib,struct,subprocess,sys,uuid
OWN=pathlib.Path(__file__).resolve().parent;ROOT=OWN.parents[3];FH=ROOT/'apk-analysis/tsl9-function-hardware';PRIOR=FH/'fortieth-round/independent-scheduler-runtime/platform-evidence.json';HELPER=FH/'thirty-third-round/independent-native/audit.py';PIN=FH/'thirty-third-round/independent-native/final-evidence.json';PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9/export-manifest.json');TOOLS=pathlib.Path('C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin');CLANG=TOOLS/'clang.exe';LINK=TOOLS/'ld.lld.exe';OLD='--prior' in sys.argv
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(HELPER)==json.loads(PIN.read_text('utf-8'))['source_sha256'][str(HELPER)];defs=[n for n in ast.parse(HELPER.read_text('utf-8')).body if isinstance(n,ast.FunctionDef) and n.name in ('cstr','elf','sym','body')];exec(compile(ast.Module(body=defs,type_ignores=[]),str(HELPER),'exec'),globals())
prior=json.loads(PRIOR.read_text('utf-8'));manifest=json.loads((OWN/'alias-baseline-manifest.json').read_text('utf-8'));inputs=[PRIOR,HELPER,PIN,PRODUCT,CLANG,LINK,pathlib.Path(__file__).resolve()]+[pathlib.Path(x['copy']) for x in manifest['files']];before={str(p):sha(p) for p in inputs}
for x in manifest['files']:assert sha(pathlib.Path(x['copy']))==x['sha256']
SPECS=[('target_board_init','tsl9_internal_rcc_apb1_18e96','tsl9_board_rcc_apb1_enable_18e96',30),('target_events','tsl9_internal_rtc_wait_18fc6','tsl9_event_rtc_wait_18fc6',16)]
def visibility(o,name):
 d=pathlib.Path(o['path']).read_bytes();found=[]
 for s in o['sections']:
  if s['type']!=2:continue
  st=o['sections'][s['link']];strings=d[st['offset']:st['offset']+st['size']]
  for at in range(s['offset'],s['offset']+s['size'],16):
   n,v,z,info,other,idx=struct.unpack_from('<IIIBBH',d,at)
   if cstr(strings,n)==name:found.append(other)
 assert len(found)==1;return found[0]
def compact(o):return {k:v for k,v in o.items() if k not in ('symbols','sections','relocations')}|{'relocation_count':len(o['relocations'])}
base=['--target=riscv32-unknown-elf','-march=rv32imac_zicsr','-mabi=ilp32','-mno-relax','-ffreestanding','-fno-builtin','-fno-stack-protector','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-fno-pic','-fstack-usage','-Oz','-Wall','-Wextra','-Werror'];runs=[];missing=0
for lang in ('c','cpp'):
 old=next(r for r in prior['runs'] if r['language']==lang);flags=base+(['-x','c','-std=c11'] if lang=='c' else ['-x','c++','-std=c++17','-fno-exceptions','-fno-rtti']);build=None if OLD else OWN/('native-alias-'+lang+'-'+uuid.uuid4().hex)
 if build:build.mkdir()
 for unit,alias,target,size in SPECS:
  receipt=next(x for x in old['objects'] if pathlib.Path(x['path']).stem==unit);p=pathlib.Path(receipt['path']);assert sha(p)==receipt['sha256'];previous=elf(p);cmd=None
  if OLD:o=previous
  else:
   dst=build/(unit+'.o');cmd=[str(CLANG),*flags,'-c',str(OWN/'alias-baseline/src'/(unit+'.c')),'-o',str(dst)];r=subprocess.run(cmd,capture_output=True,text=True);assert r.returncode==0,r.stdout+r.stderr;o=elf(dst)
  hits=[s for s in o['symbols'] if s['name']==alias];exists=bool(hits);missing+=not exists;preserved=[]
  if not OLD:
   a=sym(o,alias);t=sym(o,target);assert a['bind']==1 and a['type']==2 and a['section']==t['section'] and a['value']==t['value'] and a['size']==t['size']==size and visibility(o,alias)==2;assert body(o,alias)==body(o,target)==body(previous,target);assert set(o['exports'])==set(previous['exports'])|{alias} and not o['undefined'] and not o['writable_allocated'] and len(o['relocations'])==len(previous['relocations'])
   for s in previous['symbols']:
    if s['type']==2 and s['size']:assert body(o,s['name'])==body(previous,s['name']);preserved.append(s['name'])
   assert len(preserved)==7 and sha(p)!=sha(pathlib.Path(o['path']))
  else:assert not exists
  runs.append({'language':lang,'unit':unit,'compile_command':cmd,'old_object':compact(previous),'object':compact(o),'alias':alias,'body_target':target,'alias_present':exists,'visibility':'STV_HIDDEN=2' if exists else None,'same_section_value_size_body':exists,'prior_seven_function_bytes_preserved':preserved,'changed_container_expected':not OLD,'compiled_this_run':not OLD,'all_relocations':o['relocations']})
assert before=={str(p):sha(p) for p in inputs};product=json.loads(PRODUCT.read_text('utf-8'));print(json.dumps({'schema':'R41-independent-shared-alias-proof','phase':'prior-missing-alias-red' if OLD else 'green','passed':missing==0,'missing_alias_checks':missing,'source_sha256':before,'unchanged':True,'runs':runs,'product_baseline':{'round':product['round'],'files':len(product['files']),'sha256':sha(PRODUCT)},'compiled_target_executed':False,'network':False,'original_executed':False,'hardware':False},separators=(',',':')));sys.exit(1 if missing else 0)
