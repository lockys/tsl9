"""Compile reconstructed C only; inspect RV32 ET_REL, never execute target code."""
import hashlib,json,pathlib,struct,subprocess,uuid
ROOT=pathlib.Path(__file__).resolve().parent
MODEL=(ROOT/'../model-root/experiments/tsl9-contract-model').resolve()
TOOLS=pathlib.Path('C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin')
CLANG=TOOLS/'clang.exe';LINK=TOOLS/'ld.lld.exe'
NAMES=['dnd_actions','report_packet','dnd_report','ble_transport','runtime_ble','ble_lifecycle','ble_role','gatt_parser','gatt_runtime']
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def cstr(d,n):return d[n:d.index(0,n)].decode('ascii')
def elf(path):
 d=path.read_bytes();h=struct.unpack_from('<16sHHIIIIIHHHHHH',d,0)
 assert h[0][:6]==b'\x7fELF\x01\x01' and h[1]==1 and h[2]==243 and h[4]==0 and h[11]==40
 sh=[struct.unpack_from('<IIIIIIIIII',d,h[6]+i*40) for i in range(h[12])]
 sn=d[sh[h[13]][4]:sh[h[13]][4]+sh[h[13]][5]]
 sec=[{'index':i,'name':cstr(sn,s[0]),'type':s[1],'flags':s[2],'offset':s[4],'size':s[5],'link':s[6],'info':s[7],'entsize':s[9]} for i,s in enumerate(sh)]
 syms=[];tables={};und=[];exports=[]
 for s in sec:
  assert s['type']==8 or s['offset']+s['size']<=len(d)
  if s['type']!=2:continue
  assert s['entsize']==16
  st=sec[s['link']];strings=d[st['offset']:st['offset']+st['size']];table=[]
  for o in range(s['offset'],s['offset']+s['size'],16):
   a=struct.unpack_from('<IIIBBH',d,o);name=cstr(strings,a[0]);x={'name':name,'value':a[1],'size':a[2],'bind':a[3]>>4,'type':a[3]&15,'section':a[5]};table.append(x)
   if name:syms.append(x)
   if name and a[5]==0:und.append(name)
   if name and a[3]>>4==1:exports.append(name)
  tables[s['index']]=table
 rel=[]
 for s in sec:
  if s['type'] not in (4,9):continue
  assert s['entsize']==(12 if s['type']==4 else 8)
  for o in range(s['offset'],s['offset']+s['size'],s['entsize']):
   a,info=struct.unpack_from('<II',d,o);sym=tables[s['link']][info>>8];x={'section':s['name'],'offset':a,'type':info&255,'symbol':sym['name'],'defined':sym['section']!=0,'symbol_type':sym['type']}
   if x['type'] in (18,19):
    a0,b0=struct.unpack_from('<II',d,sec[s['info']]['offset']+a);x['auipc_jalr_pair']=(a0&127)==0x17 and (b0&127)==0x67;assert x['auipc_jalr_pair']
   rel.append(x)
 return {'path':str(path),'bytes':len(d),'sha256':digest(path),'elf_class':32,'elf_type':'ET_REL','machine':'RISC-V','entry':0,'flags':h[7],'undefined':und,'exports':exports,'writable_allocated':[s['name'] for s in sec if s['size'] and s['flags']&3==3],'relocations':rel,'symbols':syms,'sections':sec}
def callback_tables(o):
 d=pathlib.Path(o['path']).read_bytes();result=[]
 # Keep all local symbols: both linked translation units may use "callbacks".
 for sym in o['symbols']:
  if sym['type']!=1 or sym['size']!=12 or 'callbacks' not in sym['name']:continue
  sec=o['sections'][sym['section']];assert sec['flags']&2 and not sec['flags']&1
  records=[r for r in o['relocations'] if r['section'] in ('.rela'+sec['name'],'.rel'+sec['name']) and sym['value']<=r['offset']<sym['value']+12]
  offsets={r['offset']-sym['value'] for r in records}
  if offsets=={4}:
   kind='gatt';assert len(records)==1 and 'callback_write' in records[0]['symbol'];zeros=[0,8]
  elif offsets=={0,8}:
   kind='role';assert len(records)==2 and any('callback_state' in r['symbol'] for r in records) and any('callback_parameters' in r['symbol'] for r in records);zeros=[4]
  else:raise AssertionError(('unexpected callback layout',sym,records))
  for off in zeros:assert struct.unpack_from('<I',d,sec['offset']+sym['value']+off)[0]==0
  assert all(r['type']==1 and r['defined'] and r['symbol_type']==2 for r in records)
  result.append({'kind':kind,'symbol':sym,'section':sec['name'],'section_flags':sec['flags'],'zero_pointer_offsets':zeros,'pointer_relocations':records,'portable_only':True,'physical_rom_abi_verified':False})
 return result
inputs=[MODEL/'src'/f'{n}.{e}' for n in NAMES for e in ['c','h']]+[pathlib.Path(__file__).resolve(),CLANG,LINK]
before={str(p):digest(p) for p in inputs}
base=['--target=riscv32-unknown-elf','-march=rv32imac','-mabi=ilp32','-mno-relax','-ffreestanding','-fno-builtin','-fno-stack-protector','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-fno-pic','-Oz','-Wall','-Wextra','-Werror']
expected={'da_init','da_recognizes','da_run','da_run_pair','rp_init','rp_run_a0','dr_init','dr_run_pair','bt_init','bt_build','bt_events','rtb_init','rtb_run_pair','rtb_events','rtb_build','bl_init','bl_advertise','bl_registration','bl_state','bl_parameters','br_init','br_run_pair','br_events','br_build','br_state','br_parameters','br_registration','gp_init','gp_write','gr_init','gr_write','gr_register_attributes','gr_run_pair','gr_events','gr_build','gr_state','gr_parameters','gr_registration'}
assert len(expected)==38
runs=[]
for lang in ['c','cpp']:
 build=ROOT/f'native-{lang}-{uuid.uuid4().hex}';build.mkdir();commands=[];objects=[]
 flags=base+(['-x','c','-std=c11'] if lang=='c' else ['-x','c++','-std=c++17','-fno-exceptions','-fno-rtti'])
 for n in NAMES:
  target=build/(n+'.o');cmd=[str(CLANG),*flags,'-c',str(MODEL/'src'/(n+'.c')),'-o',str(target)];subprocess.run(cmd,check=True,capture_output=True,text=True);commands.append(cmd);objects.append(elf(target))
 assert {r['symbol'] for r in objects[7]['relocations'] if r['type'] in (18,19)}>={'da_init','da_run'}
 assert {r['symbol'] for r in objects[8]['relocations'] if r['type'] in (18,19)}>={'gp_init','gp_write','br_init','br_events','br_parameters','br_state'}
 obj_tables=callback_tables(objects[6])+callback_tables(objects[8]);assert sorted(t['kind'] for t in obj_tables)==['gatt','role']
 target=build/'gatt-role-call-chain.o';cmd=[str(LINK),'-r',*[o['path'] for o in objects],'-o',str(target)];subprocess.run(cmd,check=True,capture_output=True,text=True);commands.append(cmd);combined=elf(target)
 assert set(combined['exports'])==expected and not combined['undefined'] and not combined['writable_allocated'] and all(r['defined'] for r in combined['relocations'])
 assert all(s['type']==2 for s in combined['symbols'] if s['name'] in expected)
 tables=callback_tables(combined);assert sorted(t['kind'] for t in tables)==['gatt','role']
 for o in [*objects,combined]:o.pop('symbols');o.pop('sections')
 for o in objects:
  o['call_symbols']=[r['symbol'] for r in o['relocations'] if r['type'] in (18,19)]
  o['relocation_count']=len(o['relocations']);o.pop('relocations')
 runs.append({'language':lang,'flags':flags,'command_count':len(commands),'compile_recipe':[str(CLANG),'FLAGS','-c','MODEL/src/MODULE.c','-o','OBJECT.path'],'link_recipe':[str(LINK),'-r','OBJECTS.path','-o',str(target)],'objects':objects,'bundle':combined,'object_callback_tables':obj_tables,'bundle_callback_tables':tables,'passed':True})
assert before=={str(p):digest(p) for p in inputs}
print(json.dumps({'schema':'R30-independent-GATT-binding-native-review','passed':True,'source_sha256':before,'unchanged':True,'runs':runs,'linked_executable':False,'native_bin':False,'network':False,'original_executed':False,'emulated':False,'hardware':False,'physical_rom_abi_verified':False},separators=(',',':')))
