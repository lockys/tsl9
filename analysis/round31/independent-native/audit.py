"""Compile reconstructed startup only, statically inspect RV32. Never execute it."""
import hashlib,json,pathlib,re,struct,subprocess,uuid
OWN=pathlib.Path(__file__).resolve().parent;ROOT=OWN.parents[3];MODEL=(OWN/'../model-root/experiments/tsl9-contract-model').resolve();FH=ROOT/'apk-analysis/tsl9-function-hardware'
BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin';CAN=ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json';R2=pathlib.Path('C:/Users/locky/Tools/radare2/bin/r2.exe')
TOOLS=pathlib.Path('C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin');CLANG=TOOLS/'clang.exe';LINK=TOOLS/'ld.lld.exe';PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9/export-manifest.json')
NAMES=['startup_clock','target_reset'];ALLOWED={'__tsl9_data_load','__tsl9_data_start','__tsl9_data_end','__tsl9_bss_start','__tsl9_bss_end','__tsl9_vector_table','__tsl9_runtime_entry','__tsl9_rom_entry'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
inputs=[MODEL/'src'/f'{n}.{e}' for n in NAMES for e in ['c','h']]+[MODEL/'src/dnd_actions.h',BIN,CAN,R2,CLANG,LINK,PRODUCT,pathlib.Path(__file__).resolve()]
sealed=sorted((FH/'thirty-first-round/independent-abi').glob('*.*'));inputs+=sealed
before={str(p):sha(p) for p in inputs};assert sha(BIN)=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc';assert sha(CAN)=='82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8'
can=json.loads(CAN.read_text('utf-8'));raw=BIN.read_bytes();original=[]
for lo,hi in [(0x183fe,0x18492),(0x1849e,0x18588)]:
 a=[x for x in can if lo<=x['addr']<hi];fresh=json.loads(subprocess.run([str(R2),'-N','-q','-a','riscv','-b','32','-m','0x8000','-c',f'pdj {len(a)} @ {lo}',str(BIN)],check=True,capture_output=True,text=True,timeout=30).stdout);assert len(a)==len(fresh);cursor=lo;records=[]
 for x,y in zip(a,fresh):
  assert x['addr']==y['addr']==cursor
  for k in ['size','bytes','opcode']:assert x[k]==y[k]
  assert raw[cursor-0x8000:cursor-0x8000+x['size']].hex()==x['bytes'];records.append({'va':hex(cursor),'size':x['size'],'bytes':x['bytes'],'opcode':x['opcode']});cursor+=x['size']
 assert cursor==hi;original.append({'start':hex(lo),'end_exclusive':hex(hi),'instructions':len(records),'records':records})
def cstr(d,n):return d[n:d.index(0,n)].decode('ascii')
def decode(data,va=0):
 out=subprocess.run([str(R2),'-N','-q','-a','riscv','-b','32','-c','e scr.color=0;paD '+data.hex()+' @ '+hex(va)+';q','-'],capture_output=True,text=True,check=True,timeout=30).stdout
 records=[];cursor=va
 for line in out.splitlines():
  m=re.fullmatch(r'0x([0-9a-f]+)\s+([0-9a-f]+)\s+(.*)',line.strip())
  if not m:continue
  addr=int(m[1],16)
  if addr>=va+len(data):break
  b=bytes.fromhex(m[2]);assert addr==cursor and data[addr-va:addr-va+len(b)]==b,(addr,cursor,line,out);records.append({'offset':addr,'bytes':m[2],'opcode':m[3]});cursor+=len(b)
 assert cursor==va+len(data),(cursor,len(data),out)
 return records
def elf(path):
 d=path.read_bytes();h=struct.unpack_from('<16sHHIIIIIHHHHHH',d,0);assert h[0][:6]==b'\x7fELF\x01\x01' and h[1]==1 and h[2]==243 and h[4]==0
 sh=[struct.unpack_from('<IIIIIIIIII',d,h[6]+i*40) for i in range(h[12])];names=d[sh[h[13]][4]:sh[h[13]][4]+sh[h[13]][5]];sec=[{'index':i,'name':cstr(names,s[0]),'type':s[1],'flags':s[2],'offset':s[4],'size':s[5],'link':s[6],'info':s[7],'entsize':s[9]} for i,s in enumerate(sh)];tables={};syms=[]
 for s in sec:
  if s['type']!=2:continue
  st=sec[s['link']];strings=d[st['offset']:st['offset']+st['size']];tab=[]
  for o in range(s['offset'],s['offset']+s['size'],16):
   a=struct.unpack_from('<IIIBBH',d,o);x={'name':cstr(strings,a[0]),'value':a[1],'size':a[2],'bind':a[3]>>4,'type':a[3]&15,'section':a[5]};tab.append(x)
   if x['name']:syms.append(x)
  tables[s['index']]=tab
 rel=[]
 for s in sec:
  if s['type']!=4:continue
  for o in range(s['offset'],s['offset']+s['size'],12):
   off,info,addend=struct.unpack_from('<IIi',d,o);sym=tables[s['link']][info>>8];x={'target_section':s['info'],'section':s['name'],'offset':off,'type':info&255,'symbol':sym['name'],'defined':bool(sym['section']),'addend':addend};rel.append(x)
   assert x['type']!=51,'R_RISCV_RELAX forbidden'
   if x['type'] in (18,19):
    a,b=struct.unpack_from('<II',d,sec[s['info']]['offset']+off);assert a&127==0x17 and b&127==0x67;x['auipc_jalr']=True
 return {'path':str(path),'bytes':len(d),'sha256':sha(path),'elf_type':'ET_REL','machine':'RISC-V','entry':h[4],'exports':[s['name'] for s in syms if s['bind']==1 and s['section']],'undefined':[s['name'] for s in syms if not s['section']],'writable_allocated':[s['name'] for s in sec if s['size'] and s['flags']&3==3],'symbols':syms,'sections':sec,'relocations':rel}
def function(obj,name):
 sym=next(s for s in obj['symbols'] if s['name']==name);sec=obj['sections'][sym['section']];d=pathlib.Path(obj['path']).read_bytes();return decode(d[sec['offset']+sym['value']:sec['offset']+sym['value']+sym['size']],sym['value'])
def reset_review(obj):
 seq=function(obj,'tsl9_reset_entry');ops=[x['opcode'] for x in seq];assert ops[0]=='lui gp, 0x20004' and ops[1]=='lui sp, 0x20010'
 assert sum(o.startswith('csrw 0xbc0,') for o in ops)==1 and sum(o.startswith('csrw 0x804,') for o in ops)==1
 assert 'csrs mstatus, t0' in ops and 'csrw mtvec, t0' in ops and 'csrw mepc, t0' in ops
 assert ops.index('csrw 0xbc0, t0')<ops.index('csrw 0x804, t0')<ops.index('csrs mstatus, t0')<ops.index('csrw mtvec, t0')<ops.index('csrw mepc, t0')
 assert not any(o.startswith('sw ') and '(sp)' in o for o in ops),'naked reset has stack-store prologue'
 jr=[r for r in obj['relocations'] if r['symbol']=='__tsl9_rom_entry'];assert len(jr)==1 and jr[0]['type']==17
 sym=next(s for s in obj['symbols'] if s['name']=='tsl9_reset_entry');sec=obj['sections'][sym['section']];word=struct.unpack_from('<I',pathlib.Path(obj['path']).read_bytes(),sec['offset']+jr[0]['offset'])[0];assert word&127==0x6f and (word>>7)&31==0
 assert all(r['type'] in (23,24) for r in obj['relocations'] if r['symbol'] in ALLOWED-{'__tsl9_rom_entry'})
 assert any(r['symbol']=='sc_native_init' and r['type'] in (18,19) for r in obj['relocations'])
 assert ops[-3:-1]==['mret','mret'] and ops[-1]=='j '+hex(seq[-1]['offset'])
 return {'instructions':seq,'first_gp_sp_confirmed':True,'naked_no_sp_store_prologue':True,'rom_jump_relocation':jr,'rom_jump_rd':0,'CSR_order_confirmed':True,'two_mret_and_self_loop_preserved':True,'full_physical_handoff_equivalence':False}
def backend_review(obj):
 sym=next(s for s in obj['symbols'] if 'native_backend' in s['name']);sec=obj['sections'][sym['section']];d=pathlib.Path(obj['path']).read_bytes();assert sym['size']==12 and sec['flags']&2 and not sec['flags']&1
 assert struct.unpack_from('<I',d,sec['offset']+sym['value'])[0]==0
 rel=[r for r in obj['relocations'] if r['target_section']==sym['section'] and sym['value']<=r['offset']<sym['value']+12];assert len(rel)==2
 assert {r['offset']-sym['value'] for r in rel}=={4,8} and all(r['defined'] and r['type']==1 for r in rel)
 read=next(s for s in obj['symbols'] if 'native_read' in s['name'] and s['type']==2);write=next(s for s in obj['symbols'] if 'native_write' in s['name'] and s['type']==2);rd=function(obj,read['name']);wr=function(obj,write['name'])
 assert any(x['opcode']=='lw a1, 0(a1)' for x in rd) or any(x['opcode'].startswith('lw ') and ', 0(a1)' in x['opcode'] for x in rd)
 assert any(x['opcode']=='sw a2, 0(a1)' for x in wr)
 entry=function(obj,'sc_native_init');ops=[r['opcode'] for r in entry];regs=['a0','a1','a6','a7','t0','t1','t2','t3','t4','t5','t6','ra']
 assert ops[0]=='addi sp, sp, -48' and ops[1:13]==[f'sw {reg}, {i*4}(sp)' for i,reg in enumerate(regs)]
 assert ops[-14:-2]==[f'lw {reg}, {i*4}(sp)' for i,reg in enumerate(regs)] and ops[-2:]==['addi sp, sp, 48','ret']
 assert ops[13]=='auipc ra, 0x0' and ops[14].startswith('jalr ') and ops[15:17]==['lui a2, 0x20','lui a3, 0x40021']
 assert ops[17]=='beqz a0, '+hex(entry[21]['offset']) and ops[18:20]==['li a4, 8','li a5, 8'] and ops[20]=='j '+hex(entry[23]['offset']) and ops[21:23]==['li a4, 0','li a5, 1']
 core=next(s for s in obj['symbols'] if s['name']=='tsl9_sc_native_core');assert core['bind']==0 and core['type']==2
 upper=int.from_bytes(bytes.fromhex(entry[13]['bytes']),'little')&0xfffff000;lower=int.from_bytes(bytes.fromhex(entry[14]['bytes']),'little')>>20
 if upper&0x80000000:upper-=0x100000000
 if lower&0x800:lower-=0x1000
 assert ((entry[13]['offset']+upper+lower)&0xfffffffe)==core['value'],'assembler-resolved private C call target'
 return {'table_symbol':sym,'readonly_flags':sec['flags'],'table_relocations':rel,'native_read':rd,'native_write':wr,'native_entry':entry,'private_core':function(obj,'tsl9_sc_native_core'),'volatile_width_bits':32,'naked_shim_frame_bytes':48,'saved_restored_registers':regs,'conditional_return_registers':{'a2':'0x20000','a3':'0x40021000','HSE_fresh_failure':{'a4':0,'a5':1},'HSE_success':{'a4':8,'a5':8}},'normal_synchronous_return_register_mapping_confirmed':True,'physical_io_executed':False}
base=['--target=riscv32-unknown-elf','-march=rv32imac_zicsr','-mabi=ilp32','-mno-relax','-ffreestanding','-fno-builtin','-fno-stack-protector','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-fno-pic','-fstack-usage','-Oz','-Wall','-Wextra','-Werror'];runs=[]
for lang in ['c','cpp']:
 build=OWN/('native-'+lang+'-'+uuid.uuid4().hex);build.mkdir();flags=base+(['-x','c','-std=c11'] if lang=='c' else ['-x','c++','-std=c++17','-fno-exceptions','-fno-rtti']);objects=[];commands=[]
 for n in NAMES:
  target=build/(n+'.o');cmd=[str(CLANG),*flags,'-c',str(MODEL/'src'/(n+'.c')),'-o',str(target)];p=subprocess.run(cmd,capture_output=True,text=True)
  if p.returncode:raise RuntimeError(p.stdout+p.stderr)
  commands.append(cmd);objects.append(elf(target))
 sc,tr=objects;assert set(sc['exports'])=={'sc_init','sc_run','sc_native_init'} and not sc['undefined'];assert set(tr['undefined'])==ALLOWED|{'sc_native_init'}
 reset=reset_review(tr);backend=backend_review(sc);bundle=build/'reset-clock.o';cmd=[str(LINK),'-r','--no-relax',*[o['path'] for o in objects],'-o',str(bundle)];p=subprocess.run(cmd,capture_output=True,text=True)
 if p.returncode:raise RuntimeError(p.stdout+p.stderr)
 commands.append(cmd);combined=elf(bundle);assert set(combined['exports'])=={'sc_init','sc_run','sc_native_init','tsl9_reset_entry'} and set(combined['undefined'])==ALLOWED and not combined['writable_allocated'];reset_review(combined);backend_review(combined)
 assert all(r['defined'] or r['symbol'] in ALLOWED for r in combined['relocations'])
 stack=[{'path':str(p),'sha256':sha(p),'text':p.read_text('utf-8')} for p in build.glob('*.su')]
 for o in [*objects,combined]:o.pop('symbols');o.pop('sections')
 runs.append({'language':lang,'commands':commands,'objects':objects,'bundle':combined,'reset_review':reset,'backend_review':backend,'stack_usage':stack})
assert before=={str(p):sha(p) for p in inputs};product=json.loads(PRODUCT.read_text('utf-8'))
print(json.dumps({'schema':'R31-independent-reset-clock-native-audit','passed':True,'source_sha256':before,'unchanged':True,'original_ranges':original,'original_instruction_count':sum(x['instructions'] for x in original),'runs':runs,'allowed_undefined':sorted(ALLOWED),'original_product':{'round':product['round'],'files':len(product['files']),'sha256':sha(PRODUCT)},'register_state_equivalence':False,'linked_executable':False,'final_image':False,'native_bin':False,'network':False,'original_executed':False,'emulated':False,'hardware':False},separators=(',',':')))
