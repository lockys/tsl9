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
NAMES=['dnd_actions','report_packet','dnd_report','ble_transport','runtime_ble']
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
 expected_calls={'da_init','da_run_pair','rp_init','rp_run_a0'}
 assert set(objects[2]['undefined'])==expected_calls
 assert expected_calls<={r['symbol'] for r in objects[2]['relocations'] if r['type'] in (18,19)}
 expected_calls={'dr_init','bt_init','dr_run_pair','bt_build','bt_events'}
 assert set(objects[4]['undefined'])==expected_calls
 assert expected_calls<={r['symbol'] for r in objects[4]['relocations'] if r['type'] in (18,19)}
 bundle=build/'runtime-call-chain.o';cmd=[str(LINK),'-r',*[o['path'] for o in objects],'-o',str(bundle)]
 subprocess.run(cmd,check=True,capture_output=True,text=True);commands.append(cmd);combined=elf(bundle)
 assert not combined['undefined'] and not combined['writable_allocated']
 expected={'da_init','da_recognizes','da_run','da_run_pair','rp_init','rp_run_a0','dr_init','dr_run_pair','bt_init','bt_build','bt_events','rtb_init','rtb_run_pair','rtb_events','rtb_build'}
 assert set(combined['exports'])==expected
 assert all(combined['symbols'][name]['type']==2 for name in expected)
 assert all(r['defined'] for r in combined['relocations'])
 assert {'rp_run_a0','bt_build','bt_events'}<={r['symbol'] for r in combined['relocations'] if r['type'] in (18,19)}
 for obj in [*objects,combined]:obj.pop('symbols')
 runs.append({'language':language,'flags':flags,'commands':commands,'objects':objects,'bundle':combined,'passed':True})
after={str(p):digest(p) for p in inputs};assert before==after
print(json.dumps({'schema':'R28-independent-runtime-binder-RV32-review','passed':True,'source_sha256':before,'unchanged':True,'runs':runs,'linked_executable':False,'native_bin':False,'device_abi_verified':False,'network':False,'original_executed':False,'emulated':False,'hardware':False,'over_air':False}))
