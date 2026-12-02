"""Compile only reconstructed C/C++ and inspect RV32 ET_REL objects locally."""
import hashlib,json,pathlib,struct,subprocess,uuid
ROOT=pathlib.Path(__file__).resolve().parent
MODEL=(ROOT/'../../model-root/experiments/tsl9-contract-model').resolve()
TOOLS=pathlib.Path('C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin')
CLANG=TOOLS/'clang.exe'
LINK=TOOLS/'ld.lld.exe'
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def cstr(data,n):
 end=data.index(0,n)
 return data[n:end].decode('ascii')
def elf(path):
 data=path.read_bytes()
 h=struct.unpack_from('<16sHHIIIIIHHHHHH',data,0)
 assert h[0][:6]==b'\x7fELF\x01\x01' and h[1]==1 and h[2]==243 and h[4]==0
 assert h[11]==40 and h[12]>0
 sh=[struct.unpack_from('<IIIIIIIIII',data,h[6]+i*40) for i in range(h[12])]
 names=data[sh[h[13]][4]:sh[h[13]][4]+sh[h[13]][5]]
 sections=[]
 for i,s in enumerate(sh):
  assert s[1]==8 or s[4]+s[5]<=len(data)
  sections.append({'index':i,'name':cstr(names,s[0]),'type':s[1],'flags':s[2],'offset':s[4],'size':s[5],'link':s[6],'info':s[7],'entsize':s[9]})
 tables={};undefined=[];exports=[];symbols={}
 for s in sections:
  if s['type']!=2:continue
  assert s['entsize']==16
  strings=sections[s['link']];st=data[strings['offset']:strings['offset']+strings['size']]
  table=[]
  for off in range(s['offset'],s['offset']+s['size'],16):
   a=struct.unpack_from('<IIIBBH',data,off);name=cstr(st,a[0]);item={'name':name,'value':a[1],'size':a[2],'bind':a[3]>>4,'type':a[3]&15,'section':a[5]}
   table.append(item)
   if name and a[5]==0:undefined.append(name)
   if name and a[3]>>4==1:exports.append(name)
   if name:symbols[name]=item
  tables[s['index']]=table
 relocs=[]
 for s in sections:
  if s['type'] not in (4,9):continue
  assert s['entsize']==(12 if s['type']==4 else 8)
  for off in range(s['offset'],s['offset']+s['size'],s['entsize']):
   addr,info=struct.unpack_from('<II',data,off);sym=tables[s['link']][info>>8]
   code=sections[s['info']];record={'section':s['name'],'offset':addr,'type':info&255,'symbol':sym['name'],'defined':sym['section']!=0}
   if record['type'] in (18,19):
    a,b=struct.unpack_from('<II',data,code['offset']+addr)
    record['auipc_jalr_pair']=(a&127)==0x17 and (b&127)==0x67
    assert record['auipc_jalr_pair']
   relocs.append(record)
 writable=[s['name'] for s in sections if s['size'] and s['flags']&3==3]
 return {'path':str(path),'sha256':digest(path),'bytes':len(data),'elf_class':32,'elf_type':'ET_REL','machine':'RISC-V','entry':h[4],'flags':h[7],'undefined':undefined,'exports':exports,'writable_allocated':writable,'relocations':relocs,'symbols':symbols}
def callback_table(path,obj):
 data=path.read_bytes();h=struct.unpack_from('<16sHHIIIIIHHHHHH',data,0)
 sh=[struct.unpack_from('<IIIIIIIIII',data,h[6]+i*40) for i in range(h[12])]
 names=data[sh[h[13]][4]:sh[h[13]][4]+sh[h[13]][5]]
 candidates=[(name,s) for name,s in obj['symbols'].items() if name.endswith('callbacks') and s['type']==1]
 assert len(candidates)==1
 name,symbol=candidates[0];section=sh[symbol['section']];section_name=cstr(names,section[0])
 assert symbol['size']==12 and section[2]&2 and not section[2]&1
 reserved=struct.unpack_from('<I',data,section[4]+symbol['value']+4)[0];assert reserved==0
 records=[r for r in obj['relocations'] if r['section'] in ('.rela'+section_name,'.rel'+section_name) and symbol['value']<=r['offset']<symbol['value']+12]
 assert len(records)==2 and {r['offset']-symbol['value'] for r in records}=={0,8}
 for r in records:
  assert r['type']==1 and r['defined'] and obj['symbols'][r['symbol']]['type']==2
 assert any('callback_state' in r['symbol'] and r['offset']==symbol['value'] for r in records)
 assert any('callback_parameters' in r['symbol'] and r['offset']==symbol['value']+8 for r in records)
 return {'symbol':name,'section':section_name,'section_flags':section[2],'bytes':12,'offset':symbol['value'],'reserved_u32_at4':reserved,'pointer_relocations':records,'portable_context_callback_contract':True,'physical_rom_abi_verified':False}
NAMES=['dnd_actions','report_packet','dnd_report','ble_transport','runtime_ble','ble_lifecycle','ble_role']
inputs=[MODEL/'src'/f'{n}.{ext}' for n in NAMES for ext in ['c','h']]+[pathlib.Path(__file__).resolve(),CLANG,LINK]
before={str(p):digest(p) for p in inputs}
base=['--target=riscv32-unknown-elf','-march=rv32imac','-mabi=ilp32','-mno-relax','-ffreestanding','-fno-builtin','-fno-stack-protector','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-fno-pic','-Oz','-Wall','-Wextra','-Werror']
runs=[]
for language in ['c','cpp']:
 build=ROOT/f'native-{language}-{uuid.uuid4().hex}';build.mkdir()
 flags=base+(['-x','c','-std=c11'] if language=='c' else ['-x','c++','-std=c++17','-fno-exceptions','-fno-rtti'])
 objects=[];commands=[]
 for name in NAMES:
  target=build/f'{name}.o';cmd=[str(CLANG),*flags,'-c',str(MODEL/'src'/f'{name}.c'),'-o',str(target)]
  subprocess.run(cmd,check=True,capture_output=True,text=True);commands.append(cmd);objects.append(elf(target))
 object_table=callback_table(pathlib.Path(objects[6]['path']),objects[6])
 assert {'br_state','br_parameters'}<={r['symbol'] for r in objects[6]['relocations'] if r['type'] in (18,19)}
 bundle=build/'typed-role-call-chain.o';cmd=[str(LINK),'-r',*[o['path'] for o in objects],'-o',str(bundle)]
 subprocess.run(cmd,check=True,capture_output=True,text=True);commands.append(cmd);combined=elf(bundle)
 assert not combined['undefined'] and not combined['writable_allocated']
 expected={'da_init','da_recognizes','da_run','da_run_pair','rp_init','rp_run_a0','dr_init','dr_run_pair','bt_init','bt_build','bt_events','rtb_init','rtb_run_pair','rtb_events','rtb_build','bl_init','bl_advertise','bl_registration','bl_state','bl_parameters','br_init','br_run_pair','br_events','br_build','br_state','br_parameters','br_registration'}
 assert len(expected)==27 and set(combined['exports'])==expected
 assert all(combined['symbols'][name]['type']==2 for name in expected)
 assert all(r['defined'] for r in combined['relocations'])
 bundle_table=callback_table(bundle,combined)
 assert {'rp_run_a0','bt_build','bt_events','bl_state','bl_parameters','br_state','br_parameters'}<={r['symbol'] for r in combined['relocations'] if r['type'] in (18,19)}
 for obj in [*objects,combined]:obj.pop('symbols')
 runs.append({'language':language,'flags':flags,'commands':commands,'objects':objects,'bundle':combined,'role_object_table':object_table,'bundle_table':bundle_table,'passed':True})
after={str(p):digest(p) for p in inputs};assert before==after
print(json.dumps({'schema':'R29-independent-typed-role-RV32-review','passed':True,'source_sha256':before,'unchanged':True,'runs':runs,'linked_executable':False,'native_bin':False,'device_abi_verified':False,'network':False,'original_executed':False,'emulated':False,'hardware':False,'physical_rom_abi_verified':False}))
