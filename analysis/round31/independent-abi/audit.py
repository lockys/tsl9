"""Offline cached-candidate ABI and RV32 compile-only layout audit."""
import hashlib,json,pathlib,re,struct,subprocess,uuid
OWN=pathlib.Path(__file__).resolve().parent;ROOT=OWN.parents[3];FH=ROOT/'apk-analysis/tsl9-function-hardware'
HEADER=FH/'hardware/wchble_rom.h';OLD=FH/'ninth-round/rom/official-header.json';HEX=FH/'ninth-round/rom/official-hex.json';META=FH/'ninth-round/rom/official-metadata.json'
BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin';CAN=ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json';PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9/export-manifest.json')
R2=pathlib.Path('C:/Users/locky/Tools/radare2/bin/r2.exe');LLVM=pathlib.Path('C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin');CLANG=LLVM/'clang.exe'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
candidate_paths=sorted((FH/'tenth-round/rom').glob('fresh-candidate*.json'))+sorted((FH/'eleventh-round/rom').glob('fresh-candidate*.json'))
inputs=[HEADER,OLD,HEX,META,FH/'hardware/official-source-manifest.json',BIN,CAN,PRODUCT,R2,CLANG,OWN/'candidate_probe.c',pathlib.Path(__file__).resolve(),*candidate_paths];before={str(p):sha(p) for p in inputs}
assert sha(HEADER)=='fab43e7b8e351596a14d2a434eea4fa79587a8b9bba12738897d35ee2c3dbf2e'
assert sha(BIN)=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc'
assert sha(CAN)=='82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8'
h=HEADER.read_bytes().decode('latin-1').splitlines();old=json.loads(OLD.read_text('utf-8'));hx=json.loads(HEX.read_text('utf-8'));meta=json.loads(META.read_text('utf-8'));can=json.loads(CAN.read_text('utf-8'));raw=BIN.read_bytes()
assert old['source']['revision']==hx['source']['revision']=='64be9554615df522899579633530fd234d685682'
def norm(s):return re.sub(r'\s+','',s)
aliases=[]
for a in old['aliases']:
 if a['offset'] not in (304,324,420):continue
 name=a['name'];pos=next(i for i,line in enumerate(h) if re.match(r'^#define\s+'+name+r'\b',line));lines=[h[pos]]
 while lines[-1].endswith('\\'):pos+=1;lines.append(h[pos])
 assert norm('\n'.join(lines))==norm(a['exact_definition'])
 table=next(t for t in hx['table'] if t['offset']==a['offset'])
 prefix=subprocess.run([str(R2),'-N','-q','-a','riscv','-b','32','-c','e scr.color=0;paD '+table['entry_bytes_16']+' @ '+table['word']+';q','-'],capture_output=True,text=True,check=True,timeout=30).stdout
 aliases.append({'offset':a['offset'],'name':name,'v13_cached':a,'v14_line_start':pos-len(lines)+2,'v14_lines':lines,'normalized_identical':True,'candidate_table':table,'fresh_decode_cached_prefix_only':prefix,'prefix_consumption_limit':'16 bytes from cached JSON only; no complete callee, custom compressed encoding or retention proof'})
callbacks=[]
for a in old['callback_typedefs']:
 if not any(n in '\n'.join(a['lines']) for n in ['pfnGATTWriteAttrCB_t','gapRolesStateNotify_t','gapRolesParamUpdateCB_t']):continue
 joined=norm('\n'.join(a['lines']));assert joined in norm('\n'.join(h));callbacks.append(a)
structures=[a for a in old['structures'] if a['name'] in ('gattServiceCBs_t','gapRolesCBs_t')]
for a in structures:assert norm('\n'.join(a['lines'])) in norm('\n'.join(h))
excerpts=[]
for lo,hi in [(32,58),(1700,1735),(1767,1794),(1810,1828),(2208,2250),(2380,2383),(2586,2611),(3975,3991),(4079,4093),(4612,4619)]:excerpts.append({'start_line':lo,'end_line':hi,'lines':h[lo-1:hi]})
ranges=[]
for lo,hi in [(0x8b2e,0x8cfa),(0x8e82,0x8fe6),(0x8a22,0x8a3c)]:
 selected=[q for q in can if lo<=q['addr']<hi];fresh=json.loads(subprocess.run([str(R2),'-N','-q','-a','riscv','-b','32','-m','0x8000','-c',f'pdj {len(selected)} @ {lo}',str(BIN)],capture_output=True,text=True,check=True,timeout=30).stdout);assert len(fresh)==len(selected);cursor=lo;tuples=[]
 for a,b in zip(selected,fresh):
  assert a['addr']==b['addr']==cursor
  for key in ['size','bytes','opcode']:assert a[key]==b[key]
  assert raw[cursor-0x8000:cursor-0x8000+a['size']].hex()==a['bytes'];tuples.append({'va':hex(cursor),'size':a['size'],'bytes':a['bytes'],'opcode':a['opcode']});cursor+=a['size']
 assert cursor==hi;ranges.append({'start':hex(lo),'end_exclusive':hex(hi),'instructions':len(tuples),'tuples':tuples})
carriers=[]
for p in candidate_paths:
 for region in json.loads(p.read_text('utf-8')).get('regions',[]):
  start=region['rom_address'];end=start+region['bytes']
  assert not any(start<=int(a['candidate_table']['word'],16)<end for a in aliases)
for va,expected in [(0x19a78,[0x8a3c,0,0x8778]),(0x19a94,[0,0x8b2e,0])]:
 b=raw[va-0x8000:va-0x8000+12];assert list(struct.unpack('<III',b))==expected;carriers.append({'va':hex(va),'bytes':b.hex(),'sha256':hashlib.sha256(b).hexdigest(),'words':list(map(hex,expected)),'inspected_bytes':12})
def cstr(d,n):return d[n:d.index(0,n)].decode('ascii')
def inspect(p):
 d=p.read_bytes();e=struct.unpack_from('<16sHHIIIIIHHHHHH',d,0);assert e[0][:6]==b'\x7fELF\x01\x01' and e[1]==1 and e[2]==243
 sh=[struct.unpack_from('<IIIIIIIIII',d,e[6]+i*40) for i in range(e[12])];names=d[sh[e[13]][4]:sh[e[13]][4]+sh[e[13]][5]];tables={};symbols=[]
 for i,s in enumerate(sh):
  if s[1]!=2:continue
  strings=d[sh[s[6]][4]:sh[s[6]][4]+sh[s[6]][5]];tab=[]
  for o in range(s[4],s[4]+s[5],16):
   a=struct.unpack_from('<IIIBBH',d,o);v={'name':cstr(strings,a[0]),'value':a[1],'size':a[2],'type':a[3]&15,'section':a[5]};tab.append(v)
   if v['name']:symbols.append(v)
  tables[i]=tab
 undefined=[x['name'] for x in symbols if not x['section']];assert not undefined
 rel=[]
 for s in sh:
  if s[1]!=4:continue
  for o in range(s[4],s[4]+s[5],12):
   off,info,addend=struct.unpack_from('<IIi',d,o);sym=tables[s[6]][info>>8];rel.append({'target_section':s[7],'offset':off,'type':info&255,'symbol':sym['name'],'defined':bool(sym['section']),'addend':addend})
 records=[]
 for name,pointers,zeros in [('probe_gatt_table',{4:'probe_write'},[0,8]),('probe_role_table',{0:'probe_state',8:'probe_parameters'},[4])]:
  sym=next(x for x in symbols if x['name']==name);s=sh[sym['section']];assert sym['size']==12 and s[2]&2 and not s[2]&1
  rr=[r for r in rel if r['target_section']==sym['section'] and sym['value']<=r['offset']<sym['value']+12];assert len(rr)==len(pointers)
  for r in rr:assert r['type']==1 and r['defined'] and pointers[r['offset']-sym['value']] in r['symbol']
  for o in zeros:assert struct.unpack_from('<I',d,s[4]+sym['value']+o)[0]==0
  records.append({'name':name,'size':12,'section':cstr(names,s[0]),'flags':s[2],'relocations':rr,'zero_offsets':zeros})
 sym=next(x for x in symbols if x['name']=='probe_layout');s=sh[sym['section']];layout=list(struct.unpack_from('<9I',d,s[4]+sym['value']));assert layout[:8]==[8,16,8,10,12,12,12,4]
 return {'path':str(p),'bytes':len(d),'sha256':sha(p),'undefined':undefined,'tables':records,'layout_values':layout,'elf_type':'ET_REL','machine':'RISC-V','executed':False}
runs=[];base=['--target=riscv32-unknown-elf','-march=rv32imac','-mabi=ilp32','-ffreestanding','-fno-builtin','-fno-pic','-Oz','-Wall','-Wextra','-Werror','-Wno-extern-initializer']
for lang in ['c','cpp']:
 build=OWN/('native-'+lang+'-'+uuid.uuid4().hex);build.mkdir();obj=build/'candidate_probe.o';flags=base+(['-x','c','-std=c11'] if lang=='c' else ['-x','c++','-std=c++17','-fno-exceptions','-fno-rtti']);cmd=[str(CLANG),*flags,'-c',str(OWN/'candidate_probe.c'),'-o',str(obj)];p=subprocess.run(cmd,capture_output=True,text=True)
 if p.returncode:raise RuntimeError(p.stdout+p.stderr)
 runs.append({'language':lang,'command':cmd,'object':inspect(obj)})
assert before=={str(p):sha(p) for p in inputs};product=json.loads(PRODUCT.read_text('utf-8'))
print(json.dumps({'schema':'R31-independent-cached-official-candidate-ABI','passed':True,'inputs_sha256':before,'v13_header_source':old['source'],'v13_hex_source':hx['source'],'v14_header_source':next(x for x in json.loads((FH/'hardware/official-source-manifest.json').read_text('utf-8')) if x['filename']=='wchble_rom.h'),'selected_aliases':aliases,'matching_cached_callback_typedefs':callbacks,'matching_cached_callback_structures':structures,'raw_v14_excerpts':excerpts,'fresh_runtime_ranges':ranges,'carriers':carriers,'native_compile_only':runs,'cached_candidate_consumption':{'table_entries_verified_from_cached_json':True,'only_callee_prefix_bytes_available':16,'full_304_324_420_bodies_present_in_selected_R9_R10_R11_cache':False,'retention_proved':False,'no_fetch':True},'current_product':{'round':product['round'],'files':len(product['files']),'sha256':sha(PRODUCT)},'unchanged':True,'network':False,'original_executed':False,'emulated':False,'hardware':False,'physical_rom_identity_verified':False},separators=(',',':')))
